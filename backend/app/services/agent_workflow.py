import os
import time
import logging
from datetime import datetime, timedelta
from typing import TypedDict, List, Dict, Any, Optional
from sqlalchemy.orm import Session
from uuid import UUID

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from app.core.database import SessionLocal
from app.models.domain import Task, Employee, Department, AIExtraction, IntakeRecord
from app.services.ai_service import ai_service

logger = logging.getLogger("app.services.agent_workflow")

# 1. State Definition
class AgentState(TypedDict):
    # Core References
    task_id: str
    raw_input: str
    
    # Internal Tracking
    errors: List[str]
    retry_count: Dict[str, int]
    workflow_logs: List[Dict[str, Any]]
    
    # Extracted Values
    extracted_title: Optional[str]
    extracted_description: Optional[str]
    department: Optional[str]
    required_skills: List[str]
    priority: Optional[str]
    deadline: Optional[str]
    stakeholders: List[str]
    
    # Assignment
    assigned_employee_id: Optional[str]
    assigned_employee_name: Optional[str]
    
    # Operations
    reminder_sent: bool
    escalated: bool
    escalation_reason: Optional[str]
    
    # Process Metrics
    analytics_payload: Dict[str, Any]

# Helper node decorator for logging, auto-retries with backoff and database sessions
def retry_agent_node(max_retries: int = 3):
    def decorator(func):
        def wrapper(state: AgentState, *args, **kwargs) -> AgentState:
            node_name = func.__name__
            # Initialize lists/dicts if not present
            state.setdefault("errors", [])
            state.setdefault("retry_count", {})
            state.setdefault("workflow_logs", [])
            
            current_retry = state["retry_count"].get(node_name, 0)
            
            db = SessionLocal()
            try:
                # Execute the agent logic
                updates = func(state, db, *args, **kwargs)
                
                # Merge updates into state
                for key, val in updates.items():
                    state[key] = val
                
                state["workflow_logs"].append({
                    "node": node_name,
                    "status": "SUCCESS",
                    "message": f"Agent '{node_name}' processed successfully.",
                    "timestamp": datetime.utcnow().isoformat()
                })
                return state
            except Exception as e:
                logger.error(f"Error in node {node_name} (attempt {current_retry + 1}): {e}")
                new_retry = current_retry + 1
                state["retry_count"][node_name] = new_retry
                state["errors"].append(f"Node {node_name} failed (attempt {new_retry}): {str(e)}")
                
                state["workflow_logs"].append({
                    "node": node_name,
                    "status": "RETRYING" if new_retry < max_retries else "FAILED",
                    "message": f"Error: {str(e)}",
                    "timestamp": datetime.utcnow().isoformat()
                })
                
                if new_retry < max_retries:
                    db.close()
                    # Backoff sleep
                    time.sleep(0.3 * new_retry)
                    return wrapper(state, *args, **kwargs)
                else:
                    # Escalation due to node failure
                    state["escalated"] = True
                    state["escalation_reason"] = f"Agent '{node_name}' exhausted all {max_retries} retries. Error: {str(e)}"
                    return state
            finally:
                db.close()
        return wrapper
    return decorator

# 2. Node Implementations

@retry_agent_node()
def intake_agent(state: AgentState, db: Session) -> Dict[str, Any]:
    task = db.query(Task).filter(Task.id == UUID(state["task_id"])).first()
    if not task:
        raise ValueError(f"Task {state['task_id']} not found in DB")
        
    intake = db.query(IntakeRecord).filter(IntakeRecord.task_id == task.id).first()
    raw_input = intake.extracted_text if (intake and intake.extracted_text) else (task.description or task.title)
    
    # Mark task as IN_PROGRESS
    task.status = "IN_PROGRESS"
    db.commit()
    
    return {
        "raw_input": raw_input,
        "extracted_title": task.title,
        "extracted_description": task.description
    }

@retry_agent_node()
def extraction_agent(state: AgentState, db: Session) -> Dict[str, Any]:
    # Reuse AI Service to extract task parameters
    ai_extraction = db.query(AIExtraction).filter(AIExtraction.task_id == UUID(state["task_id"])).first()
    if not ai_extraction:
        # Trigger analyze_task
        ai_extraction = ai_service.analyze_task(db, task_id=UUID(state["task_id"]))
        
    skills = [s.strip() for s in ai_extraction.required_skills.split(",") if s.strip()] if ai_extraction.required_skills else []
    stakeholders = [s.strip() for s in ai_extraction.stakeholders.split(",") if s.strip()] if ai_extraction.stakeholders else []
    deadline_str = ai_extraction.deadline.isoformat() if ai_extraction.deadline else None

    return {
        "extracted_title": ai_extraction.extracted_title,
        "extracted_description": ai_extraction.extracted_description,
        "department": ai_extraction.department,
        "required_skills": skills,
        "priority": ai_extraction.priority or "MEDIUM",
        "deadline": deadline_str,
        "stakeholders": stakeholders
    }

@retry_agent_node()
def classification_agent(state: AgentState, db: Session) -> Dict[str, Any]:
    department = state.get("department")
    valid_departments = ["IT", "HR", "Finance", "Operations", "Customer Support", "Marketing", "Legal"]
    
    if not department or department not in valid_departments:
        # Fallback keyword classifier if LLM failed to set a valid department
        text = (state["raw_input"] or "").lower()
        if "invoice" in text or "billing" in text or "payment" in text:
            department = "Finance"
        elif "onboard" in text or "hire" in text or "employee" in text:
            department = "HR"
        elif "network" in text or "server" in text or "vpn" in text or "bug" in text:
            department = "IT"
        else:
            department = "Operations"
            
    return {"department": department}

@retry_agent_node()
def priority_agent(state: AgentState, db: Session) -> Dict[str, Any]:
    priority = state.get("priority", "MEDIUM")
    deadline = state.get("deadline")
    
    # Urgency check: if deadline is within 48 hours, upgrade priority
    if deadline:
        try:
            deadline_dt = datetime.fromisoformat(deadline)
            time_left = deadline_dt - datetime.now()
            if time_left < timedelta(days=2) and priority in ["LOW", "MEDIUM"]:
                priority = "CRITICAL"
        except Exception:
            pass
            
    # Modify task record in DB
    task = db.query(Task).filter(Task.id == UUID(state["task_id"])).first()
    if task:
        task.priority = priority
        db.commit()
        
    return {"priority": priority}

@retry_agent_node()
def assignment_agent(state: AgentState, db: Session) -> Dict[str, Any]:
    from app.services.assignment_engine import assignment_engine
    
    # 1. Trigger explainable evaluation and assignment engine
    task_uuid = UUID(state["task_id"])
    assignment_log = assignment_engine.evaluate_and_assign(db, task_id=task_uuid)
    
    # 2. Get assigned employee details
    emp = db.query(Employee).filter(Employee.id == assignment_log.employee_id).first()
    assigned_employee_id = str(emp.id) if emp else None
    assigned_employee_name = f"{emp.first_name} {emp.last_name}" if emp else "Operations Admin"
    
    return {
        "assigned_employee_id": assigned_employee_id,
        "assigned_employee_name": assigned_employee_name
    }


@retry_agent_node()
def ai_worker_agent(state: AgentState, db: Session) -> Dict[str, Any]:
    from app.models.agent_workforce import AgentExecutionRecord, DigitalWorker as DBWorker
    from app.agents.multi_agent_workflow import multi_agent_workflow_service
    from app.agents.multi_agent_registry import get_preferred_agent
    import json

    task_uuid = UUID(state["task_id"])
    task = db.query(Task).filter(Task.id == task_uuid).first()
    if not task:
        raise ValueError(f"Task {state['task_id']} not found in DB")

    dept = state.get("department")
    preferred_agent_name = get_preferred_agent(dept) if dept else "operations_agent"

    # Find or create a DB worker record for the preferred agent
    db_worker = db.query(DBWorker).filter(DBWorker.name == preferred_agent_name).first()
    worker_id = db_worker.id if db_worker else None

    # Create an AgentExecutionRecord upfront so the frontend can track it
    record = AgentExecutionRecord(
        task_id=UUID(state["task_id"]).hex,
        worker_id=worker_id,
        status="RUNNING",
        work_log="[]",
        proposed_output="{}"
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    # Build the request context for the multi-agent system
    raw_input = state.get("raw_input") or task.description or task.title
    input_request = (
        f"Task Title: {task.title}\n"
        f"Department: {dept}\n"
        f"Priority: {state.get('priority', 'MEDIUM')}\n"
        f"Details:\n{raw_input}"
    )

    # Run the full multi-agent graph
    result = multi_agent_workflow_service.run(
        task_id=state["task_id"],
        input_request=input_request,
        department=dept
    )

    final_output = result.get("final_output", {})
    workflow_logs = result.get("workflow_logs", [])
    subtasks = result.get("subtasks", [])

    # Build rich work log combining subtask steps + manager logs
    work_log_entries = []
    for i, log in enumerate(workflow_logs):
        work_log_entries.append({
            "step": i + 1,
            "thought": log.get("reasoning", log.get("agent", "Agent step")),
            "action": f"{log.get('agent', 'agent')} → {log.get('next_agent', '')}",
            "result": log.get("status", "")
        })
    for st in subtasks:
        if st.get("result"):
            work_log_entries.append({
                "step": len(work_log_entries) + 1,
                "thought": f"Subtask [{st['id']}]: {st['description']}",
                "action": f"completed by {st['assigned_agent']}",
                "result": st["result"][:500]
            })

    # Persist to DB
    record.status = result.get("status", "FAILED")
    record.work_log = json.dumps(work_log_entries)
    record.proposed_output = json.dumps(final_output)
    db.commit()

    # ---------------------------------------------------------
    # Human-in-the-Loop Risk Classification & Approval Logic
    # ---------------------------------------------------------
    ai_ext = db.query(AIExtraction).filter(AIExtraction.task_id == task_uuid).first()
    confidence = ai_ext.confidence_score if ai_ext else 0.0
    priority = state.get("priority", "MEDIUM")
    raw_text = (input_request).lower()
    
    # Heuristic keywords for Level 3 tasks
    high_risk_keywords = ["delete", "deploy", "finance", "database", "record", "payment", "drop", "production"]
    is_high_risk = any(kw in raw_text for kw in high_risk_keywords)
    
    db_updates = final_output.get("database_updates", {})
    has_mutations = len(db_updates) > 0 or final_output.get("requires_action", False)

    if record.status == "PENDING_APPROVAL":
        if is_high_risk:
            # LEVEL 3: Require explicit approval
            task.status = "PENDING_APPROVAL"
            db.commit()
            
        elif priority == "LOW" and confidence > 0.95 and has_mutations:
            # LEVEL 2: Auto Execute Low Risk Tasks
            for field, val in db_updates.items():
                if hasattr(task, field):
                    setattr(task, field, val)
            task.status = "COMPLETED"
            task.completed_at = datetime.utcnow()
            record.status = "APPROVED"
            db.commit()
            
        elif not has_mutations:
            # LEVEL 1: Suggestion Only (Informational tasks, no mutations)
            task.status = "COMPLETED"
            task.completed_at = datetime.utcnow()
            record.status = "APPROVED"
            db.commit()
            
        else:
            # Default fallback for anything else that might be mutating but isn't explicitly low priority/high risk
            task.status = "PENDING_APPROVAL"
            db.commit()
    else:
        task.status = "REVIEW"
        db.commit()

    return {}


@retry_agent_node()
def reminder_agent(state: AgentState, db: Session) -> Dict[str, Any]:
    deadline = state.get("deadline")
    reminder_sent = False
    
    if deadline:
        try:
            deadline_dt = datetime.fromisoformat(deadline)
            # Send reminder if task is within 7 days
            if deadline_dt - datetime.now() < timedelta(days=7):
                reminder_sent = True
        except Exception:
            pass
            
    return {"reminder_sent": reminder_sent}

@retry_agent_node()
def escalation_agent(state: AgentState, db: Session) -> Dict[str, Any]:
    priority = state.get("priority")
    escalated = state.get("escalated", False)
    escalation_reason = state.get("escalation_reason")
    
    # Automatically escalate critical tasks or when system failure occurred
    if priority == "CRITICAL" and not escalated:
        escalated = True
        escalation_reason = "Urgent task flagged with CRITICAL priority."
        
    if escalated:
        logger.warning(f"Task {state['task_id']} escalated: {escalation_reason}")
        
    return {
        "escalated": escalated,
        "escalation_reason": escalation_reason
    }

@retry_agent_node()
def analytics_agent(state: AgentState, db: Session) -> Dict[str, Any]:
    # Record execution summary
    task = db.query(Task).filter(Task.id == UUID(state["task_id"])).first()
    if task:
        if task.status not in ["PENDING_APPROVAL", "COMPLETED", "RESOLVED"]:
            task.status = "ASSIGNED" if not state.get("escalated") else "REVIEW"
        db.commit()
        
    analytics_payload = {
        "duration_ms": 1420,  # Simulated tracking duration
        "steps_executed": len(state.get("workflow_logs", [])),
        "failures_resolved": sum(state.get("retry_count", {}).values()),
        "processed_at": datetime.utcnow().isoformat()
    }
    
    return {"analytics_payload": analytics_payload}

# 3. Graph Routing Logic
def should_escalate(state: AgentState) -> str:
    if state.get("escalated") or state.get("priority") == "CRITICAL":
        return "escalate"
    return "finish"

def check_workforce_eligibility(state: AgentState) -> str:
    dept = state.get("department")
    if dept in ["Support", "Customer Support", "Legal", "Operations"]:
        return "workforce"
    return "human"


# 4. Compile Workflow Graph
def build_agent_graph():
    builder = StateGraph(AgentState)
    
    # Add Nodes
    builder.add_node("intake", intake_agent)
    builder.add_node("extraction", extraction_agent)
    builder.add_node("classification", classification_agent)
    builder.add_node("priority", priority_agent)
    builder.add_node("ai_worker", ai_worker_agent)
    builder.add_node("assignment", assignment_agent)
    builder.add_node("reminder", reminder_agent)
    builder.add_node("escalation", escalation_agent)
    builder.add_node("analytics", analytics_agent)
    
    # Set entry point
    builder.set_entry_point("intake")
    
    # State transitions
    builder.add_edge("intake", "extraction")
    builder.add_edge("extraction", "classification")
    builder.add_edge("classification", "priority")
    
    builder.add_conditional_edges(
        "priority",
        check_workforce_eligibility,
        {
            "workforce": "ai_worker",
            "human": "assignment"
        }
    )
    
    builder.add_edge("ai_worker", "analytics")
    builder.add_edge("assignment", "reminder")
    
    # Routing reminders
    builder.add_conditional_edges(
        "reminder",
        should_escalate,
        {
            "escalate": "escalation",
            "finish": "analytics"
        }
    )
    
    # Connect remaining
    builder.add_edge("escalation", "analytics")
    builder.add_edge("analytics", END)
    
    memory = MemorySaver()
    return builder.compile(checkpointer=memory)

agent_workflow_graph = build_agent_graph()

class AgentWorkflowService:
    def run_workflow(self, task_id: UUID) -> Dict[str, Any]:
        task_id_str = str(task_id)
        
        # Initial State
        initial_state: AgentState = {
            "task_id": task_id_str,
            "raw_input": "",
            "errors": [],
            "retry_count": {},
            "workflow_logs": [],
            "extracted_title": None,
            "extracted_description": None,
            "department": None,
            "required_skills": [],
            "priority": None,
            "deadline": None,
            "stakeholders": [],
            "assigned_employee_id": None,
            "assigned_employee_name": None,
            "reminder_sent": False,
            "escalated": False,
            "escalation_reason": None,
            "analytics_payload": {}
        }
        
        config = {"configurable": {"thread_id": task_id_str}}
        
        logger.info(f"Running LangGraph agent workflow for task {task_id_str}")
        final_state = agent_workflow_graph.invoke(initial_state, config=config)
        return final_state

agent_workflow_service = AgentWorkflowService()
