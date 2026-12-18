from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from uuid import UUID
from typing import Dict, Any, List
from pydantic import BaseModel
from datetime import datetime
import json

from app.api import deps
from app.models import Task
from app.models.agent_workforce import DigitalWorker, AgentExecutionRecord

router = APIRouter()

class FeedbackRequest(BaseModel):
    feedback: str

@router.get("/workers", response_model=List[Dict[str, Any]])
def get_workers(db: Session = Depends(deps.get_db)):
    """Retrieve all seeded/active AI digital workers."""
    workers = db.query(DigitalWorker).filter(DigitalWorker.is_active == True).all()
    return [{
        "id": str(w.id),
        "name": w.name,
        "department": w.department,
        "role_description": w.role_description,
        "allowed_tools": json.loads(w.allowed_tools) if w.allowed_tools else []
    } for w in workers]

@router.get("/execution/{task_id}")
def get_execution_record(task_id: UUID, db: Session = Depends(deps.get_db)):
    """Retrieve the latest agent execution record and steps log for a given task."""
    record = db.query(AgentExecutionRecord).filter(
        AgentExecutionRecord.task_id == task_id
    ).order_by(AgentExecutionRecord.created_at.desc()).first()
    
    if not record:
        raise HTTPException(status_code=404, detail="No AI agent execution found for this task.")
        
    return {
        "id": str(record.id),
        "task_id": str(record.task_id),
        "worker_name": record.worker.name if record.worker else "Unknown Agent",
        "status": record.status,
        "work_log": json.loads(record.work_log) if record.work_log else [],
        "proposed_output": json.loads(record.proposed_output) if record.proposed_output else {},
        "human_feedback": record.human_feedback,
        "retry_count": record.retry_count,
        "created_at": record.created_at
    }

@router.post("/approve/{task_id}")
def approve_proposal(task_id: UUID, db: Session = Depends(deps.get_db)):
    """Approve the proposed solution. Commits changes and resolves the task."""
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")
        
    record = db.query(AgentExecutionRecord).filter(
        AgentExecutionRecord.task_id == task_id,
        AgentExecutionRecord.status == "PENDING_APPROVAL"
    ).first()
    
    if not record:
        raise HTTPException(status_code=400, detail="No pending agent proposal found for this task.")
        
    # Apply database updates
    try:
        proposed = json.loads(record.proposed_output) if record.proposed_output else {}
        db_updates = proposed.get("database_updates", {})
        for field, val in db_updates.items():
            if hasattr(task, field):
                setattr(task, field, val)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to apply proposed updates: {str(e)}")
        
    task.status = "COMPLETED"
    task.completed_at = datetime.utcnow()
    record.status = "APPROVED"
    
    from app.models.domain import TaskAuditLog
    audit = TaskAuditLog(
        task_id=task_id,
        old_status="PENDING_APPROVAL",
        new_status="COMPLETED",
        notes="Task auto-execution approved by Human-in-the-Loop."
    )
    db.add(audit)
    db.commit()
    
    return {"message": "Proposal approved successfully. Task marked as COMPLETED."}

@router.post("/reject/{task_id}")
def reject_proposal(task_id: UUID, req: FeedbackRequest, db: Session = Depends(deps.get_db)):
    """Reject the proposed solution and submit feedback to rerun the multi-agent workflow."""
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")
        
    record = db.query(AgentExecutionRecord).filter(
        AgentExecutionRecord.task_id == task_id,
        AgentExecutionRecord.status == "PENDING_APPROVAL"
    ).first()
    
    if not record:
        raise HTTPException(status_code=400, detail="No pending agent proposal found for this task.")
        
    record.status = "REJECTED"
    record.human_feedback = req.feedback
    record.retry_count += 1
    
    from app.models.domain import TaskAuditLog
    audit = TaskAuditLog(
        task_id=task_id,
        old_status="PENDING_APPROVAL",
        new_status="REVIEW",
        notes=f"Task rejected. Feedback provided: {req.feedback}"
    )
    db.add(audit)
    db.commit()

    # Build revised input including supervisor feedback
    dept = task.ai_extraction.department if task.ai_extraction else "Operations"
    raw_input_with_feedback = (
        f"Task Title: {task.title}\n"
        f"Department: {dept}\n"
        f"Details:\n{task.description or task.title}\n\n"
        f"[REVISION REQUIRED]\n"
        f"The human supervisor has REJECTED your previous proposal.\n"
        f"Supervisor Feedback: {req.feedback}\n\n"
        "Please revise your solution according to the feedback above."
    )

    from app.agents.multi_agent_workflow import multi_agent_workflow_service
    result = multi_agent_workflow_service.run(
        task_id=str(task.id),
        input_request=raw_input_with_feedback,
        department=dept
    )

    # Update record with revised output
    final_output = result.get("final_output", {})
    record.status = result.get("status", "FAILED")
    record.work_log = json.dumps(result.get("workflow_logs", []))
    record.proposed_output = json.dumps(final_output)
    db.commit()

    if result.get("status") == "PENDING_APPROVAL":
        task.status = "PENDING_APPROVAL"
        db.commit()
        return {"message": "Feedback submitted. Multi-agent revision completed and awaiting approval."}
    else:
        task.status = "REVIEW"
        db.commit()
        return {"message": "Agent revision run completed. Please review the updated output."}

@router.get("/analytics")
def get_workforce_analytics(db: Session = Depends(deps.get_db)):
    """Retrieve analytics for the AI Digital Workforce dashboard."""
    active_agents = db.query(DigitalWorker).filter(DigitalWorker.is_active == True).count()
    
    running_workflows = db.query(AgentExecutionRecord).filter(
        AgentExecutionRecord.status.in_(["RUNNING", "PENDING"])
    ).count()
    
    completed_workflows = db.query(AgentExecutionRecord).filter(
        AgentExecutionRecord.status.in_(["COMPLETED", "APPROVED"])
    ).count()
    
    failed_executions = db.query(AgentExecutionRecord).filter(
        AgentExecutionRecord.status.in_(["FAILED", "REJECTED"])
    ).count()
    
    approval_requests = db.query(AgentExecutionRecord).filter(
        AgentExecutionRecord.status == "PENDING_APPROVAL"
    ).count()
    
    total_executions = completed_workflows + failed_executions
    success_rate = (completed_workflows / total_executions * 100) if total_executions > 0 else 100.0
    
    # Calculate Utilization: AI assigned tasks vs Total OPEN/IN_PROGRESS tasks
    total_active_tasks = db.query(Task).filter(Task.status.in_(["OPEN", "IN_PROGRESS", "PENDING_APPROVAL", "REVIEW"])).count()
    ai_assigned_tasks = db.query(AgentExecutionRecord).filter(
        AgentExecutionRecord.status.in_(["RUNNING", "PENDING", "PENDING_APPROVAL"])
    ).count()
    
    utilization = (ai_assigned_tasks / total_active_tasks * 100) if total_active_tasks > 0 else 0.0

    # Also grab recent execution logs — eager-load worker and task to avoid lazy-load issues
    recent_executions = db.query(AgentExecutionRecord).options(
        joinedload(AgentExecutionRecord.worker),
        joinedload(AgentExecutionRecord.task)
    ).order_by(
        AgentExecutionRecord.created_at.desc()
    ).limit(10).all()
    
    recent = []
    for r in recent_executions:
        recent.append({
            "id": str(r.id),
            "task_id": str(r.task_id),
            "task_title": r.task.title if r.task else "Unknown Task",
            "worker_name": r.worker.name if r.worker else "Unknown Agent",
            "status": r.status,
            "created_at": r.created_at.isoformat() if r.created_at else None
        })

    return {
        "metrics": {
            "active_agents": active_agents,
            "running_workflows": running_workflows,
            "completed_workflows": completed_workflows,
            "failed_executions": failed_executions,
            "approval_requests": approval_requests,
            "success_rate": round(success_rate, 1),
            "utilization": round(utilization, 1)
        },
        "recent_executions": recent
    }
