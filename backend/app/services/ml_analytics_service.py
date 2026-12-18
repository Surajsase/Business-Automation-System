from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone
from app.models.domain import Task, Employee, Department
from app.ml.predictions import (
    predict_priority,
    predict_sla_breach,
    predict_duration,
    predict_employee_performance
)

class MLAnalyticsService:
    def get_task_predictions(self, db: Session, task_id: str):
        import uuid
        task = db.query(Task).filter(Task.id == uuid.UUID(task_id)).first()
        if not task:
            return None
            
        desc_len = len(task.description) if task.description else 0
        title_len = len(task.title) if task.title else 0
        
        emp_exp = 0
        emp_skills_len = 0
        if task.assigned_to:
            emp = db.query(Employee).filter(Employee.id == task.assigned_to).first()
            if emp:
                emp_exp = emp.experience_years
                emp_skills_len = len(emp.skills.split(",")) if emp.skills else 0
                
        task_data = {
            "description": task.description or "",
            "desc_len": desc_len,
            "title_len": title_len,
            "emp_exp": emp_exp,
            "emp_skills_len": emp_skills_len
        }
        
        # Inferences
        priority = predict_priority(task_data)
        sla_prob = predict_sla_breach(task_data)
        duration = predict_duration(task_data)
        
        return {
            "task_id": task_id,
            "predicted_priority": priority,
            "sla_breach_probability": sla_prob,
            "predicted_duration_hours": duration
        }

    def forecast_workforce(self, db: Session):
        """
        Simple heuristic forecasting for next 7 days based on past 7 days volume.
        """
        now = datetime.now(timezone.utc)
        last_week = now - timedelta(days=7)
        
        recent_tasks = db.query(Task).filter(Task.created_at >= last_week).count()
        # Simple naive forecast: Next week will have 1.1x volume
        forecasted_tasks = int(recent_tasks * 1.1)
        
        return {
            "forecast_period": "7_days",
            "predicted_task_volume": forecasted_tasks
        }

    def detect_bottlenecks(self, db: Session):
        """
        Identifies departments with highest open/in-progress to completed ratio or overdue tasks.
        """
        now = datetime.now(timezone.utc)
        departments = db.query(Department).all()
        
        bottlenecks = []
        for dept in departments:
            # Get employees in dept
            emps = db.query(Employee).filter(Employee.department_id == dept.id).all()
            emp_ids = [e.id for e in emps]
            
            if not emp_ids:
                continue
                
            active_tasks = db.query(Task).filter(
                Task.assigned_to.in_(emp_ids),
                Task.status.in_(["OPEN", "ASSIGNED", "IN_PROGRESS"])
            ).count()
            
            overdue_tasks = db.query(Task).filter(
                Task.assigned_to.in_(emp_ids),
                Task.status.in_(["OPEN", "ASSIGNED", "IN_PROGRESS"]),
                Task.sla_deadline < now
            ).count()
            
            # Simple heuristic score for bottleneck
            bottleneck_score = active_tasks + (overdue_tasks * 2)
            if bottleneck_score > 0:
                bottlenecks.append({
                    "department_id": str(dept.id),
                    "department_name": dept.name,
                    "active_tasks": active_tasks,
                    "overdue_tasks": overdue_tasks,
                    "bottleneck_severity_score": bottleneck_score
                })
                
        # Sort descending by severity
        bottlenecks.sort(key=lambda x: x["bottleneck_severity_score"], reverse=True)
        return bottlenecks
        
ml_analytics_service = MLAnalyticsService()
