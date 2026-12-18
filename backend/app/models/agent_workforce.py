import uuid
from sqlalchemy import Column, String, Text, Boolean, DateTime, ForeignKey, Integer
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base

class DigitalWorker(Base):
    __tablename__ = 'digital_workers'
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), unique=True, nullable=False)
    department = Column(String(100), nullable=False)
    role_description = Column(Text)
    system_prompt = Column(Text)
    allowed_tools = Column(Text) # JSON string array of tools
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class AgentExecutionRecord(Base):
    __tablename__ = 'agent_execution_records'
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    task_id = Column(String(36), ForeignKey('tasks.id', ondelete='CASCADE'), nullable=False)
    worker_id = Column(String(36), ForeignKey('digital_workers.id', ondelete='SET NULL'), nullable=True)
    status = Column(String(50), nullable=False, default='RUNNING') # RUNNING, PENDING_APPROVAL, APPROVED, REJECTED, FAILED
    work_log = Column(Text) # JSON string of steps, tools, thoughts
    proposed_output = Column(Text) # JSON string of proposed output structure
    human_feedback = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    task = relationship("Task")
    worker = relationship("DigitalWorker")
