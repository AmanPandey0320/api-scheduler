import asyncio
import aiohttp
import logging
import time
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.orm import Session
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR

from app import crud, models
from app.config import settings
from app.database import SessionLocal

logger = logging.getLogger(__name__)

# Global scheduler instance
scheduler: Optional[AsyncIOScheduler] = None
active_runs: dict = {}  # Track currently executing runs


class ExecutionEngine:
    """Handles HTTP request execution with retry logic and error tracking"""

    def __init__(self, db: Session):
        self.db = db
        self.timeout = aiohttp.ClientTimeout(total=settings.REQUEST_TIMEOUT_SECONDS)

    async def execute_request(self, run_id: str, target: models.Target) -> models.Run:
        """Execute HTTP request for a run"""
        run = crud.get_run(self.db, run_id)
        if not run:
            raise ValueError(f"Run {run_id} not found")

        # Update run status
        crud.update_run_status(self.db, run_id, models.RunStatus.IN_PROGRESS)

        attempt_number = 1
        last_error = None

        while attempt_number <= settings.REQUEST_MAX_RETRIES:
            try:
                attempt = await self._execute_attempt(
                    run, target, attempt_number
                )

                # If successful, update run and return
                if attempt.status == models.AttemptStatus.SUCCESS:
                    crud.update_run_status(
                        self.db,
                        run_id,
                        models.RunStatus.SUCCESS,
                        http_status_code=attempt.response_status_code,
                        latency_ms=attempt.latency_ms,
                        response_size_bytes=attempt.response_size_bytes,
                    )
                    return crud.get_run(self.db, run_id)

                # If it's a retryable error, try again
                if attempt.status == models.AttemptStatus.RETRYING:
                    attempt_number += 1
                    await asyncio.sleep(2 ** (attempt_number - 2))  # Exponential backoff
                    continue

                # For non-retryable errors
                last_error = attempt

                break

            except Exception as e:
                logger.exception(f"Unexpected error during attempt {attempt_number}")
                last_error = str(e)
                attempt_number += 1

        # All retries exhausted
        if last_error:
            crud.update_run_status(
                self.db,
                run_id,
                models.RunStatus.FAILED,
                error_type="REQUEST_FAILED",
                error_message=str(last_error),
            )
        else:
            crud.update_run_status(
                self.db, run_id, models.RunStatus.FAILED
            )

        return crud.get_run(self.db, run_id)

    async def _execute_attempt(
        self, run: models.Run, target: models.Target, attempt_number: int
    ) -> models.Attempt:
        """Execute a single HTTP attempt"""

        # Create attempt record
        attempt = crud.create_attempt(
            self.db,
            run.id,
            attempt_number,
            target.method,
            target.url,
            target.headers or {},
            target.body_template,
        )

        sent_at = datetime.utcnow()

        try:
            async with aiohttp.ClientSession(timeout=self.timeout) as session:
                # Prepare request
                headers = target.headers or {}
                body = target.body_template

                # Send request
                try:
                    start_time = time.time()
                    async with session.request(
                        target.method,
                        target.url,
                        headers=headers,
                        data=body,
                    ) as response:
                        latency_ms = (time.time() - start_time) * 1000
                        received_at = datetime.utcnow()

                        response_body = await response.text()
                        response_size = len(response_body.encode())

                        # Determine attempt status based on HTTP status
                        if 200 <= response.status < 300:
                            status = models.AttemptStatus.SUCCESS
                        elif 400 <= response.status < 500:
                            status = models.AttemptStatus.FAILED
                        elif response.status >= 500:
                            status = models.AttemptStatus.RETRYING
                        else:
                            status = models.AttemptStatus.FAILED

                        # Update attempt with response
                        crud.update_attempt(
                            self.db,
                            attempt.id,
                            status,
                            response_status_code=response.status,
                            response_headers=dict(response.headers),
                            response_body=response_body[:1000],  # Store first 1KB
                            response_size_bytes=response_size,
                            latency_ms=latency_ms,
                            sent_at=sent_at,
                            received_at=received_at,
                        )

                        return crud.get_attempt(self.db, attempt.id)

                except asyncio.TimeoutError:
                    received_at = datetime.utcnow()
                    latency_ms = (time.time() - start_time) * 1000

                    crud.update_attempt(
                        self.db,
                        attempt.id,
                        models.AttemptStatus.TIMEOUT,
                        error_type="TIMEOUT",
                        error_message=f"Request timeout after {settings.REQUEST_TIMEOUT_SECONDS}s",
                        latency_ms=latency_ms,
                        sent_at=sent_at,
                        received_at=received_at,
                    )
                    return crud.get_attempt(self.db, attempt.id)

        except aiohttp.ClientConnectorError as e:
            crud.update_attempt(
                self.db,
                attempt.id,
                models.AttemptStatus.CONNECTION_ERROR,
                error_type="CONNECTION_ERROR",
                error_message=str(e),
                sent_at=sent_at,
            )
            return crud.get_attempt(self.db, attempt.id)

        except aiohttp.ClientError as e:
            crud.update_attempt(
                self.db,
                attempt.id,
                models.AttemptStatus.FAILED,
                error_type="CLIENT_ERROR",
                error_message=str(e),
                sent_at=sent_at,
            )
            return crud.get_attempt(self.db, attempt.id)

    async def get_attempt_record(self, attempt_id: str) -> Optional[models.Attempt]:
        """Get attempt by ID"""
        return crud.get_attempt(self.db, attempt_id)


async def execute_schedule(schedule_id: str):
    """Async job to execute a schedule"""
    if schedule_id in active_runs:
        logger.warning(f"Schedule {schedule_id} is already executing, skipping")
        return

    active_runs[schedule_id] = True

    db = SessionLocal()
    try:
        schedule = crud.get_schedule(db, schedule_id)
        if not schedule or not schedule.enabled:
            return

        target = schedule.target
        if not target:
            logger.error(f"Target not found for schedule {schedule_id}")
            return

        # Create run record
        run = crud.create_run(db, schedule_id)

        # Execute request
        engine = ExecutionEngine(db)
        await engine.execute_request(run.id, target)

        logger.info(f"Schedule {schedule_id} executed as run {run.id}")

    except Exception as e:
        logger.exception(f"Error executing schedule {schedule_id}: {e}")

    finally:
        db.close()
        active_runs.pop(schedule_id, None)


def schedule_job(scheduler: AsyncIOScheduler, schedule: models.Schedule):
    """Add a schedule to the scheduler"""
    job_id = f"schedule_{schedule.id}"

    # Check if job already exists
    if scheduler.get_job(job_id):
        scheduler.remove_job(job_id)

    if schedule.schedule_type == models.ScheduleType.INTERVAL:
        trigger = IntervalTrigger(seconds=schedule.interval_seconds)
    elif schedule.schedule_type == models.ScheduleType.CRON:
        trigger = CronTrigger.from_crontab(schedule.cron_expression)
    elif schedule.schedule_type == models.ScheduleType.WINDOW:
        # For window type, schedule for immediate execution
        trigger = IntervalTrigger(seconds=1)
    else:
        logger.error(f"Unknown schedule type: {schedule.schedule_type}")
        return

    scheduler.add_job(
        execute_schedule,
        trigger=trigger,
        args=[schedule.id],
        id=job_id,
        replace_existing=True,
        misfire_grace_time=10,
    )

    logger.info(f"Scheduled job {job_id} with trigger {schedule.schedule_type}")


def initialize_scheduler(app_scheduler: AsyncIOScheduler):
    """Initialize scheduler with all active schedules from database"""
    db = SessionLocal()
    try:
        active_schedules = crud.get_all_active_schedules(db)

        for schedule in active_schedules:
            schedule_job(app_scheduler, schedule)

        logger.info(f"Initialized scheduler with {len(active_schedules)} active schedules")

    except Exception as e:
        logger.exception(f"Error initializing scheduler: {e}")

    finally:
        db.close()


def get_scheduler() -> AsyncIOScheduler:
    """Get or create the global scheduler"""
    global scheduler

    if scheduler is None:
        scheduler = AsyncIOScheduler(timezone=settings.APSCHEDULER_TIMEZONE)

    return scheduler
