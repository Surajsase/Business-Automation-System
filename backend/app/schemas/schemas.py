from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from uuid import UUID
from datetime import datetime

# Token Schemas
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    user_id: Optional[str] = None

# Role Schemas
class RoleBase(BaseModel):
    name: str = Field(..., max_length=50)
    description: Optional[str] = None

class RoleCreate(RoleBase):
    pass

class RoleResponse(RoleBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# User Schemas
class UserBase(BaseModel):
    email: EmailStr
    is_active: Optional[bool] = True

class UserCreate(UserBase):
    password: str = Field(..., min_length=6)
    role_id: UUID

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    password: Optional[str] = None
    is_active: Optional[bool] = None
    role_id: Optional[UUID] = None

class UserResponse(UserBase):
    id: UUID
    role_id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Department Schemas
class DepartmentBase(BaseModel):
    name: str = Field(..., max_length=100)
    manager_id: Optional[UUID] = None

class DepartmentCreate(DepartmentBase):
    pass

class DepartmentUpdate(BaseModel):
    name: Optional[str] = None
    manager_id: Optional[UUID] = None

class DepartmentResponse(DepartmentBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Employee Schemas
class EmployeeBase(BaseModel):
    first_name: str = Field(..., max_length=100)
    last_name: str = Field(..., max_length=100)
    job_title: Optional[str] = Field(None, max_length=100)
    department_id: Optional[UUID] = None
    department_name: Optional[str] = None
    skills: Optional[str] = None
    certifications: Optional[str] = None
    experience_years: Optional[int] = 0
    availability_status: Optional[str] = "AVAILABLE"


class EmployeeCreate(EmployeeBase):
    user_id: UUID

class EmployeeUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    job_title: Optional[str] = None
    department_id: Optional[UUID] = None

class EmployeeResponse(EmployeeBase):
    id: UUID
    user_id: UUID
    created_at: datetime
    updated_at: datetime
    
    # We add these optional fields to return user data
    email: Optional[str] = None
    is_active: Optional[bool] = None

    class Config:
        from_attributes = True

class TaskAIExtraction(BaseModel):
    department: Optional[str] = None
    confidence_score: Optional[float] = None
    extracted_title: Optional[str] = None
    extracted_description: Optional[str] = None
    required_skills: Optional[str] = None
    priority: Optional[str] = None
    estimated_effort: Optional[str] = None
    stakeholders: Optional[str] = None
    is_personal_or_spam: Optional[bool] = None

    class Config:
        from_attributes = True

class TaskAssignmentResponse(BaseModel):
    id: UUID
    task_id: UUID
    employee_id: UUID
    score: float
    breakdown: Optional[dict] = None
    created_at: datetime

    class Config:
        from_attributes = True

    @classmethod
    def model_validate(cls, obj, **kwargs):
        import json
        breakdown_dict = {}
        if hasattr(obj, 'breakdown_json') and obj.breakdown_json:
            try:
                breakdown_dict = json.loads(obj.breakdown_json)
            except Exception:
                pass
        
        # Build dict
        data = {
            "id": obj.id,
            "task_id": obj.task_id,
            "employee_id": obj.employee_id,
            "score": obj.score,
            "breakdown": breakdown_dict,
            "created_at": obj.created_at
        }
        return cls(**data)


class TaskAuditLogResponse(BaseModel):
    id: UUID
    task_id: UUID
    changed_by_id: Optional[UUID] = None
    old_status: Optional[str] = None
    new_status: str
    notes: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

# Task Schemas
class TaskBase(BaseModel):
    title: str = Field(..., max_length=255)
    description: Optional[str] = None
    status: Optional[str] = "OPEN"
    priority: Optional[str] = "MEDIUM"
    due_date: Optional[datetime] = None

class TaskCreate(TaskBase):
    created_by: Optional[UUID] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    due_date: Optional[datetime] = None
    created_by: Optional[UUID] = None

class TaskResponse(TaskBase):
    id: UUID
    created_by: Optional[UUID] = None
    assigned_to: Optional[UUID] = None
    assigned_employee: Optional[EmployeeResponse] = None
    ai_extraction: Optional[TaskAIExtraction] = None
    assignment_log: Optional[TaskAssignmentResponse] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    sla_deadline: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class EmployeeRegistrationRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)
    first_name: str = Field(..., max_length=100)
    last_name: str = Field(..., max_length=100)
    job_title: Optional[str] = None
    department_name: Optional[str] = None
    skills: Optional[str] = None
    certifications: Optional[str] = None
    experience_years: int = 0
