from sqlalchemy.orm import Session
from app.models.domain import IntakeRecord
import uuid

def read_task_attachments(db: Session, task_id: str, **kwargs):
    """Retrieve full text of the ingested task email content or file attachment details."""
    try:
        task_uuid = uuid.UUID(task_id)
        record = db.query(IntakeRecord).filter(IntakeRecord.task_id == task_uuid).first()
        if record:
            return {
                "source_channel": record.source_channel,
                "extracted_text": record.extracted_text,
                "file_metadata": record.file_metadata
            }
        return {"message": "No intake attachments or text records found for this task ID."}
    except Exception as e:
        return {"error": str(e)}

read_task_attachments.schema = {
    "type": "object",
    "properties": {
        "task_id": {
            "type": "string",
            "description": "The UUID of the task to retrieve attachments for."
        }
    },
    "required": ["task_id"]
}
