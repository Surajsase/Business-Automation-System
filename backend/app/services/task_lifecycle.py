import datetime
from sqlalchemy.orm import Session
from app.models.domain import Task, TaskAuditLog
from app.services.websocket_manager import manager
import asyncio
import json
from uuid import UUID

def default_uuid_encoder(obj):
    if isinstance(obj, UUID):
        return str(obj)
    raise TypeError(f"Object of type {obj.__class__.__name__} is not JSON serializable")

def calculate_sla_deadline(priority: str, current_time: datetime.datetime) -> datetime.datetime:
    priority = priority.upper()
    if priority == "CRITICAL":
        return current_time + datetime.timedelta(hours=4)
    elif priority == "HIGH":
        return current_time + datetime.timedelta(hours=24)
    elif priority == "LOW":
        return current_time + datetime.timedelta(days=7)
    else: # MEDIUM
        return current_time + datetime.timedelta(days=3)

async def transition_task(db: Session, task: Task, new_status: str, changed_by_id: UUID = None, notes: str = None):
    old_status = task.status
    new_status = new_status.upper()
    
    if old_status == new_status:
        return task

    current_time = datetime.datetime.now(datetime.timezone.utc)

    # State transition logic for timestamps
    if new_status in ["ASSIGNED", "IN_PROGRESS", "REVIEW", "TESTING"]:
        if not task.started_at:
            task.started_at = current_time
            if not task.sla_deadline:
                task.sla_deadline = calculate_sla_deadline(task.priority, current_time)
        task.completed_at = None # In case it was reopened
    elif new_status in ["RESOLVED", "CLOSED"]:
        task.completed_at = current_time

    task.status = new_status
    
    # Create audit log
    audit_log = TaskAuditLog(
        task_id=task.id,
        changed_by_id=changed_by_id,
        old_status=old_status,
        new_status=new_status,
        notes=notes,
        created_at=current_time
    )
    db.add(audit_log)
    db.commit()
    db.refresh(task)

    # Broadcast websocket event
    payload = {
        "event": "TASK_UPDATED",
        "task_id": str(task.id),
        "status": new_status,
        "old_status": old_status
    }
    
    # Use create_task to not block
    asyncio.create_task(manager.broadcast_json(payload))

    return task
