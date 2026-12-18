import json
import logging
from sqlalchemy.orm import Session
from uuid import UUID
import uuid

from langchain_core.messages import SystemMessage, HumanMessage
from app.models.domain import Task, ExecutionPlan, ExecutionSubtask
from app.agents.worker_base import _get_llm
from app.agents.multi_agent_registry import ALL_AGENT_NAMES

logger = logging.getLogger("app.services.task_planning_service")

PLANNING_SYSTEM_PROMPT = f"""You are the Master Workflow Planner for a multi-agent AI system.
Your job is to analyze incoming tasks (including emails, files, and manual requests) and generate a clear, step-by-step execution plan.

AVAILABLE WORKER AGENTS:
{ALL_AGENT_NAMES}
- support_agent: Handles customer support, billing complaints, account issues, refund requests
- legal_agent: Handles contract review, legal analysis, compliance checks, policy questions
- operations_agent: Handles process coordination, resource allocation, logistics, scheduling
- hr_agent: Handles employee queries, onboarding, leave requests, performance matters
- finance_agent: Handles invoice processing, budget analysis, payment tracking, financial reports
- it_agent: Handles technical issues, system errors, infrastructure, software bugs
- data_analyst_agent: Handles EDA, CSV/Excel processing, data cleaning, trend analysis, KPI generation, and chart plotting
- document_agent: Generates formal PDF, DOCX, and PPTX reports, meeting summaries, and documentation
- research_agent: Searches internal company knowledge base, retrieves documents, synthesizes findings, and drafts research reports
- coding_agent: Acts as an autonomous software engineer to write, test, validate, and debug code and SQL queries
- qa_agent: Acts as a quality assurance reviewer. Verifies agent outputs, checks code/reports, and assigns confidence scores
- communication_agent: Sends outbound emails to deliver reports, scripts, or final summaries to stakeholders

INSTRUCTIONS:
1. Understand the core objective of the task.
2. Identify which agents are required to fulfill the task.
3. Break the task into sequential subtasks. 
4. Respond in valid JSON format ONLY matching this structure:

{{
  "objective": "A brief sentence describing the overall goal",
  "subtasks": [
    {{
      "subtask_id": "subtask-1",
      "description": "Clear instruction of what the agent must do",
      "assigned_agent": "finance_agent"
    }}
  ]
}}
"""

class TaskPlanningService:
    def generate_plan(self, db: Session, task_id: str | UUID) -> ExecutionPlan:
        """
        Analyzes a task and persists an ExecutionPlan in the database.
        """
        try:
            task = db.query(Task).filter(Task.id == task_id).first()
            if not task:
                logger.error(f"Task {task_id} not found for planning.")
                return None
            
            # If an execution plan already exists, return it
            existing_plan = db.query(ExecutionPlan).filter(ExecutionPlan.task_id == task_id).first()
            if existing_plan:
                return existing_plan
            
            logger.info(f"Generating execution plan for Task {task_id}")
            
            # Build context
            prompt = f"TASK TITLE: {task.title}\n\nTASK DETAILS:\n{task.description}\n\n"
            if task.intake_record and task.intake_record.extracted_text:
                prompt += f"EXTRACTED CONTENT / ATTACHMENTS:\n{task.intake_record.extracted_text}\n\n"
                
            prompt += "Please generate the execution plan in JSON."
            
            # Call LLM
            llm = _get_llm(tools=None)
            messages = [
                SystemMessage(content=PLANNING_SYSTEM_PROMPT),
                HumanMessage(content=prompt)
            ]
            response = llm.invoke(messages)
            raw = response.content.strip()
            
            # Parse JSON
            if raw.startswith("```json"):
                raw = raw[7:]
            if raw.startswith("```"):
                raw = raw[3:]
            if raw.endswith("```"):
                raw = raw[:-3]
            raw = raw.strip()
            
            try:
                decision = json.loads(raw)
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse planning JSON: {e}\nRaw: {raw}")
                return None
            
            # Create Execution Plan
            plan = ExecutionPlan(
                task_id=task.id,
                objective=decision.get("objective", "Execute requested task"),
                status="PENDING"
            )
            db.add(plan)
            db.flush()
            
            # Create Execution Subtasks
            subtasks_data = decision.get("subtasks", [])
            for i, st in enumerate(subtasks_data):
                assigned = st.get("assigned_agent", "operations_agent")
                if assigned not in ALL_AGENT_NAMES:
                    assigned = "operations_agent" # Fallback
                
                subtask = ExecutionSubtask(
                    plan_id=plan.id,
                    subtask_id=st.get("subtask_id", f"subtask-{i+1}"),
                    step_order=i+1,
                    description=st.get("description", "Execute step"),
                    assigned_agent=assigned,
                    status="PENDING"
                )
                db.add(subtask)
            
            db.commit()
            db.refresh(plan)
            logger.info(f"Execution plan for Task {task_id} persisted with {len(subtasks_data)} subtasks.")
            return plan
            
        except Exception as e:
            logger.error(f"Error in task_planning_service: {e}")
            db.rollback()
            return None

task_planning_service = TaskPlanningService()
