import uuid
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import Optional, List
from app import models
from app.schemas import (
    TargetCreate, TargetUpdate, ScheduleCreate, ScheduleUpdate,
    RunFilter
)


# ============== Target Operations ==============
def create_target(db: Session, target: TargetCreate) -> models.Target:
    """Create a new target"""
    db_target = models.Target(
        id=str(uuid.uuid4()),
        name=target.name,
        url=target.url,
        method=target.method,
        headers=target.headers or {},
        body_template=target.body_template,
        description=target.description,
    )
    db.add(db_target)
    db.commit()
    db.refresh(db_target)
    return db_target


def get_target(db: Session, target_id: str) -> Optional[models.Target]:
    """Get target by ID"""
    return db.query(models.Target).filter(models.Target.id == target_id).first()


def get_target_by_name(db: Session, name: str) -> Optional[models.Target]:
    """Get target by name"""
    return db.query(models.Target).filter(models.Target.name == name).first()


def list_targets(db: Session, skip: int = 0, limit: int = 100) -> List[models.Target]:
    """List all targets"""
    return db.query(models.Target).offset(skip).limit(limit).all()


def update_target(db: Session, target_id: str, target: TargetUpdate) -> Optional[models.Target]:
    """Update a target"""
    db_target = get_target(db, target_id)
    if not db_target:
        return None
    
    update_data = target.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_target, key, value)
    
    db.commit()
    db.refresh(db_target)
    return db_target


def delete_target(db: Session, target_id: str) -> bool:
    """Delete a target"""
    db_target = get_target(db, target_id)
    if not db_target:
        return False
    
    db.delete(db_target)
    db.commit()
    return True


# ============== Schedule Operations ==============
def create_schedule(db: Session, schedule: ScheduleCreate) -> models.Schedule:
    """Create a new schedule"""
    db_schedule = models.Schedule(
        id=str(uuid.uuid4()),
        target_id=schedule.target_id,
        name=schedule.name,
        schedule_type=schedule.schedule_type,
        interval_seconds=schedule.interval_seconds,
        window_duration_seconds=schedule.window_duration_seconds,
        cron_expression=schedule.cron_expression,
        description=schedule.description,
        status=models.ScheduleStatus.ACTIVE,
    )
    db.add(db_schedule)
    db.commit()
    db.refresh(db_schedule)
    return db_schedule


def get_schedule(db: Session, schedule_id: str) -> Optional[models.Schedule]:
    """Get schedule by ID"""
    return db.query(models.Schedule).filter(models.Schedule.id == schedule_id).first()


def get_schedule_by_name(db: Session, name: str) -> Optional[models.Schedule]:
    """Get schedule by name"""
    return db.query(models.Schedule).filter(models.Schedule.name == name).first()


def list_schedules(
    db: Session, 
    skip: int = 0, 
    limit: int = 100,
    target_id: Optional[str] = None,
    status: Optional[models.ScheduleStatus] = None
) -> List[models.Schedule]:
    """List schedules with optional filtering"""
    query = db.query(models.Schedule)
    
    if target_id:
        query = query.filter(models.Schedule.target_id == target_id)
    if status:
        query = query.filter(models.Schedule.status == status)
    
    return query.offset(skip).limit(limit).all()


def update_schedule(db: Session, schedule_id: str, schedule: ScheduleUpdate) -> Optional[models.Schedule]:
    """Update a schedule"""
    db_schedule = get_schedule(db, schedule_id)
    if not db_schedule:
        return None
    
    update_data = schedule.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_schedule, key, value)
    
    db.commit()
    db.refresh(db_schedule)
    return db_schedule


def pause_schedule(db: Session, schedule_id: str) -> Optional[models.Schedule]:
    """Pause a schedule"""
    db_schedule = get_schedule(db, schedule_id)
    if not db_schedule:
        return None
    
    db_schedule.status = models.ScheduleStatus.PAUSED
    db_schedule.enabled = False
    db.commit()
    db.refresh(db_schedule)
    return db_schedule


def resume_schedule(db: Session, schedule_id: str) -> Optional[models.Schedule]:
    """Resume a paused schedule"""
    db_schedule = get_schedule(db, schedule_id)
    if not db_schedule:
        return None
    
    db_schedule.status = models.ScheduleStatus.ACTIVE
    db_schedule.enabled = True
    db.commit()
    db.refresh(db_schedule)
    return db_schedule


def delete_schedule(db: Session, schedule_id: str) -> bool:
    """Delete a schedule"""
    db_schedule = get_schedule(db, schedule_id)
    if not db_schedule:
        return False
    
    db.delete(db_schedule)
    db.commit()
    return True


def get_all_active_schedules(db: Session) -> List[models.Schedule]:
    """Get all active schedules for scheduling"""
    return db.query(models.Schedule).filter(
        models.Schedule.status == models.ScheduleStatus.ACTIVE,
        models.Schedule.enabled == True
    ).all()


def update_schedule_last_run(
    db: Session, 
    schedule_id: str, 
    next_run_at: Optional[datetime] = None
) -> Optional[models.Schedule]:
    """Update schedule's last run timestamp"""
    db_schedule = get_schedule(db, schedule_id)
    if not db_schedule:
        return None
    
    db_schedule.last_run_at = datetime.utcnow()
    if next_run_at:
        db_schedule.next_run_at = next_run_at
    db_schedule.run_count += 1
    
    db.commit()
    db.refresh(db_schedule)
    return db_schedule


# ============== Run Operations ==============
def create_run(db: Session, schedule_id: str) -> models.Run:
    """Create a new run"""
    db_run = models.Run(
        id=str(uuid.uuid4()),
        schedule_id=schedule_id,
        status=models.RunStatus.PENDING,
    )
    db.add(db_run)
    db.commit()
    db.refresh(db_run)
    return db_run


def get_run(db: Session, run_id: str) -> Optional[models.Run]:
    """Get run by ID"""
    return db.query(models.Run).filter(models.Run.id == run_id).first()


def list_runs(db: Session, filters: RunFilter) -> tuple[List[models.Run], int]:
    """List runs with filtering"""
    query = db.query(models.Run)
    
    if filters.schedule_id:
        query = query.filter(models.Run.schedule_id == filters.schedule_id)
    if filters.status:
        query = query.filter(models.Run.status == filters.status)
    if filters.start_time:
        query = query.filter(models.Run.created_at >= filters.start_time)
    if filters.end_time:
        query = query.filter(models.Run.created_at <= filters.end_time)
    
    total = query.count()
    runs = query.order_by(models.Run.created_at.desc()).offset(filters.offset).limit(filters.limit).all()
    
    return runs, total


def update_run_status(
    db: Session,
    run_id: str,
    status: models.RunStatus,
    http_status_code: Optional[int] = None,
    latency_ms: Optional[float] = None,
    response_size_bytes: Optional[int] = None,
    error_type: Optional[str] = None,
    error_message: Optional[str] = None,
) -> Optional[models.Run]:
    """Update run status and results"""
    db_run = get_run(db, run_id)
    if not db_run:
        return None
    
    db_run.status = status
    
    if status == models.RunStatus.IN_PROGRESS and not db_run.started_at:
        db_run.started_at = datetime.utcnow()
    
    if status in [models.RunStatus.SUCCESS, models.RunStatus.FAILED, models.RunStatus.TIMEOUT]:
        db_run.completed_at = datetime.utcnow()
    
    if http_status_code is not None:
        db_run.http_status_code = http_status_code
    if latency_ms is not None:
        db_run.latency_ms = latency_ms
    if response_size_bytes is not None:
        db_run.response_size_bytes = response_size_bytes
    if error_type is not None:
        db_run.error_type = error_type
    if error_message is not None:
        db_run.error_message = error_message
    
    # Update schedule's failure count
    if status == models.RunStatus.FAILED and db_run.schedule_id:
        db_schedule = get_schedule(db, db_run.schedule_id)
        if db_schedule:
            db_schedule.failure_count += 1
    
    db.commit()
    db.refresh(db_run)
    return db_run


# ============== Attempt Operations ==============
def create_attempt(
    db: Session,
    run_id: str,
    attempt_number: int,
    request_method: str,
    request_url: str,
    request_headers: dict,
    request_body: Optional[str] = None,
) -> models.Attempt:
    """Create a new attempt"""
    db_attempt = models.Attempt(
        id=str(uuid.uuid4()),
        run_id=run_id,
        attempt_number=attempt_number,
        status=models.AttemptStatus.PENDING,
        request_method=request_method,
        request_url=request_url,
        request_headers=request_headers,
        request_body=request_body,
    )
    db.add(db_attempt)
    db.commit()
    db.refresh(db_attempt)
    return db_attempt


def update_attempt(
    db: Session,
    attempt_id: str,
    status: models.AttemptStatus,
    response_status_code: Optional[int] = None,
    response_headers: Optional[dict] = None,
    response_body: Optional[str] = None,
    response_size_bytes: Optional[int] = None,
    latency_ms: Optional[float] = None,
    error_type: Optional[str] = None,
    error_message: Optional[str] = None,
    sent_at: Optional[datetime] = None,
    received_at: Optional[datetime] = None,
) -> Optional[models.Attempt]:
    """Update attempt status and response details"""
    db_attempt = db.query(models.Attempt).filter(models.Attempt.id == attempt_id).first()
    if not db_attempt:
        return None
    
    db_attempt.status = status
    
    if sent_at:
        db_attempt.sent_at = sent_at
    elif status == models.AttemptStatus.SENT and not db_attempt.sent_at:
        db_attempt.sent_at = datetime.utcnow()
    
    if received_at:
        db_attempt.received_at = received_at
    elif status in [models.AttemptStatus.SUCCESS, models.AttemptStatus.FAILED] and not db_attempt.received_at:
        db_attempt.received_at = datetime.utcnow()
    
    if latency_ms is not None:
        db_attempt.latency_ms = latency_ms
    
    if response_status_code is not None:
        db_attempt.response_status_code = response_status_code
    if response_headers is not None:
        db_attempt.response_headers = response_headers
    if response_body is not None:
        db_attempt.response_body = response_body
    if response_size_bytes is not None:
        db_attempt.response_size_bytes = response_size_bytes
    
    if error_type is not None:
        db_attempt.error_type = error_type
    if error_message is not None:
        db_attempt.error_message = error_message
    
    db.commit()
    db.refresh(db_attempt)
    return db_attempt


def get_run_attempts(db: Session, run_id: str) -> List[models.Attempt]:
    """Get all attempts for a run"""
    return db.query(models.Attempt).filter(models.Attempt.run_id == run_id).order_by(
        models.Attempt.attempt_number
    ).all()


def get_attempt(db: Session, attempt_id: str) -> Optional[models.Attempt]:
    """Get attempt by ID"""
    return db.query(models.Attempt).filter(models.Attempt.id == attempt_id).first()
