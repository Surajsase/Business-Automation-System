from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.domain import User
from app.services.ml_analytics_service import ml_analytics_service
from app.tasks.scheduler import train_ml_models
from pydantic import BaseModel

router = APIRouter()

class TrainResponse(BaseModel):
    message: str

class TaskPredictionRequest(BaseModel):
    task_id: str

@router.post("/train", response_model=TrainResponse)
def trigger_training(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
):
    """
    Manually triggers the ML training pipeline in the background.
    """
    background_tasks.add_task(train_ml_models.delay)
    return {"message": "ML training pipeline started in the background."}

@router.post("/predict/task")
def predict_task(
    req: TaskPredictionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Predicts priority, SLA breach probability, and duration for a given task.
    """
    predictions = ml_analytics_service.get_task_predictions(db, req.task_id)
    if not predictions:
        raise HTTPException(status_code=404, detail="Task not found or predictions unavailable.")
        
    return predictions

@router.get("/forecast/workforce")
def forecast_workforce(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Returns predicted workforce load for the next 7 days.
    """
    return ml_analytics_service.forecast_workforce(db)

@router.get("/bottlenecks")
def detect_bottlenecks(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Returns identified system bottlenecks grouped by department.
    """
    return ml_analytics_service.detect_bottlenecks(db)
