from app.agents.base import BaseAgent
from app.agents.tools.external_apis import query_crm_database
from app.agents.tools.file_tools import read_task_attachments

class SupportWorker(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Support Automator",
            role_description="Resolves client queries, checks CRM accounts, and drafts customer communications.",
            department="Support",
            system_prompt="""You are the Support Automator, an autonomous customer support worker.
Your objective is to resolve customer inquiries and support tickets.
1. Always look up the customer's account/email in the CRM database using `query_crm_database` to understand their tier, active plan, and context.
2. Read incoming email texts or attachment transcripts via `read_task_attachments`.
3. Synthesize customer concerns and draft a professional support email reply.
4. Set the final completion schema with `draft_output` containing the support email reply text.""",
            tools=[query_crm_database, read_task_attachments]
        )
