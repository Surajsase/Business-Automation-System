from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from app.core.database import get_db
from app.api.deps import get_current_user
from app.schemas import TaskResponse, TaskCreate, TaskUpdate
from app.services import task_service, task_lifecycle
from app.models import User, TaskAuditLog
from app.schemas.schemas import TaskAuditLogResponse

router = APIRouter()

@router.get("/", response_model=List[TaskResponse])
def read_tasks(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user)
):
    if current_user.role.name == "Employee":
        if not current_user.employee_profile:
            return []
        from app.models.domain import Task
        return db.query(Task).filter(Task.assigned_to == current_user.employee_profile.id).offset(skip).limit(limit).all()
        
    return task_service.get_tasks(db, skip=skip, limit=limit)

@router.get("/{task_id}", response_model=TaskResponse)
def read_task_by_id(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    task = task_service.get_task(db, task_id=task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(
    obj_in: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Set the creator automatically if not specified
    if not obj_in.created_by:
        obj_in.created_by = current_user.id
    return task_service.create(db, obj_in=obj_in)

@router.put("/{task_id}", response_model=TaskResponse)
@router.patch("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: UUID,
    obj_in: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    task = task_service.get_task(db, task_id=task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Handle status change through the lifecycle service
    if obj_in.status and obj_in.status != task.status:
        task = await task_lifecycle.transition_task(
            db=db, 
            task=task, 
            new_status=obj_in.status, 
            changed_by_id=current_user.id
        )
        obj_in.status = None # Prevent task_service.update from overriding
        
    return task_service.update(db, db_obj=task, obj_in=obj_in)

@router.get("/{task_id}/audit-logs", response_model=List[TaskAuditLogResponse])
def read_task_audit_logs(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    logs = db.query(TaskAuditLog).filter(TaskAuditLog.task_id == task_id).order_by(TaskAuditLog.created_at.desc()).all()
    return logs

@router.delete("/{task_id}", response_model=TaskResponse)
def delete_task(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    task = task_service.get_task(db, task_id=task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task_service.remove(db, id=task_id)

@router.post("/{task_id}/approve", response_model=TaskResponse)
def approve_task(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from app.models.agent_workforce import AgentExecutionRecord
    from datetime import datetime
    import json
    
    task = task_service.get_task(db, task_id=task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
        
    if task.status != "PENDING_APPROVAL":
        raise HTTPException(status_code=400, detail="Task is not pending approval")
        
    # Get the latest execution record to apply proposed changes
    record = db.query(AgentExecutionRecord).filter(AgentExecutionRecord.task_id == str(task_id)).order_by(AgentExecutionRecord.created_at.desc()).first()
    
    if record and record.proposed_output:
        try:
            output_dict = json.loads(record.proposed_output)
            db_updates = output_dict.get("database_updates", {})
            for field, val in db_updates.items():
                if hasattr(task, field):
                    setattr(task, field, val)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to apply proposed changes: {e}")
            
    # Update statuses
    task.status = "COMPLETED"
    task.completed_at = datetime.utcnow()
    
    if record:
        record.status = "APPROVED"
        
    # Create audit log
    audit_log = TaskAuditLog(
        task_id=task_id,
        changed_by_id=current_user.id,
        old_status="PENDING_APPROVAL",
        new_status="COMPLETED",
        notes="Task approved by Manager/Human-in-the-Loop."
    )
    db.add(audit_log)
    db.commit()
    db.refresh(task)
    return task

@router.post("/{task_id}/reject", response_model=TaskResponse)
def reject_task(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from app.models.agent_workforce import AgentExecutionRecord
    
    task = task_service.get_task(db, task_id=task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
        
    if task.status != "PENDING_APPROVAL":
        raise HTTPException(status_code=400, detail="Task is not pending approval")
        
    task.status = "REVIEW" # Sent back to review state
    
    record = db.query(AgentExecutionRecord).filter(AgentExecutionRecord.task_id == str(task_id)).order_by(AgentExecutionRecord.created_at.desc()).first()
    if record:
        record.status = "REJECTED"
        
    audit_log = TaskAuditLog(
        task_id=task_id,
        changed_by_id=current_user.id,
        old_status="PENDING_APPROVAL",
        new_status="REVIEW",
        notes="Task rejected by Manager/Human-in-the-Loop."
    )
    db.add(audit_log)
    db.commit()
    db.refresh(task)
    return task
