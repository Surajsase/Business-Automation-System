from sqlalchemy.orm import Session

def query_crm_database(db: Session, customer_email: str, **kwargs):
    """Lookup customer profile, support history, subscription tier, and SLA level from CRM database."""
    email_lower = customer_email.lower() if customer_email else ""
    if "corporate" in email_lower or "partner" in email_lower:
        return {
            "customer": customer_email,
            "status": "ACTIVE",
            "tier": "ENTERPRISE",
            "sla_hours": 12,
            "open_tickets": 0,
            "notes": "Premium enterprise account. Require manager sign-off on invoice updates."
        }
    return {
        "customer": customer_email,
        "status": "ACTIVE",
        "tier": "STANDARD",
        "sla_hours": 48,
        "open_tickets": 1,
        "notes": "Standard retail support path."
    }

query_crm_database.schema = {
    "type": "object",
    "properties": {
        "customer_email": {
            "type": "string",
            "description": "The email address of the customer to lookup."
        }
    },
    "required": ["customer_email"]
}

def verify_compliance_rules(db: Session, document_type: str, text_content: str, **kwargs):
    """Audit legal agreements or drafted compliance files for critical clauses (e.g., Governing Law, Liability)."""
    text_lower = text_content.lower() if text_content else ""
    missing_clauses = []
    if "governing law" not in text_lower:
        missing_clauses.append("Governing Law Clause (California Jurisdiction)")
    if "confidentiality" not in text_lower:
        missing_clauses.append("Confidentiality Scope Clause")
    if "termination" not in text_lower:
        missing_clauses.append("Termination Clause")

    return {
        "compliant": len(missing_clauses) == 0,
        "document_type": document_type,
        "missing_clauses": missing_clauses,
        "guideline_check_timestamp": "2026-06-14"
    }

verify_compliance_rules.schema = {
    "type": "object",
    "properties": {
        "document_type": {
            "type": "string",
            "description": "Type of legal document to check (e.g. 'NDA', 'SOW', 'Contract')"
        },
        "text_content": {
            "type": "string",
            "description": "Full text content of the agreement to analyze."
        }
    },
    "required": ["document_type", "text_content"]
}
