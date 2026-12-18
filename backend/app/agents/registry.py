from sqlalchemy.orm import Session
from app.models.agent_workforce import DigitalWorker
from app.agents.workers.support_worker import SupportWorker
from app.agents.workers.legal_worker import LegalWorker
from app.agents.workers.ops_worker import OpsWorker
import json

AGENT_WORKERS = {
    "Support": SupportWorker,
    "Customer Support": SupportWorker,
    "Legal": LegalWorker,
    "Operations": OpsWorker
}

def get_agent_for_task(department: str):
    worker_class = AGENT_WORKERS.get(department)
    if worker_class:
        return worker_class()
    return None

def seed_digital_workers(db: Session):
    """Inserts or updates the AI Digital Workers in the database registry."""
    for dept, worker_class in AGENT_WORKERS.items():
        instance = worker_class()
        db_worker = db.query(DigitalWorker).filter(DigitalWorker.name == instance.name).first()
        allowed_tools = [t.__name__ for t in instance.tools]
        if not db_worker:
            db_worker = DigitalWorker(
                name=instance.name,
                department=instance.department,
                role_description=instance.role_description,
                system_prompt=instance.system_prompt,
                allowed_tools=json.dumps(allowed_tools),
                is_active=True
            )
            db.add(db_worker)
            print(f"Seeded AI Digital Worker: {instance.name}")
        else:
            db_worker.department = instance.department
            db_worker.role_description = instance.role_description
            db_worker.system_prompt = instance.system_prompt
            db_worker.allowed_tools = json.dumps(allowed_tools)
    db.commit()
