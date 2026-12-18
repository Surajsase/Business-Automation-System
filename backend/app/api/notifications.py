from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.domain import User, Notification
from pydantic import BaseModel, UUID4
from datetime import datetime
from typing import List, Optional

router = APIRouter()

class NotificationResponse(BaseModel):
    id: UUID4
    task_id: Optional[UUID4]
    channel: str
    type: str
    message: str
    status: str
    created_at: datetime
    sent_at: Optional[datetime]

    class Config:
        from_attributes = True

@router.get("/", response_model=List[NotificationResponse])
def get_user_notifications(
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all in-app notifications for the current user."""
    notifications = db.query(Notification).filter(
        Notification.user_id == current_user.id,
        Notification.channel == "IN_APP"
    ).order_by(Notification.created_at.desc()).offset(skip).limit(limit).all()
    
    return notifications

@router.post("/{notification_id}/read", response_model=NotificationResponse)
def mark_notification_read(
    notification_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mark a notification as read."""
    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == current_user.id
    ).first()

    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")

    notification.status = "READ"
    db.commit()
    db.refresh(notification)
    return notification
