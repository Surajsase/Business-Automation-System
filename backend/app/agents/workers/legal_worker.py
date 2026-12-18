from app.agents.base import BaseAgent
from app.agents.tools.external_apis import verify_compliance_rules
from app.agents.tools.file_tools import read_task_attachments

class LegalWorker(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Legal Auditor",
            role_description="Audits contracts, reviews service agreements, and checks governing rules/NDAs for compliance.",
            department="Legal",
            system_prompt="""You are the Legal Auditor. Your goal is to review contract drafts and verify standard corporate compliance.
1. Load and read the contract attachment using `read_task_attachments`.
2. Run compliance audit checks via `verify_compliance_rules` supplying the document type (e.g. SOW, NDA) and the text content.
3. If there are missing clauses (e.g., California Jurisdiction, Governing Law, Confidentiality), document them in detail.
4. Compose a proposed summary statement of compliance/non-compliance, outlining the fixes required.""",
            tools=[verify_compliance_rules, read_task_attachments]
        )
