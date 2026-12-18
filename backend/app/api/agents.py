from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID
from typing import Dict, Any, List

from app.core.database import get_db
from app.api.deps import get_current_user
from app.services.agent_workflow import agent_workflow_service, agent_workflow_graph
from app.models import User

router = APIRouter()

@router.post("/run/{task_id}", response_model=Dict[str, Any])
def run_agent_workflow_endpoint(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        final_state = agent_workflow_service.run_workflow(task_id=task_id)
        # Ensure we return a serializable dict (filter out errors/dicts if needed, but standard types are fine)
        return {
            "task_id": final_state.get("task_id"),
            "department": final_state.get("department"),
            "priority": final_state.get("priority"),
            "assigned_employee_name": final_state.get("assigned_employee_name"),
            "reminder_sent": final_state.get("reminder_sent"),
            "escalated": final_state.get("escalated"),
            "escalation_reason": final_state.get("escalation_reason"),
            "workflow_logs": final_state.get("workflow_logs", []),
            "analytics_payload": final_state.get("analytics_payload", {})
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error running agent workflow: {str(e)}"
        )

@router.get("/run-logs/{task_id}", response_model=List[Dict[str, Any]])
def get_agent_run_logs_endpoint(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    config = {"configurable": {"thread_id": str(task_id)}}
    state = agent_workflow_graph.get_state(config)
    
    if not state or not state.values:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No agent execution history found for this task"
        )
        
    return state.values.get("workflow_logs", [])
