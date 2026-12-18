from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID

from app.core.database import get_db
from app.api.deps import get_current_user
from app.schemas import SlackWebhookPayload, TeamsWebhookPayload, EmailWebhookPayload, TaskResponse, ManualIntakePayload
from app.services.intake_service import intake_service
from app.models import User

router = APIRouter()

@router.post("/manual", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def intake_manual(
    payload: ManualIntakePayload,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        db_task = intake_service.create_unified_task(
            db=db,
            title=payload.title,
            description=payload.description,
            source_channel="MANUAL",
            source_id="UI",
            extracted_text=payload.description,
            metadata_dict={"from": current_user.email},
            created_by=current_user.id
        )
        return db_task
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to process manual intake: {str(e)}"
        )

@router.post("/file", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def intake_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    # Force reload
    current_user: User = Depends(get_current_user)
):
    try:
        file_bytes = await file.read()
        db_task = intake_service.process_file_intake(
            db=db,
            file_name=file.filename,
            file_bytes=file_bytes,
            content_type=file.content_type,
            created_by=current_user.id
        )
        return db_task
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to process file ingestion: {str(e)}"
        )

@router.post("/webhook/slack", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def intake_slack_webhook(
    payload: SlackWebhookPayload,
    db: Session = Depends(get_db)
):
    try:
        event = payload.event
        text = event.get("text", "")
        user_id = event.get("user", "unknown_user")
        channel = event.get("channel", "slack_channel")
        ts = event.get("ts", "unknown_ts")

        title = f"Slack Message Ingestion: {text[:40]}..." if len(text) > 40 else f"Slack Intake: {text}"
        description = f"Incoming Slack message from user {user_id} in channel {channel}: {text}"

        db_task = intake_service.create_unified_task(
            db=db,
            title=title,
            description=description,
            source_channel="SLACK",
            source_id=ts,
            extracted_text=text,
            metadata_dict={
                "user_id": user_id,
                "channel": channel,
                "event_type": event.get("type", "message")
            }
        )
        return db_task
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to process Slack intake: {str(e)}"
        )

@router.post("/webhook/teams", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def intake_teams_webhook(
    payload: TeamsWebhookPayload,
    db: Session = Depends(get_db)
):
    try:
        text = payload.text
        title = f"MS Teams Intake: {text[:40]}..." if len(text) > 40 else f"MS Teams Intake: {text}"
        description = f"Incoming Teams message from {payload.from_user}: {text}"

        db_task = intake_service.create_unified_task(
            db=db,
            title=title,
            description=description,
            source_channel="TEAMS",
            source_id=payload.id,
            extracted_text=text,
            metadata_dict={
                "sender": payload.from_user,
                "channel_id": payload.channel_id,
                "timestamp": payload.timestamp
            }
        )
        return db_task
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to process Teams intake: {str(e)}"
        )

@router.post("/webhook/gmail", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def intake_gmail_webhook(
    payload: EmailWebhookPayload,
    db: Session = Depends(get_db)
):
    try:
        title = f"Email (Gmail): {payload.subject}"
        description = f"Email from {payload.from_email} to {payload.to_email}: {payload.subject}\n\n{payload.body[:200]}"
        
        db_task = intake_service.create_unified_task(
            db=db,
            title=title,
            description=description,
            source_channel="GMAIL",
            source_id=payload.message_id,
            extracted_text=payload.body,
            metadata_dict={
                "from": payload.from_email,
                "to": payload.to_email,
                "subject": payload.subject,
                "date": payload.date
            }
        )
        return db_task
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to process Gmail intake: {str(e)}"
        )

@router.post("/webhook/outlook", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def intake_outlook_webhook(
    payload: EmailWebhookPayload,
    db: Session = Depends(get_db)
):
    try:
        title = f"Email (Outlook): {payload.subject}"
        description = f"Email from {payload.from_email} to {payload.to_email}: {payload.subject}\n\n{payload.body[:200]}"
        
        db_task = intake_service.create_unified_task(
            db=db,
            title=title,
            description=description,
            source_channel="OUTLOOK",
            source_id=payload.message_id,
            extracted_text=payload.body,
            metadata_dict={
                "from": payload.from_email,
                "to": payload.to_email,
                "subject": payload.subject,
                "date": payload.date
            }
        )
        return db_task
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to process Outlook intake: {str(e)}"
        )

@router.post("/fetch-emails", response_model=List[TaskResponse])
def fetch_and_process_emails(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from app.services.email_reader_service import email_reader_service
    from app.models.domain import Role
    
    # Only allow Admin to trigger this
    if current_user.role.name != "Admin":
        raise HTTPException(status_code=403, detail="Not authorized to fetch emails")
        
    employee_emails = [
        "surajsase0@gmail.com",
        "surajsas432@gmail.com",
        "23060361263014@gcoekolhapur.ac.in"
    ]
        
    emails = email_reader_service.fetch_unread_emails(employee_emails=employee_emails)
    
    created_tasks = []
    for em in emails:
        title = f"Email: {em['subject']}"
        description = f"From: {em['sender']}\n\n{em['body']}"
        
        try:
            db_task = intake_service.create_unified_task(
                db=db,
                title=title,
                description=description,
                source_channel="EMAIL",
                source_id=em['id'],
                extracted_text=em['body'],
                metadata_dict={
                    "sender": em['sender'],
                    "subject": em['subject']
                },
                created_by=current_user.id
            )
            if db_task:
                created_tasks.append(db_task)
        except Exception as e:
            print(f"Failed to process email into task: {e}")
            
    return created_tasks
