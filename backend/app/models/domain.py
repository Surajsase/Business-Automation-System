import uuid
from sqlalchemy import Column, String, Text, Boolean, DateTime, ForeignKey, Integer, Float, UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base

class Role(Base):
    __tablename__ = 'roles'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(50), unique=True, nullable=False)
    description = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    users = relationship("User", back_populates="role")

class User(Base):
    __tablename__ = 'users'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    role_id = Column(UUID(as_uuid=True), ForeignKey('roles.id', ondelete='RESTRICT'), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    role = relationship("Role", back_populates="users")
    employee_profile = relationship("Employee", back_populates="user", uselist=False)

class Department(Base):
    __tablename__ = 'departments'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), unique=True, nullable=False)
    manager_id = Column(UUID(as_uuid=True), ForeignKey('employees.id', ondelete='SET NULL'), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class Employee(Base):
    __tablename__ = 'employees'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='CASCADE'), unique=True, nullable=False)
    department_id = Column(UUID(as_uuid=True), ForeignKey('departments.id', ondelete='SET NULL'))
    manager_id = Column(UUID(as_uuid=True), ForeignKey('employees.id', ondelete='SET NULL'), nullable=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    job_title = Column(String(100))
    skills = Column(Text, nullable=True)
    certifications = Column(Text, nullable=True)
    experience_years = Column(Integer, nullable=False, default=0)
    availability_status = Column(String(50), nullable=False, default='AVAILABLE') # AVAILABLE, BUSY, ON_LEAVE
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    user = relationship("User", back_populates="employee_profile")
    department = relationship("Department", foreign_keys=[department_id])
    manager = relationship("Employee", remote_side=[id], foreign_keys=[manager_id], backref="direct_reports")
    assigned_tasks = relationship("Task", back_populates="assigned_employee")

class Task(Base):
    __tablename__ = 'tasks'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    status = Column(String(50), nullable=False, default='OPEN')
    priority = Column(String(50), nullable=False, default='MEDIUM')
    escalation_level = Column(Integer, nullable=False, default=0)
    due_date = Column(DateTime(timezone=True))
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    sla_deadline = Column(DateTime(timezone=True), nullable=True)
    created_by = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='SET NULL'))
    assigned_to = Column(UUID(as_uuid=True), ForeignKey('employees.id', ondelete='SET NULL'), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    intake_record = relationship("IntakeRecord", back_populates="task", uselist=False, cascade="all, delete-orphan")
    ai_extraction = relationship("AIExtraction", back_populates="task", uselist=False, cascade="all, delete-orphan")
    assigned_employee = relationship("Employee", back_populates="assigned_tasks")
    assignment_log = relationship("TaskAssignment", uselist=False, back_populates="task", cascade="all, delete-orphan")
    audit_logs = relationship("TaskAuditLog", back_populates="task", cascade="all, delete-orphan", order_by="TaskAuditLog.created_at.asc()")

class TaskAssignment(Base):
    __tablename__ = 'task_assignments'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey('tasks.id', ondelete='CASCADE'), unique=True, nullable=False)
    employee_id = Column(UUID(as_uuid=True), ForeignKey('employees.id', ondelete='CASCADE'), nullable=False)
    score = Column(Float, nullable=False)
    breakdown_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    task = relationship("Task", back_populates="assignment_log")
    employee = relationship("Employee")



class IntakeRecord(Base):
    __tablename__ = 'intake_records'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey('tasks.id', ondelete='CASCADE'), unique=True, nullable=False)
    source_channel = Column(String(50), nullable=False) # e.g. GMAIL, SLACK, OUTLOOK, TEAMS, FILE_UPLOAD
    source_id = Column(String(255), nullable=True) # Slack ts, email UID, etc.
    extracted_text = Column(Text, nullable=True)
    metadata_json = Column(Text, nullable=True) # Extra metadata as JSON string
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    task = relationship("Task", back_populates="intake_record")

class AIExtraction(Base):
    __tablename__ = 'ai_extractions'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey('tasks.id', ondelete='CASCADE'), unique=True, nullable=False)
    extracted_title = Column(String(255), nullable=True)
    extracted_description = Column(Text, nullable=True)
    department = Column(String(50), nullable=True) # IT, HR, Finance, Operations, Customer Support, Marketing, Legal
    required_skills = Column(Text, nullable=True) # Stored as comma-separated values
    priority = Column(String(50), nullable=True) # LOW, MEDIUM, HIGH, CRITICAL
    estimated_effort = Column(String(100), nullable=True)
    deadline = Column(DateTime(timezone=True), nullable=True)
    stakeholders = Column(Text, nullable=True) # Stored as comma-separated values
    confidence_score = Column(Float, nullable=True)
    raw_response = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    task = relationship("Task", back_populates="ai_extraction")

class TaskAuditLog(Base):
    __tablename__ = 'task_audit_logs'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey('tasks.id', ondelete='CASCADE'), nullable=False)
    changed_by_id = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    old_status = Column(String(50), nullable=True)
    new_status = Column(String(50), nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    task = relationship("Task", back_populates="audit_logs")
    changed_by = relationship("User")

class Notification(Base):
    __tablename__ = 'notifications'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    task_id = Column(UUID(as_uuid=True), ForeignKey('tasks.id', ondelete='CASCADE'), nullable=True)
    channel = Column(String(50), nullable=False) # EMAIL, SLACK, TEAMS, IN_APP
    type = Column(String(50), nullable=False) # REMINDER, ESCALATION
    message = Column(Text, nullable=False)
    status = Column(String(50), nullable=False, default='PENDING') # PENDING, SENT, FAILED, READ
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    sent_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User")
    task = relationship("Task")

class ExecutionPlan(Base):
    __tablename__ = 'execution_plans'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey('tasks.id', ondelete='CASCADE'), unique=True, nullable=False)
    objective = Column(Text, nullable=True)
    status = Column(String(50), default='PENDING') # PENDING, IN_PROGRESS, COMPLETED, FAILED
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    task = relationship("Task", backref="execution_plan")
    subtasks = relationship("ExecutionSubtask", back_populates="plan", cascade="all, delete-orphan", order_by="ExecutionSubtask.step_order.asc()")

class ExecutionSubtask(Base):
    __tablename__ = 'execution_subtasks'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plan_id = Column(UUID(as_uuid=True), ForeignKey('execution_plans.id', ondelete='CASCADE'), nullable=False)
    subtask_id = Column(String(100), nullable=False) # e.g., "subtask-1"
    step_order = Column(Integer, nullable=False, default=1)
    description = Column(Text, nullable=False)
    assigned_agent = Column(String(100), nullable=False)
    status = Column(String(50), default='PENDING') # PENDING, RUNNING, DONE, FAILED
    result = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    plan = relationship("ExecutionPlan", back_populates="subtasks")
