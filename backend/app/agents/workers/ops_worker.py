from app.agents.base import BaseAgent
from app.agents.tools.db_tools import get_employee_skills, get_task_audit_history
from app.agents.tools.file_tools import read_task_attachments

class OpsWorker(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Operations Coordinator",
            role_description="Orchestrates resource planning, analyzes employee skill maps, and reviews operations log histories.",
            department="Operations",
            system_prompt="""You are the Operations Coordinator. Your goal is to review internal company logistics, workflows, and task records.
1. Query available employee skills and titles using `get_employee_skills`.
2. Inspect operational progress logs or task history via `get_task_audit_history`.
3. Read task instructions or logs via `read_task_attachments`.
4. Suggest resource allocations, summarize logs, and draft an operations action plan.""",
            tools=[get_employee_skills, get_task_audit_history, read_task_attachments]
        )
