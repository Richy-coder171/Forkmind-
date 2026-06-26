from datetime import datetime
from uuid import uuid4

from sqlalchemy import Column, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


def uuid_str() -> str:
    return str(uuid4())


def utcnow() -> datetime:
    return datetime.utcnow()


class Project(Base):
    __tablename__ = "projects"

    id = Column(String, primary_key=True, default=uuid_str)
    name = Column(String(160), nullable=False, unique=True, index=True)
    dataset_name = Column(String(220), nullable=False, unique=True, index=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    memories = relationship("Memory", back_populates="project")
    conflicts = relationship("Conflict", back_populates="project")


class Memory(Base):
    __tablename__ = "memories"

    id = Column(String, primary_key=True, default=uuid_str)
    cognee_data_id = Column(String, nullable=True, index=True)
    dataset_name = Column(String(220), nullable=False, index=True)
    content = Column(Text, nullable=False)
    agent_name = Column(String(120), nullable=False)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False, index=True)
    session_id = Column(String(220), nullable=False, index=True)
    source = Column(Text, nullable=True)
    claim_subject = Column(String(220), nullable=True, index=True)
    claim_type = Column(String(80), nullable=True)
    claim_value = Column(String(220), nullable=True)
    status = Column(String(40), nullable=False, default="proposed", index=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    approved_at = Column(DateTime, nullable=True)
    superseded_memory_id = Column(String, ForeignKey("memories.id"), nullable=True)
    confidence = Column(Float, default=0.75, nullable=False)
    cognee_operation_status = Column(String(120), default="pending", nullable=False)
    permanence = Column(String(40), default="session", nullable=False)
    improve_result = Column(Text, nullable=True)
    forget_result = Column(Text, nullable=True)
    decision_reason = Column(Text, nullable=True)

    project = relationship("Project", back_populates="memories")
    superseded_memory = relationship("Memory", remote_side=[id])


class Conflict(Base):
    __tablename__ = "conflicts"

    id = Column(String, primary_key=True, default=uuid_str)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False, index=True)
    old_memory_id = Column(String, ForeignKey("memories.id"), nullable=False)
    new_memory_id = Column(String, ForeignKey("memories.id"), nullable=False)
    status = Column(String(60), nullable=False, default="open", index=True)
    conflict_type = Column(String(80), nullable=False)
    subject = Column(String(220), nullable=True, index=True)
    old_value = Column(String(220), nullable=True)
    new_value = Column(String(220), nullable=True)
    explanation = Column(Text, nullable=False)
    confidence = Column(Float, default=0.0, nullable=False)
    suggested_action = Column(String(80), nullable=True)
    decision_reason = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    resolved_at = Column(DateTime, nullable=True)

    project = relationship("Project", back_populates="conflicts")
    old_memory = relationship("Memory", foreign_keys=[old_memory_id])
    new_memory = relationship("Memory", foreign_keys=[new_memory_id])


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id = Column(String, primary_key=True, default=uuid_str)
    project_id = Column(String, ForeignKey("projects.id"), nullable=True, index=True)
    action = Column(String(120), nullable=False, index=True)
    entity_type = Column(String(80), nullable=False)
    entity_id = Column(String, nullable=True)
    summary = Column(Text, nullable=False)
    metadata_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

