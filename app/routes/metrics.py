import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import schemas
from app.database import get_db
from app.metrics import MetricsCollector

router = APIRouter(prefix="/api/v1", tags=["metrics"])
logger = logging.getLogger(__name__)


@router.get("/metrics", response_model=schemas.MetricsResponse)
async def get_metrics(db: Session = Depends(get_db)):
    """Get system metrics and aggregated statistics"""
    try:
        collector = MetricsCollector(db)
        metrics = collector.collect_all()
        return schemas.MetricsResponse(**metrics)
    except Exception as e:
        logger.error(f"Error collecting metrics: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/health", status_code=200)
async def health_check(db: Session = Depends(get_db)):
    """Health check endpoint"""
    try:
        # Try a simple database query to verify connectivity
        from app import models
        db.query(models.Target).limit(1).first()
        return {"status": "healthy"}
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail="Service unhealthy")
