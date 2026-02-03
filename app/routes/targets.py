import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app import crud, schemas
from app.database import get_db

router = APIRouter(prefix="/api/v1", tags=["targets"])
logger = logging.getLogger(__name__)


@router.post("/targets", response_model=schemas.TargetResponse, status_code=201)
async def create_target(
    target: schemas.TargetCreate,
    db: Session = Depends(get_db),
):
    """Create a new HTTP target"""
    try:
        # Check if target with same name exists
        existing = crud.get_target_by_name(db, target.name)
        if existing:
            raise HTTPException(status_code=409, detail="Target with this name already exists")
        
        db_target = crud.create_target(db, target)
        return schemas.TargetResponse.model_validate(db_target)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating target: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/targets", response_model=dict)
async def list_targets(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """List all HTTP targets"""
    try:
        targets = crud.list_targets(db, skip, limit)
        return {
            "items": [schemas.TargetResponse.model_validate(t) for t in targets],
            "total": len(targets),
        }
    except Exception as e:
        logger.error(f"Error listing targets: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/targets/{target_id}", response_model=schemas.TargetResponse)
async def get_target(
    target_id: str,
    db: Session = Depends(get_db),
):
    """Get a specific target"""
    try:
        target = crud.get_target(db, target_id)
        if not target:
            raise HTTPException(status_code=404, detail="Target not found")
        
        return schemas.TargetResponse.model_validate(target)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting target {target_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.put("/targets/{target_id}", response_model=schemas.TargetResponse)
async def update_target(
    target_id: str,
    target: schemas.TargetUpdate,
    db: Session = Depends(get_db),
):
    """Update a target"""
    try:
        db_target = crud.get_target(db, target_id)
        if not db_target:
            raise HTTPException(status_code=404, detail="Target not found")
        
        # Check if new name would conflict
        if target.name:
            existing = crud.get_target_by_name(db, target.name)
            if existing and existing.id != target_id:
                raise HTTPException(status_code=409, detail="Target with this name already exists")
        
        db_target = crud.update_target(db, target_id, target)
        return schemas.TargetResponse.model_validate(db_target)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating target {target_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.delete("/targets/{target_id}", status_code=204)
async def delete_target(
    target_id: str,
    db: Session = Depends(get_db),
):
    """Delete a target (and all associated schedules)"""
    try:
        success = crud.delete_target(db, target_id)
        if not success:
            raise HTTPException(status_code=404, detail="Target not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting target {target_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
