"""
LangChain Tool Definitions (Multi-Agent Edition)
=================================================
Wraps existing backend functions as @tool-decorated LangChain tools so they
can be bound to any LLM via `llm.bind_tools([...])` and invoked natively by
the LangGraph ToolNode.
"""
import uuid
import logging
from typing import Optional
from langchain_core.tools import tool
from sqlalchemy.orm import Session

logger = logging.getLogger("app.agents.lc_tools")


# ──────────────────────────────────────────────
# Database Tools
# ──────────────────────────────────────────────

@tool
def get_employee_skills(db_session_key: str = "default") -> list:
    """
    Fetch all registered employee profiles, job titles, and their skill sets.
    Returns a list of dicts with name, job_title, and skills.
    Use this when you need to understand which humans are available or qualified.
    """
    from app.core.database import SessionLocal
    from app.models.domain import Employee
    db: Session = SessionLocal()
    try:
        employees = db.query(Employee).all()
        return [{
            "name": f"{e.first_name} {e.last_name}",
            "job_title": e.job_title,
            "skills": e.skills,
            "availability": e.availability_status
        } for e in employees]
    except Exception as e:
        logger.error(f"get_employee_skills failed: {e}")
        return [{"error": str(e)}]
    finally:
        db.close()


@tool
def get_task_audit_history(task_id: str) -> list:
    """
    Fetch historical audit logs showing all state transitions for a given task UUID.
    Returns a list of audit entries with old_status, new_status, notes, and timestamp.
    Use this to understand a task's history before taking action.
    """
    from app.core.database import SessionLocal
    from app.models.domain import TaskAuditLog
    db: Session = SessionLocal()
    try:
        task_uuid = uuid.UUID(task_id)
        logs = db.query(TaskAuditLog).filter(TaskAuditLog.task_id == task_uuid).all()
        return [{
            "old_status": l.old_status,
            "new_status": l.new_status,
            "notes": l.notes,
            "created_at": l.created_at.isoformat() if l.created_at else None
        } for l in logs]
    except Exception as e:
        logger.error(f"get_task_audit_history failed: {e}")
        return [{"error": str(e)}]
    finally:
        db.close()


@tool
def get_task_details(task_id: str) -> dict:
    """
    Retrieve the full task record including title, description, status, priority,
    department, AI extraction data, and assigned employee information.
    Use this as your first action to understand the task before planning.
    """
    from app.core.database import SessionLocal
    from app.models.domain import Task
    db: Session = SessionLocal()
    try:
        task_uuid = uuid.UUID(task_id)
        task = db.query(Task).filter(Task.id == task_uuid).first()
        if not task:
            return {"error": f"Task {task_id} not found."}

        result = {
            "id": str(task.id),
            "title": task.title,
            "description": task.description,
            "status": task.status,
            "priority": task.priority,
        }
        if task.ai_extraction:
            result["department"] = task.ai_extraction.department
            result["required_skills"] = task.ai_extraction.required_skills
            result["estimated_effort"] = task.ai_extraction.estimated_effort
            result["confidence_score"] = task.ai_extraction.confidence_score
        if task.assigned_employee:
            result["assigned_to"] = f"{task.assigned_employee.first_name} {task.assigned_employee.last_name}"
        return result
    except Exception as e:
        logger.error(f"get_task_details failed: {e}")
        return {"error": str(e)}
    finally:
        db.close()


# ──────────────────────────────────────────────
# File / Intake Tools
# ──────────────────────────────────────────────

@tool
def read_task_attachments(task_id: str) -> dict:
    """
    Retrieve the full text of the ingested task email content or file attachment.
    Returns source_channel, extracted_text, and any metadata.
    Use this to get the original raw request that was processed.
    """
    from app.core.database import SessionLocal
    from app.models.domain import IntakeRecord
    db: Session = SessionLocal()
    try:
        task_uuid = uuid.UUID(task_id)
        record = db.query(IntakeRecord).filter(IntakeRecord.task_id == task_uuid).first()
        if record:
            return {
                "source_channel": record.source_channel,
                "extracted_text": record.extracted_text,
                "metadata": record.metadata_json
            }
        return {"message": "No intake attachments found for this task ID."}
    except Exception as e:
        logger.error(f"read_task_attachments failed: {e}")
        return {"error": str(e)}
    finally:
        db.close()


# ──────────────────────────────────────────────
# Data Analysis Tools
# ──────────────────────────────────────────────
from app.agents.tools.data_tools import execute_data_analysis

# ──────────────────────────────────────────────
# Document Generation Tools
# ──────────────────────────────────────────────
from app.agents.tools.document_tools import execute_document_generation

# ──────────────────────────────────────────────
# Research Tools
# ──────────────────────────────────────────────
from app.agents.tools.research_tools import search_knowledge_base, read_internal_document

# ──────────────────────────────────────────────
# Coding Tools
# ──────────────────────────────────────────────
from app.agents.tools.coding_tools import write_code_artifact, validate_code_syntax, execute_python_test

# ──────────────────────────────────────────────
# QA Tools
# ──────────────────────────────────────────────
from app.agents.tools.qa_tools import evaluate_text_output, evaluate_code_artifact, generate_confidence_score

# ──────────────────────────────────────────────
# Communication Tools
# ──────────────────────────────────────────────
from app.agents.tools.communication_tools import send_email_notification

# ──────────────────────────────────────────────
# Tool Registry
# ──────────────────────────────────────────────

# Core tools available to all worker agents
CORE_TOOLS = [get_task_details, read_task_attachments]

# Extended tools for agents with data access
DATA_TOOLS = [get_task_details, read_task_attachments, get_employee_skills, get_task_audit_history]

# Tools specifically for Data Analyst
ANALYST_TOOLS = [get_task_details, read_task_attachments, execute_data_analysis]

# Tools specifically for Document Agent
DOCUMENT_TOOLS = [get_task_details, read_task_attachments, execute_document_generation]

# Tools specifically for Research Agent (Includes Document Tools to generate reports)
RESEARCH_TOOLS = [get_task_details, read_task_attachments, search_knowledge_base, read_internal_document, execute_document_generation]

# Tools specifically for Coding Agent
CODING_TOOLS = [get_task_details, read_task_attachments, write_code_artifact, validate_code_syntax, execute_python_test]

# Tools specifically for QA Agent
QA_TOOLS = [get_task_details, read_task_attachments, evaluate_text_output, evaluate_code_artifact, generate_confidence_score]

# Tools specifically for Communication Agent
COMM_TOOLS = [get_task_details, read_task_attachments, send_email_notification]

# All available tools
ALL_TOOLS = [get_task_details, read_task_attachments, get_employee_skills, get_task_audit_history, execute_data_analysis, execute_document_generation, search_knowledge_base, read_internal_document, write_code_artifact, validate_code_syntax, execute_python_test, evaluate_text_output, evaluate_code_artifact, generate_confidence_score, send_email_notification]

TOOL_MAP = {t.name: t for t in ALL_TOOLS}
