from pydantic import BaseModel, Field, HttpUrl
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


# ============== Enums ==============
class ScheduleType(str, Enum):
    INTERVAL = "interval"
    WINDOW = "window"
    CRON = "cron"


class ScheduleStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    STOPPED = "stopped"


class RunStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"


class AttemptStatus(str, Enum):
    PENDING = "pending"
    SENT = "sent"
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"
    DNS_ERROR = "dns_error"
    CONNECTION_ERROR = "connection_error"
    RETRYING = "retrying"


# ============== Target Schemas ==============
class TargetCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    url: str = Field(..., min_length=1, max_length=2048)
    method: str = Field(default="GET", max_length=10)
    headers: Optional[Dict[str, str]] = Field(default_factory=dict)
    body_template: Optional[str] = None
    description: Optional[str] = None


class TargetUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    url: Optional[str] = Field(None, min_length=1, max_length=2048)
    method: Optional[str] = Field(None, max_length=10)
    headers: Optional[Dict[str, str]] = None
    body_template: Optional[str] = None
    description: Optional[str] = None


class TargetResponse(BaseModel):
    id: str
    name: str
    url: str
    method: str
    headers: Dict[str, str]
    body_template: Optional[str]
    description: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ============== Schedule Schemas ==============
class ScheduleCreate(BaseModel):
    target_id: str
    name: str = Field(..., min_length=1, max_length=255)
    schedule_type: ScheduleType
    interval_seconds: Optional[int] = Field(None, gt=0)
    window_duration_seconds: Optional[int] = Field(None, gt=0)
    cron_expression: Optional[str] = None
    description: Optional[str] = None


class ScheduleUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    # Can update status through separate endpoints


class ScheduleResponse(BaseModel):
    id: str
    target_id: str
    name: str
    schedule_type: ScheduleType
    interval_seconds: Optional[int]
    window_duration_seconds: Optional[int]
    cron_expression: Optional[str]
    status: ScheduleStatus
    enabled: bool
    description: Optional[str]
    last_run_at: Optional[datetime]
    next_run_at: Optional[datetime]
    run_count: int
    failure_count: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ============== Run Schemas ==============
class AttemptResponse(BaseModel):
    id: str
    attempt_number: int
    status: AttemptStatus
    request_method: str
    request_url: str
    request_headers: Dict[str, Any]
    request_body: Optional[str]
    response_status_code: Optional[int]
    response_size_bytes: Optional[int]
    latency_ms: Optional[float]
    error_type: Optional[str]
    error_message: Optional[str]
    sent_at: Optional[datetime]
    received_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class RunResponse(BaseModel):
    id: str
    schedule_id: str
    status: RunStatus
    http_status_code: Optional[int]
    latency_ms: Optional[float]
    response_size_bytes: Optional[int]
    error_type: Optional[str]
    error_message: Optional[str]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime
    attempts: List[AttemptResponse] = []

    class Config:
        from_attributes = True


# ============== Query Schemas ==============
class RunFilter(BaseModel):
    schedule_id: Optional[str] = None
    status: Optional[RunStatus] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    limit: int = Field(default=100, ge=1, le=1000)
    offset: int = Field(default=0, ge=0)


# ============== Metrics Schemas ==============
class MetricsResponse(BaseModel):
    total_schedules: int
    active_schedules: int
    paused_schedules: int
    total_runs: int
    successful_runs: int
    failed_runs: int
    timeout_runs: int
    total_attempts: int
    successful_attempts: int
    failed_attempts: int
    average_latency_ms: Optional[float]
    p95_latency_ms: Optional[float]
    p99_latency_ms: Optional[float]
    total_4xx_responses: int
    total_5xx_responses: int
    uptime_since: datetime

    class Config:
        from_attributes = True
