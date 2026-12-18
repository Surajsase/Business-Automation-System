from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID

from app.core.database import get_db
from app.api.deps import get_current_user
from app.schemas.ai import AIExtractionResponse
from app.services.ai_service import ai_service
from app.models import User

from pydantic import BaseModel
from app.services.intake_service import intake_service

class ChatRequest(BaseModel):
    content: str

router = APIRouter()

@router.post("/process_intake")
def process_intake(request: ChatRequest, db: Session = Depends(get_db)):
    # Basic intent routing
    msg = request.content.strip().lower()
    if msg.startswith("create task") or msg.startswith("add task"):
        task = intake_service.create_unified_task(
            db=db,
            title=f"Chat: {request.content[:30]}...",
            description=request.content,
            source_channel="CHAT",
            extracted_text=request.content
        )
        extraction = ai_service.analyze_task(db, task.id)
        return {
            "response": f"Task created and identified! Category: {extraction.department}. Priority: {extraction.priority}. Estimated effort: {extraction.estimated_effort or 'Unknown'}.",
            "category": extraction.department
        }
    
    # Otherwise, conversational mode
    response_text = ai_service.chat(request.content)
    return {
        "response": response_text
    }

@router.post("/analyze/{task_id}", response_model=AIExtractionResponse)
def analyze_task_endpoint(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        extraction = ai_service.analyze_task(db, task_id=task_id)
        return AIExtractionResponse.model_validate(extraction)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to analyze task: {str(e)}"
        )

@router.get("/ai-status/{task_id}", response_model=AIExtractionResponse)
def get_task_ai_status_endpoint(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from app.models.domain import AIExtraction
    extraction = db.query(AIExtraction).filter(AIExtraction.task_id == task_id).first()
    if not extraction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="AI extraction not found for this task"
        )
    return AIExtractionResponse.model_validate(extraction)
