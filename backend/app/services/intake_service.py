import json
import logging
from sqlalchemy.orm import Session
from typing import Optional, Any
from uuid import UUID

from app.models import Task, IntakeRecord
from app.services.file_processor import file_processor

logger = logging.getLogger("app.services.intake_service")

class IntakeService:
    def create_unified_task(
        self,
        db: Session,
        *,
        title: str,
        description: str,
        source_channel: str,  # GMAIL, SLACK, OUTLOOK, TEAMS, FILE_UPLOAD, MANUAL
        source_id: Optional[str] = None,
        extracted_text: Optional[str] = None,
        metadata_dict: Optional[dict] = None,
        created_by: Optional[UUID] = None,
        priority: str = "MEDIUM",
        status: str = "OPEN"
    ) -> Task:
        # 1. Create the unified Task
        db_task = Task(
            title=title,
            description=description,
            priority=priority,
            status=status,
            created_by=created_by
        )
        db.add(db_task)
        db.commit()
        db.refresh(db_task)

        # 2. Create the linked IntakeRecord
        metadata_json = json.dumps(metadata_dict) if metadata_dict else None
        db_intake = IntakeRecord(
            task_id=db_task.id,
            source_channel=source_channel,
            source_id=source_id,
            extracted_text=extracted_text,
            metadata_json=metadata_json
        )
        db.add(db_intake)
        db.commit()
        db.refresh(db_task)

        # 3. Trigger AI extraction and classification pipeline automatically
        try:
            from app.services.ai_service import ai_service
            result = ai_service.analyze_task(db, task_id=db_task.id)
            if result is None:
                # The task was deleted (e.g. personal/spam email)
                return None
            
            # Auto-assign the task based on the AI extraction
            from app.services.assignment_engine import assignment_engine
            assignment_engine.evaluate_and_assign(db, task_id=db_task.id)
            
            # Auto-generate Workflow Execution Plan
            from app.services.task_planning_service import task_planning_service
            task_planning_service.generate_plan(db, task_id=db_task.id)
            
            db.refresh(db_task)
            
            # Fix lazy-loading for serialization
            _ = db_task.assigned_employee
            
            # Auto-trigger Digital Worker
            import threading
            from app.api.multi_agent import trigger_multi_agent_background
            input_text = f"Task Title: {db_task.title}\nDepartment: {result.department}\nDetails:\n{db_task.description}"
            t = threading.Thread(target=trigger_multi_agent_background, args=(db_task.id, result.department, input_text))
            t.start()
            
        except Exception as e:
            logger.error(f"Auto AI analysis/planning failed for task {db_task.id}: {e}")

        return db_task


    def process_file_intake(
        self,
        db: Session,
        *,
        file_name: str,
        file_bytes: bytes,
        content_type: str,
        created_by: Optional[UUID] = None
    ) -> Task:
        # Save file to disk for pandas/agent analysis
        import uuid
        import os
        safe_filename = f"{uuid.uuid4().hex[:8]}_{file_name}"
        upload_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "static", "uploads"))
        os.makedirs(upload_dir, exist_ok=True)
        file_path = os.path.join(upload_dir, safe_filename)
        with open(file_path, "wb") as f:
            f.write(file_bytes)

        # Extract text based on file extension
        ext = file_name.split(".")[-1].lower() if "." in file_name else ""

        if ext == "pdf" or "pdf" in content_type:
            extracted_text = file_processor.parse_pdf(file_bytes)
        elif ext in ["doc", "docx"] or "word" in content_type or "officedocument" in content_type:
            extracted_text = file_processor.parse_docx(file_bytes)
        elif ext == "csv" or "csv" in content_type:
            extracted_text = file_processor.parse_csv(file_bytes)
        elif ext in ["txt", "text"] or "text/plain" in content_type:
            extracted_text = file_processor.parse_txt(file_bytes)
        elif ext in ["jpg", "jpeg", "png", "webp", "gif"] or "image" in content_type:
            extracted_text = file_processor.parse_image_ocr(file_bytes)
        else:
            extracted_text = f"[Unsupported File Format: {file_name}]"
            
        # Prepend the file path to the extracted text
        extracted_text = f"Saved locally at: {file_path}\n\n{extracted_text}"

        # Generate standard title and snippet description
        title = f"Document Ingestion: {file_name}"
        snippet = extracted_text[:200]
        description = (snippet + "...") if len(extracted_text) > 200 else snippet
        if not description.strip():
            description = f"Processed empty or binary file: {file_name}"

        return self.create_unified_task(
            db=db,
            title=title,
            description=description,
            source_channel="FILE_UPLOAD",
            source_id=file_name,
            extracted_text=extracted_text,
            metadata_dict={
                "file_name": file_name,
                "content_type": content_type,
                "file_size": len(file_bytes)
            },
            created_by=created_by
        )

intake_service = IntakeService()
