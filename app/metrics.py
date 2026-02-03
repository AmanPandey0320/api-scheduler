import logging
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
from typing import Optional
from app import crud, models

logger = logging.getLogger(__name__)


class MetricsCollector:
    """Collects and aggregates metrics from the database"""

    def __init__(self, db: Session):
        self.db = db
        self.startup_time = datetime.utcnow()

    def get_schedule_metrics(self) -> dict:
        """Get schedule-related metrics"""
        total_schedules = self.db.query(models.Schedule).count()
        active_schedules = self.db.query(models.Schedule).filter(
            models.Schedule.status == models.ScheduleStatus.ACTIVE
        ).count()
        paused_schedules = self.db.query(models.Schedule).filter(
            models.Schedule.status == models.ScheduleStatus.PAUSED
        ).count()

        return {
            "total_schedules": total_schedules,
            "active_schedules": active_schedules,
            "paused_schedules": paused_schedules,
        }

    def get_run_metrics(self) -> dict:
        """Get run-related metrics"""
        total_runs = self.db.query(models.Run).count()
        successful_runs = self.db.query(models.Run).filter(
            models.Run.status == models.RunStatus.SUCCESS
        ).count()
        failed_runs = self.db.query(models.Run).filter(
            models.Run.status == models.RunStatus.FAILED
        ).count()
        timeout_runs = self.db.query(models.Run).filter(
            models.Run.status == models.RunStatus.TIMEOUT
        ).count()

        return {
            "total_runs": total_runs,
            "successful_runs": successful_runs,
            "failed_runs": failed_runs,
            "timeout_runs": timeout_runs,
        }

    def get_attempt_metrics(self) -> dict:
        """Get attempt-related metrics"""
        total_attempts = self.db.query(models.Attempt).count()
        successful_attempts = self.db.query(models.Attempt).filter(
            models.Attempt.status == models.AttemptStatus.SUCCESS
        ).count()
        failed_attempts = self.db.query(models.Attempt).filter(
            models.Attempt.status.in_([
                models.AttemptStatus.FAILED,
                models.AttemptStatus.TIMEOUT,
                models.AttemptStatus.DNS_ERROR,
                models.AttemptStatus.CONNECTION_ERROR,
            ])
        ).count()

        return {
            "total_attempts": total_attempts,
            "successful_attempts": successful_attempts,
            "failed_attempts": failed_attempts,
        }

    def get_latency_metrics(self) -> dict:
        """Get latency percentiles"""
        latencies = self.db.query(models.Attempt.latency_ms).filter(
            models.Attempt.latency_ms.isnot(None)
        ).all()

        if not latencies:
            return {
                "average_latency_ms": None,
                "p95_latency_ms": None,
                "p99_latency_ms": None,
            }

        latencies = sorted([l[0] for l in latencies])
        count = len(latencies)

        average = sum(latencies) / count
        p95_index = int(count * 0.95)
        p99_index = int(count * 0.99)

        return {
            "average_latency_ms": average,
            "p95_latency_ms": latencies[p95_index] if p95_index < count else None,
            "p99_latency_ms": latencies[p99_index] if p99_index < count else None,
        }

    def get_response_status_metrics(self) -> dict:
        """Get HTTP response status code metrics"""
        total_4xx = self.db.query(models.Attempt).filter(
            models.Attempt.response_status_code >= 400,
            models.Attempt.response_status_code < 500,
        ).count()
        
        total_5xx = self.db.query(models.Attempt).filter(
            models.Attempt.response_status_code >= 500,
        ).count()

        return {
            "total_4xx_responses": total_4xx,
            "total_5xx_responses": total_5xx,
        }

    def collect_all(self) -> dict:
        """Collect all metrics"""
        metrics = {}
        metrics.update(self.get_schedule_metrics())
        metrics.update(self.get_run_metrics())
        metrics.update(self.get_attempt_metrics())
        metrics.update(self.get_latency_metrics())
        metrics.update(self.get_response_status_metrics())
        metrics["uptime_since"] = self.startup_time

        return metrics
