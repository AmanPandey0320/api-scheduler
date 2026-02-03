import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from app import crud, schemas
from app.database import get_db
from app.models import ScheduleStatus, RunStatus

router = APIRouter(prefix="/api/v1", tags=["runs"])
logger = logging.getLogger(__name__)


@router.get("/runs", response_model=dict)
async def list_runs(
    schedule_id: Optional[str] = Query(None),
    status: Optional[RunStatus] = Query(None),
    start_time: Optional[datetime] = Query(None),
    end_time: Optional[datetime] = Query(None),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """List runs with optional filtering"""
    try:
        filters = schemas.RunFilter(
            schedule_id=schedule_id,
            status=status,
            start_time=start_time,
            end_time=end_time,
            limit=limit,
            offset=offset,
        )
        runs, total = crud.list_runs(db, filters)
        
        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "items": [schemas.RunResponse.model_validate(run) for run in runs],
        }
    except Exception as e:
        logger.error(f"Error listing runs: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/runs/{run_id}", response_model=schemas.RunResponse)
async def get_run(run_id: str, db: Session = Depends(get_db)):
    """Get a specific run with attempt history"""
    try:
        run = crud.get_run(db, run_id)
        if not run:
            raise HTTPException(status_code=404, detail="Run not found")
        
        return schemas.RunResponse.model_validate(run)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting run {run_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
