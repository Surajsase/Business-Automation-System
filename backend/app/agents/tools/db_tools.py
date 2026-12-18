from sqlalchemy.orm import Session
from app.models.domain import Employee
import uuid

def get_employee_skills(db: Session, **kwargs):
    """Fetch all registered employee profiles, job titles, and their listed skills."""
    employees = db.query(Employee).all()
    return [{
        "name": f"{e.first_name} {e.last_name}",
        "job_title": e.job_title,
        "skills": e.skills
    } for e in employees]

get_employee_skills.schema = {
    "type": "object",
    "properties": {}
}

def get_task_audit_history(db: Session, task_id: str, **kwargs):
    """Fetch historical audit logs of updates and transitions for a given task ID."""
    from app.models.domain import TaskAuditLog
    try:
        task_uuid = uuid.UUID(task_id)
        logs = db.query(TaskAuditLog).filter(TaskAuditLog.task_id == task_uuid).all()
        return [{
            "action": l.action,
            "details": l.details,
            "created_at": l.created_at.isoformat() if l.created_at else None
        } for l in logs]
    except Exception as e:
        return {"error": f"Invalid UUID: {str(e)}"}

get_task_audit_history.schema = {
    "type": "object",
    "properties": {
        "task_id": {
            "type": "string",
            "description": "The UUID of the task to retrieve logs for."
        }
    },
    "required": ["task_id"]
}
