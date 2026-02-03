from sqlalchemy import Column, String, Integer, Float, DateTime, Text, ForeignKey, Boolean, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.database import Base


class ScheduleType(str, enum.Enum):
    """Schedule type enumeration"""
    INTERVAL = "interval"
    WINDOW = "window"
    CRON = "cron"


class ScheduleStatus(str, enum.Enum):
    """Schedule status enumeration"""
    ACTIVE = "active"
    PAUSED = "paused"
    STOPPED = "stopped"


class RunStatus(str, enum.Enum):
    """Run status enumeration"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"


class AttemptStatus(str, enum.Enum):
    """Attempt status enumeration"""
    PENDING = "pending"
    SENT = "sent"
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"
    DNS_ERROR = "dns_error"
    CONNECTION_ERROR = "connection_error"
    RETRYING = "retrying"


class Target(Base):
    """HTTP Target definition"""
    __tablename__ = "targets"

    id = Column(String(36), primary_key=True)
    name = Column(String(255), nullable=False, unique=True)
    url = Column(String(2048), nullable=False)
    method = Column(String(10), default="GET")
    headers = Column(JSON, default={})
    body_template = Column(Text, nullable=True)
    description = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    schedules = relationship("Schedule", back_populates="target", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Target {self.name} ({self.method} {self.url})>"


class Schedule(Base):
    """Schedule definition"""
    __tablename__ = "schedules"

    id = Column(String(36), primary_key=True)
    target_id = Column(String(36), ForeignKey("targets.id"), nullable=False)
    name = Column(String(255), nullable=False, unique=True)
    
    # Scheduling details
    schedule_type = Column(String(50), nullable=False)  # INTERVAL, WINDOW, CRON
    interval_seconds = Column(Integer, nullable=True)  # For INTERVAL type
    window_duration_seconds = Column(Integer, nullable=True)  # For WINDOW type
    cron_expression = Column(String(255), nullable=True)  # For CRON type
    
    # Status
    status = Column(String(50), default=ScheduleStatus.ACTIVE.value)  # active, paused, stopped
    enabled = Column(Boolean, default=True)
    
    # Tracking
    last_run_at = Column(DateTime, nullable=True)
    next_run_at = Column(DateTime, nullable=True)
    run_count = Column(Integer, default=0)
    failure_count = Column(Integer, default=0)
    
    # Metadata
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    target = relationship("Target", back_populates="schedules")
    runs = relationship("Run", back_populates="schedule", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Schedule {self.name} ({self.schedule_type})>"


class Run(Base):
    """Individual scheduled run"""
    __tablename__ = "runs"

    id = Column(String(36), primary_key=True)
    schedule_id = Column(String(36), ForeignKey("schedules.id"), nullable=False)
    
    # Status tracking
    status = Column(String(50), default=RunStatus.PENDING.value)  # pending, in_progress, success, failed, timeout
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Results
    http_status_code = Column(Integer, nullable=True)
    latency_ms = Column(Float, nullable=True)
    response_size_bytes = Column(Integer, nullable=True)
    
    # Error tracking
    error_message = Column(Text, nullable=True)
    error_type = Column(String(50), nullable=True)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    schedule = relationship("Schedule", back_populates="runs")
    attempts = relationship("Attempt", back_populates="run", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Run {self.id} ({self.status})>"


class Attempt(Base):
    """Individual HTTP request attempt (may retry)"""
    __tablename__ = "attempts"

    id = Column(String(36), primary_key=True)
    run_id = Column(String(36), ForeignKey("runs.id"), nullable=False)
    
    # Attempt number
    attempt_number = Column(Integer, default=1)
    
    # Status
    status = Column(String(50), default=AttemptStatus.PENDING.value)  # pending, sent, success, failed, timeout, dns_error, connection_error, retrying
    
    # Request details
    request_method = Column(String(10))
    request_url = Column(String(2048))
    request_headers = Column(JSON, default={})
    request_body = Column(Text, nullable=True)
    
    # Response details
    response_status_code = Column(Integer, nullable=True)
    response_headers = Column(JSON, nullable=True)
    response_body = Column(Text, nullable=True)
    response_size_bytes = Column(Integer, nullable=True)
    
    # Timing
    sent_at = Column(DateTime, nullable=True)
    received_at = Column(DateTime, nullable=True)
    latency_ms = Column(Float, nullable=True)
    
    # Error tracking
    error_message = Column(Text, nullable=True)
    error_type = Column(String(50), nullable=True)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    run = relationship("Run", back_populates="attempts")

    def __repr__(self):
        return f"<Attempt {self.id} (#{self.attempt_number} {self.status})>"
