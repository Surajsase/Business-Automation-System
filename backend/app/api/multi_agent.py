"""
Multi-Agent API Endpoints
==========================
Provides REST endpoints to interact with the Multi-Agent Foundation:
  - GET  /api/multi-agent/agents          — List all registered agents
  - POST /api/multi-agent/run/{task_id}   — Directly trigger multi-agent run
  - GET  /api/multi-agent/status/{task_id}— Get execution record and subtask status
  - POST /api/multi-agent/debug           — Run a test prompt without a real task
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from datetime import datetime
import json
import logging

from app.api import deps
from app.models import Task
from app.models.agent_workforce import AgentExecutionRecord, DigitalWorker
from app.agents.multi_agent_registry import WORKER_REGISTRY, DEPARTMENT_TO_AGENT, ALL_AGENT_NAMES

router = APIRouter()
logger = logging.getLogger("app.api.multi_agent")


# ──────────────────────────────────────────────
# Request / Response Models
# ──────────────────────────────────────────────

class DebugRunRequest(BaseModel):
    input_request: str
    department: Optional[str] = "Operations"
    task_id: Optional[str] = None


class AgentRunRequest(BaseModel):
    department: Optional[str] = None
    override_input: Optional[str] = None


# ──────────────────────────────────────────────
# Endpoints
# ──────────────────────────────────────────────

@router.get("/agents", response_model=List[Dict[str, Any]])
def list_agents():
    """List all registered multi-agent workers with their capabilities."""
    from app.agents.multi_agent_registry import WORKER_REGISTRY, DEPARTMENT_TO_AGENT
    from app.agents.lc_tools import ALL_TOOLS

    agents = []
    for name in ALL_AGENT_NAMES:
        # Determine departments this agent serves
        serves_depts = [dept for dept, agent in DEPARTMENT_TO_AGENT.items() if agent == name]
        agents.append({
            "agent_id": name,
            "name": name.replace("_", " ").title(),
            "departments": serves_depts,
            "framework": "LangGraph + LangChain",
            "status": "active"
        })
    return agents


def trigger_multi_agent_background(task_id: UUID, dept: Optional[str], input_text: str):
    from app.core.database import SessionLocal
    from app.agents.multi_agent_workflow import multi_agent_workflow_service
    from app.agents.multi_agent_registry import get_preferred_agent
    db2 = SessionLocal()
    try:
        task2 = db2.query(Task).filter(Task.id == task_id).first()
        preferred_agent = get_preferred_agent(dept) if dept else "operations_agent"
        db_worker = db2.query(DigitalWorker).filter(DigitalWorker.name == preferred_agent).first()
        record = AgentExecutionRecord(
            task_id=task_id.hex,
            worker_id=db_worker.id if db_worker else None,
            status="RUNNING",
            work_log="[]",
            proposed_output="{}"
        )
        db2.add(record)
        db2.commit()

        result = multi_agent_workflow_service.run(
            task_id=str(task_id),
            input_request=input_text,
            department=dept
        )

        record.status = result.get("status", "FAILED")
        record.work_log = json.dumps(result.get("workflow_logs", []))
        record.proposed_output = json.dumps(result.get("final_output", {}))
        db2.commit()

        if result.get("status") == "PENDING_APPROVAL":
            task2.status = "PENDING_APPROVAL"
        else:
            task2.status = "REVIEW"
        db2.commit()
        logger.info(f"Background multi-agent run completed for task {task_id}: {result.get('status')}")
    except Exception as e:
        logger.error(f"Background multi-agent run failed for task {task_id}: {e}")
    finally:
        db2.close()

@router.post("/run/{task_id}")
async def run_multi_agent(
    task_id: UUID,
    req: AgentRunRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(deps.get_db),
    current_user = Depends(deps.get_current_user)
):
    """
    Directly trigger the multi-agent workflow for an existing task.
    The workflow runs asynchronously in the background.
    """
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")

    dept = req.department
    if not dept and task.ai_extraction:
        dept = task.ai_extraction.department

    input_text = req.override_input or (
        f"Task Title: {task.title}\n"
        f"Department: {dept or 'Unknown'}\n"
        f"Priority: {task.priority}\n"
        f"Details:\n{task.description or task.title}"
    )

    background_tasks.add_task(trigger_multi_agent_background, task_id, dept, input_text)
    return {
        "message": f"Multi-agent workflow triggered for task {task_id}.",
        "task_id": str(task_id),
        "department": dept,
        "status": "RUNNING"
    }


@router.get("/plan/{task_id}")
def get_workflow_plan(task_id: UUID, db: Session = Depends(deps.get_db)):
    """
    Get the persisted execution plan and subtasks for a task.
    """
    from app.models.domain import ExecutionPlan
    plan = db.query(ExecutionPlan).filter(ExecutionPlan.task_id == task_id).first()
    
    if not plan:
        raise HTTPException(status_code=404, detail="No execution plan found for this task.")
        
    subtasks = []
    for st in plan.subtasks:
        subtasks.append({
            "id": str(st.id),
            "subtask_id": st.subtask_id,
            "step_order": st.step_order,
            "description": st.description,
            "assigned_agent": st.assigned_agent,
            "status": st.status,
            "result": st.result
        })
        
    return {
        "plan_id": str(plan.id),
        "task_id": str(plan.task_id),
        "objective": plan.objective,
        "status": plan.status,
        "subtasks": subtasks
    }


@router.get("/status/{task_id}")
def get_multi_agent_status(task_id: UUID, db: Session = Depends(deps.get_db)):
    """
    Get the latest multi-agent execution record for a task,
    including subtask breakdown and per-agent results.
    """
    record = db.query(AgentExecutionRecord).filter(
        AgentExecutionRecord.task_id == task_id
    ).order_by(AgentExecutionRecord.created_at.desc()).first()

    if not record:
        raise HTTPException(status_code=404, detail="No multi-agent execution found for this task.")

    work_log = json.loads(record.work_log) if record.work_log else []
    proposed = json.loads(record.proposed_output) if record.proposed_output else {}

    return {
        "record_id": str(record.id),
        "task_id": str(record.task_id),
        "worker_name": record.worker.name if record.worker else "Multi-Agent System",
        "status": record.status,
        "retry_count": record.retry_count,
        "workflow_logs": work_log,
        "final_output": proposed,
        "human_feedback": record.human_feedback,
        "created_at": record.created_at.isoformat() if record.created_at else None
    }


@router.post("/debug")
def debug_run(req: DebugRunRequest, current_user = Depends(deps.get_current_user)):
    """
    Run the multi-agent workflow with a free-form prompt for testing.
    Does not create any task records in the database.
    """
    from app.agents.multi_agent_workflow import multi_agent_workflow_service
    import uuid as _uuid

    task_id = req.task_id or str(_uuid.uuid4())
    logger.info(f"[DEBUG] Running multi-agent for task_id={task_id}, dept={req.department}")

    result = multi_agent_workflow_service.run(
        task_id=task_id,
        input_request=req.input_request,
        department=req.department
    )

    return {
        "task_id": task_id,
        "status": result.get("status"),
        "final_output": result.get("final_output"),
        "subtasks": result.get("subtasks"),
        "workflow_logs": result.get("workflow_logs"),
        "errors": result.get("errors")
    }
