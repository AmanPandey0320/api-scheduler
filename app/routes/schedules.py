import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List

from app import crud, schemas
from app.database import get_db
from app.scheduler import get_scheduler, schedule_job

router = APIRouter(prefix="/api/v1", tags=["schedules"])
logger = logging.getLogger(__name__)


@router.post("/schedules", response_model=schemas.ScheduleResponse, status_code=201)
async def create_schedule(
    schedule: schemas.ScheduleCreate,
    db: Session = Depends(get_db),
):
    """Create a new schedule"""
    try:
        # Verify target exists
        target = crud.get_target(db, schedule.target_id)
        if not target:
            raise HTTPException(status_code=404, detail="Target not found")
        
        # Check if schedule name already exists
        existing = crud.get_schedule_by_name(db, schedule.name)
        if existing:
            raise HTTPException(status_code=409, detail="Schedule with this name already exists")
        
        # Validate schedule type specific fields
        if schedule.schedule_type == schemas.ScheduleType.INTERVAL:
            if not schedule.interval_seconds or schedule.interval_seconds <= 0:
                raise HTTPException(status_code=400, detail="interval_seconds is required and must be > 0")
        
        elif schedule.schedule_type == schemas.ScheduleType.WINDOW:
            if not schedule.window_duration_seconds or schedule.window_duration_seconds <= 0:
                raise HTTPException(status_code=400, detail="window_duration_seconds is required and must be > 0")
        
        elif schedule.schedule_type == schemas.ScheduleType.CRON:
            if not schedule.cron_expression:
                raise HTTPException(status_code=400, detail="cron_expression is required")
        
        db_schedule = crud.create_schedule(db, schedule)
        
        # Add to scheduler
        scheduler = get_scheduler()
        if scheduler.running:
            schedule_job(scheduler, db_schedule)
        
        return schemas.ScheduleResponse.model_validate(db_schedule)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating schedule: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/schedules", response_model=dict)
async def list_schedules(
    target_id: str = Query(None),
    status: str = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    """List schedules with optional filtering"""
    try:
        schedules = crud.list_schedules(db, skip, limit, target_id, status)
        return {
            "items": [schemas.ScheduleResponse.model_validate(s) for s in schedules],
            "total": len(schedules),
        }
    except Exception as e:
        logger.error(f"Error listing schedules: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/schedules/{schedule_id}", response_model=schemas.ScheduleResponse)
async def get_schedule(
    schedule_id: str,
    db: Session = Depends(get_db),
):
    """Get a specific schedule"""
    try:
        schedule = crud.get_schedule(db, schedule_id)
        if not schedule:
            raise HTTPException(status_code=404, detail="Schedule not found")
        
        return schemas.ScheduleResponse.model_validate(schedule)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting schedule {schedule_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.put("/schedules/{schedule_id}", response_model=schemas.ScheduleResponse)
async def update_schedule(
    schedule_id: str,
    schedule: schemas.ScheduleUpdate,
    db: Session = Depends(get_db),
):
    """Update a schedule"""
    try:
        db_schedule = crud.get_schedule(db, schedule_id)
        if not db_schedule:
            raise HTTPException(status_code=404, detail="Schedule not found")
        
        # Check if new name would conflict
        if schedule.name:
            existing = crud.get_schedule_by_name(db, schedule.name)
            if existing and existing.id != schedule_id:
                raise HTTPException(status_code=409, detail="Schedule with this name already exists")
        
        db_schedule = crud.update_schedule(db, schedule_id, schedule)
        return schemas.ScheduleResponse.model_validate(db_schedule)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating schedule {schedule_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/schedules/{schedule_id}/pause", response_model=schemas.ScheduleResponse)
async def pause_schedule(
    schedule_id: str,
    db: Session = Depends(get_db),
):
    """Pause a schedule"""
    try:
        schedule = crud.get_schedule(db, schedule_id)
        if not schedule:
            raise HTTPException(status_code=404, detail="Schedule not found")
        
        db_schedule = crud.pause_schedule(db, schedule_id)
        
        # Remove from scheduler
        scheduler = get_scheduler()
        if scheduler.running:
            job_id = f"schedule_{schedule_id}"
            job = scheduler.get_job(job_id)
            if job:
                scheduler.remove_job(job_id)
        
        return schemas.ScheduleResponse.model_validate(db_schedule)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error pausing schedule {schedule_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/schedules/{schedule_id}/resume", response_model=schemas.ScheduleResponse)
async def resume_schedule(
    schedule_id: str,
    db: Session = Depends(get_db),
):
    """Resume a paused schedule"""
    try:
        schedule = crud.get_schedule(db, schedule_id)
        if not schedule:
            raise HTTPException(status_code=404, detail="Schedule not found")
        
        db_schedule = crud.resume_schedule(db, schedule_id)
        
        # Add back to scheduler
        scheduler = get_scheduler()
        if scheduler.running:
            schedule_job(scheduler, db_schedule)
        
        return schemas.ScheduleResponse.model_validate(db_schedule)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error resuming schedule {schedule_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.delete("/schedules/{schedule_id}", status_code=204)
async def delete_schedule(
    schedule_id: str,
    db: Session = Depends(get_db),
):
    """Delete a schedule"""
    try:
        schedule = crud.get_schedule(db, schedule_id)
        if not schedule:
            raise HTTPException(status_code=404, detail="Schedule not found")
        
        success = crud.delete_schedule(db, schedule_id)
        
        # Remove from scheduler
        scheduler = get_scheduler()
        if scheduler.running:
            job_id = f"schedule_{schedule_id}"
            job = scheduler.get_job(job_id)
            if job:
                scheduler.remove_job(job_id)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting schedule {schedule_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
