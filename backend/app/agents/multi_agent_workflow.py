"""
Multi-Agent Workflow Graph
===========================
Compiles the LangGraph StateGraph that connects the Manager Agent to all
Worker Agents in a hub-and-spoke architecture:

    [intake] → [MANAGER] ⇄ [support_agent]
                         ⇄ [legal_agent]
                         ⇄ [operations_agent]
                         ⇄ [hr_agent]
                         ⇄ [finance_agent]
                         ⇄ [it_agent]
                         → [END]

The Manager runs first, routes to a worker, the worker returns control
to the Manager, which routes again until all subtasks are complete.
"""
import json
import logging
import uuid
from datetime import datetime
from typing import Dict, Any
from uuid import UUID as UUIDType

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from app.agents.state import MultiAgentState
from app.agents.manager_agent import manager_agent, manager_router
from app.agents.multi_agent_registry import (
    WORKER_REGISTRY,
    ALL_AGENT_NAMES,
    get_preferred_agent,
)
from app.agents.memory import get_memory, clear_memory

logger = logging.getLogger("app.agents.multi_agent_workflow")


# ──────────────────────────────────────────────
# Build Graph
# ──────────────────────────────────────────────

def build_multi_agent_graph() -> StateGraph:
    """
    Compiles and returns the full multi-agent LangGraph.
    """
    builder = StateGraph(MultiAgentState)

    # Add Manager node
    builder.add_node("MANAGER", manager_agent)

    # Add all Worker nodes
    for agent_name, agent_fn in WORKER_REGISTRY.items():
        builder.add_node(agent_name, agent_fn)

    # Entry point: always start with the Manager
    builder.set_entry_point("MANAGER")

    # Manager routes to workers or END
    routing_map = {name: name for name in ALL_AGENT_NAMES}
    routing_map["FINISH"] = END

    builder.add_conditional_edges(
        "MANAGER",
        manager_router,
        routing_map
    )

    # Every worker returns to the Manager
    for agent_name in ALL_AGENT_NAMES:
        builder.add_edge(agent_name, "MANAGER")

    memory = MemorySaver()
    return builder.compile(checkpointer=memory)


# Singleton — compiled once at module load
multi_agent_graph = build_multi_agent_graph()


# ──────────────────────────────────────────────
# Service Class (called by agent_workflow.py)
# ──────────────────────────────────────────────

class MultiAgentWorkflowService:
    """
    High-level service that wraps the compiled LangGraph multi-agent graph.
    Called by the `ai_worker_agent` node in agent_workflow.py.
    """

    def run(
        self,
        task_id: str,
        input_request: str,
        department: str = None
    ) -> Dict[str, Any]:
        """
        Execute the multi-agent workflow for a given task.

        Returns a dict:
          {
            "status": "PENDING_APPROVAL" | "COMPLETED" | "FAILED",
            "final_output": { summary, draft_output, database_updates },
            "workflow_logs": [...],
            "subtasks": [...]
          }
        """
        logger.info(f"[MultiAgentWorkflow] Starting for task {task_id}, dept={department}")

        # Load initial subtasks from DB if available
        initial_subtasks = []
        try:
            from app.core.database import SessionLocal
            from app.models.domain import ExecutionPlan
            db = SessionLocal()
            plan = db.query(ExecutionPlan).filter(ExecutionPlan.task_id == UUIDType(task_id)).first()
            if plan:
                for st in plan.subtasks:
                    initial_subtasks.append({
                        "id": st.subtask_id,
                        "description": st.description,
                        "assigned_agent": st.assigned_agent,
                        "status": st.status,
                        "result": st.result
                    })
            db.close()
        except Exception as e:
            logger.error(f"[MultiAgentWorkflow] Failed to load DB plan: {e}")

        # Initial state
        initial_state: MultiAgentState = {
            "task_id": task_id,
            "input_request": input_request,
            "department": department,
            "subtasks": initial_subtasks,
            "next_agent": "MANAGER",
            "memory": get_memory(task_id),
            "messages": [],
            "final_output": None,
            "errors": [],
            "workflow_logs": []
        }

        config = {"configurable": {"thread_id": task_id}}

        try:
            final_state = multi_agent_graph.invoke(initial_state, config=config)
        except Exception as e:
            logger.error(f"[MultiAgentWorkflow] Graph execution failed: {e}")
            return {
                "status": "FAILED",
                "final_output": {
                    "summary": f"Multi-agent workflow failed: {str(e)}",
                    "draft_output": "",
                    "database_updates": {}
                },
                "workflow_logs": [],
                "subtasks": []
            }
        finally:
            clear_memory(task_id)

        final_output = final_state.get("final_output") or {}
        subtasks = final_state.get("subtasks", [])
        workflow_logs = final_state.get("workflow_logs", [])
        errors = final_state.get("errors", [])

        # Determine status
        all_done = all(st["status"] in ("DONE", "FAILED") for st in subtasks) if subtasks else True
        any_failed = any(st["status"] == "FAILED" for st in subtasks)

        if final_output.get("summary") and all_done and not any_failed:
            status = "PENDING_APPROVAL"
        elif all_done and any_failed:
            status = "FAILED"
        else:
            status = "FAILED"

        logger.info(f"[MultiAgentWorkflow] Completed task {task_id} → status={status}")

        return {
            "status": status,
            "final_output": final_output,
            "workflow_logs": workflow_logs,
            "subtasks": subtasks,
            "errors": errors
        }


multi_agent_workflow_service = MultiAgentWorkflowService()
