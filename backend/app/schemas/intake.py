from pydantic import BaseModel, Field, EmailStr
from typing import Optional, Dict, Any

class SlackWebhookPayload(BaseModel):
    token: Optional[str] = None
    team_id: Optional[str] = None
    api_app_id: Optional[str] = None
    event: Dict[str, Any] = Field(..., description="Slack event details containing user, text, channel, ts")
    type: str = "event_callback"
    event_id: Optional[str] = None

class TeamsWebhookPayload(BaseModel):
    id: str
    text: str = Field(..., description="The message body text")
    from_user: str = Field(..., alias="from")
    channel_id: Optional[str] = None
    timestamp: Optional[str] = None

    class Config:
        populate_by_name = True

class EmailWebhookPayload(BaseModel):
    message_id: str
    from_email: EmailStr
    to_email: EmailStr
    subject: str
    body: str
    date: Optional[str] = None

class ManualIntakePayload(BaseModel):
    title: str
    description: Optional[str] = None
