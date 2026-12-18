from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.api import deps
from app.models.domain import Task
import datetime

router = APIRouter()

@router.get("/team-performance")
def get_team_performance(db: Session = Depends(deps.get_db)):
    # Calculate total tasks
    total_tasks = db.query(Task).count()
    
    # Tasks by status
    status_counts = db.query(Task.status, func.count(Task.id)).group_by(Task.status).all()
    status_distribution = {status: count for status, count in status_counts}
    
    # SLA Metrics
    resolved_tasks = db.query(Task).filter(Task.completed_at.isnot(None), Task.sla_deadline.isnot(None)).all()
    
    total_resolved_with_sla = len(resolved_tasks)
    sla_breaches = sum(1 for t in resolved_tasks if t.completed_at > t.sla_deadline)
    sla_met = total_resolved_with_sla - sla_breaches
    
    sla_hit_rate = (sla_met / total_resolved_with_sla * 100) if total_resolved_with_sla > 0 else 0
    
    # Average completion time (in hours)
    avg_completion_hours = 0
    if resolved_tasks:
        total_time = sum((t.completed_at - t.started_at).total_seconds() for t in resolved_tasks if t.started_at)
        avg_completion_hours = (total_time / 3600) / len(resolved_tasks)

    return {
        "total_tasks": total_tasks,
        "status_distribution": status_distribution,
        "sla_metrics": {
            "total_resolved_with_sla": total_resolved_with_sla,
            "sla_breaches": sla_breaches,
            "sla_hit_rate_percentage": round(sla_hit_rate, 2),
            "avg_completion_time_hours": round(avg_completion_hours, 2)
        }
    }
