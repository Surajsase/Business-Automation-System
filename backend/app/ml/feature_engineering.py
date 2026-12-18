import pandas as pd
import numpy as np

def extract_task_features(tasks, employees=None):
    """
    Convert a list of Task DB objects into a pandas DataFrame suitable for ML.
    tasks: List of Task objects.
    employees: List of Employee objects to join metrics.
    """
    if not tasks:
        return pd.DataFrame()
        
    data = []
    for t in tasks:
        # Create basic features
        desc_len = len(t.description) if t.description else 0
        title_len = len(t.title) if t.title else 0
        
        # Determine delay (if completed, was it past due date?)
        is_delayed = 0
        if t.completed_at and t.due_date:
            comp_dt_d = t.completed_at.replace(tzinfo=timezone.utc) if t.completed_at.tzinfo is None else t.completed_at
            due_dt = t.due_date.replace(tzinfo=timezone.utc) if hasattr(t.due_date, 'tzinfo') and t.due_date.tzinfo is None else t.due_date
            if type(due_dt) is not type(comp_dt_d):
                # if due_date is just date, convert comp_dt_d to date for comparison
                if comp_dt_d.date() > due_dt:
                    is_delayed = 1
            elif comp_dt_d > due_dt:
                is_delayed = 1
            
        # Determine SLA breach
        is_sla_breach = 0
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        if t.completed_at and t.sla_deadline:
            comp_dt = t.completed_at.replace(tzinfo=timezone.utc) if t.completed_at.tzinfo is None else t.completed_at
            sla_dt = t.sla_deadline.replace(tzinfo=timezone.utc) if t.sla_deadline.tzinfo is None else t.sla_deadline
            if comp_dt > sla_dt:
                is_sla_breach = 1
        elif not t.completed_at and t.sla_deadline:
            sla_dt = t.sla_deadline.replace(tzinfo=timezone.utc) if t.sla_deadline.tzinfo is None else t.sla_deadline
            if now > sla_dt:
                is_sla_breach = 1
            
        # Duration in hours
        duration_hours = np.nan
        if t.started_at and t.completed_at:
            duration_hours = (t.completed_at - t.started_at).total_seconds() / 3600.0
            
        # Has AI extraction?
        has_ai = 1 if t.ai_extraction else 0
            
        data.append({
            "task_id": str(t.id),
            "title": t.title,
            "description": t.description or "",
            "priority": t.priority,
            "status": t.status,
            "desc_len": desc_len,
            "title_len": title_len,
            "has_ai": has_ai,
            "is_delayed": is_delayed,
            "is_sla_breach": is_sla_breach,
            "duration_hours": duration_hours,
            "assigned_to": str(t.assigned_to) if t.assigned_to else None,
            "created_at": t.created_at
        })
        
    df = pd.DataFrame(data)
    
    # If employees provided, enrich with employee stats
    if employees and "assigned_to" in df.columns:
        emp_data = []
        for e in employees:
            emp_data.append({
                "assigned_to": str(e.id),
                "emp_exp": e.experience_years,
                "emp_skills_len": len(e.skills.split(",")) if e.skills else 0
            })
        emp_df = pd.DataFrame(emp_data)
        df = pd.merge(df, emp_df, on="assigned_to", how="left")
        # Fill NaNs for unassigned tasks
        df["emp_exp"] = df["emp_exp"].fillna(0)
        df["emp_skills_len"] = df["emp_skills_len"].fillna(0)
        
    return df
