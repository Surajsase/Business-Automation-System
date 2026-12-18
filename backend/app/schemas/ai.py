from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime
from uuid import UUID

class AIExtractionBase(BaseModel):
    extracted_title: Optional[str] = None
    extracted_description: Optional[str] = None
    department: Optional[str] = None  # IT, HR, Finance, Operations, Customer Support, Marketing, Legal
    required_skills: Optional[List[str]] = None
    priority: Optional[str] = None  # LOW, MEDIUM, HIGH, CRITICAL
    estimated_effort: Optional[str] = None
    deadline: Optional[datetime] = None
    stakeholders: Optional[List[str]] = None
    confidence_score: Optional[float] = 0.0

class AIExtractionCreate(AIExtractionBase):
    task_id: UUID

class AIExtractionResponse(BaseModel):
    id: UUID
    task_id: UUID
    extracted_title: Optional[str] = None
    extracted_description: Optional[str] = None
    department: Optional[str] = None
    required_skills: Optional[List[str]] = None
    priority: Optional[str] = None
    estimated_effort: Optional[str] = None
    deadline: Optional[datetime] = None
    stakeholders: Optional[List[str]] = None
    confidence_score: Optional[float] = 0.0
    created_at: datetime

    class Config:
        from_attributes = True

    @classmethod
    def model_validate(cls, obj, **kwargs):
        # Handle conversion from comma-separated string in DB to list of strings in API
        if hasattr(obj, 'required_skills') and isinstance(obj.required_skills, str):
            skills = [s.strip() for s in obj.required_skills.split(',') if s.strip()] if obj.required_skills else []
        else:
            skills = getattr(obj, 'required_skills', None)

        if hasattr(obj, 'stakeholders') and isinstance(obj.stakeholders, str):
            stakeholders_list = [s.strip() for s in obj.stakeholders.split(',') if s.strip()] if obj.stakeholders else []
        else:
            stakeholders_list = getattr(obj, 'stakeholders', None)

        # Build a dict copy to override the list attributes
        data = {c.name: getattr(obj, c.name) for c in obj.__table__.columns}
        data['required_skills'] = skills
        data['stakeholders'] = stakeholders_list

        return cls(**data)
