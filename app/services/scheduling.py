"""APScheduler service for daily check-ins and medication reminders.

Manages recurring jobs backed by MongoDB for persistence across restarts.
"""

import structlog
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.jobstores.mongodb import MongoDBJobStore
from pymongo import MongoClient

from app.config import settings

logger = structlog.get_logger()

_scheduler: AsyncIOScheduler | None = None


def get_scheduler() -> AsyncIOScheduler:
    global _scheduler
    if _scheduler is None:
        raise RuntimeError("Scheduler not started. Call start_scheduler() first.")
    return _scheduler


async def start_scheduler() -> AsyncIOScheduler:
    """Initialize and start the APScheduler with MongoDB job store."""
    global _scheduler

    if _scheduler is not None and _scheduler.running:
        return _scheduler

    # APScheduler's MongoDBJobStore uses synchronous pymongo
    sync_client = MongoClient(settings.mongodb_url)

    jobstores = {
        "default": MongoDBJobStore(
            database=settings.mongodb_db_name,
            collection="apscheduler_jobs",
            client=sync_client,
        )
    }

    _scheduler = AsyncIOScheduler(
        jobstores=jobstores,
        job_defaults={
            "coalesce": True,       # Combine missed runs into one
            "max_instances": 1,     # Only one instance of each job at a time
            "misfire_grace_time": 3600,  # Allow up to 1 hour late
        },
    )
    _scheduler.start()
    logger.info("Scheduler started with MongoDB job store")
    return _scheduler


async def stop_scheduler() -> None:
    """Gracefully shut down the scheduler."""
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")
    _scheduler = None


async def schedule_daily_checkin(patient_id: str, phone: str, hour: int = 9, minute: int = 0) -> str:
    """Schedule a daily check-in for a patient.

    Args:
        patient_id: The patient's database ID.
        phone: Patient phone in E.164 format.
        hour: Hour of day to send check-in (24h format, default 9 AM).
        minute: Minute of hour (default 0).

    Returns:
        The job ID for the scheduled check-in.
    """
    scheduler = get_scheduler()
    job_id = f"checkin_{patient_id}"

    # Remove existing job if it exists
    existing = scheduler.get_job(job_id)
    if existing:
        scheduler.remove_job(job_id)

    scheduler.add_job(
        "app.services.checkin_runner:run_daily_checkin",
        trigger="cron",
        hour=hour,
        minute=minute,
        id=job_id,
        kwargs={"patient_id": patient_id, "phone": phone},
        replace_existing=True,
    )

    logger.info("Daily check-in scheduled", patient_id=patient_id, time=f"{hour:02d}:{minute:02d}")
    return job_id


async def schedule_medication_reminder(
    patient_id: str, phone: str, medication_name: str, hour: int, minute: int = 0
) -> str:
    """Schedule a medication reminder for a patient.

    Args:
        patient_id: The patient's database ID.
        phone: Patient phone in E.164 format.
        medication_name: Name of the medication.
        hour: Hour to send reminder (24h format).
        minute: Minute of hour (default 0).

    Returns:
        The job ID for the scheduled reminder.
    """
    scheduler = get_scheduler()
    job_id = f"medreminder_{patient_id}_{medication_name.replace(' ', '_')}"

    scheduler.add_job(
        "app.services.checkin_runner:run_medication_reminder",
        trigger="cron",
        hour=hour,
        minute=minute,
        id=job_id,
        kwargs={
            "patient_id": patient_id,
            "phone": phone,
            "medication_name": medication_name,
        },
        replace_existing=True,
    )

    logger.info(
        "Medication reminder scheduled",
        patient_id=patient_id,
        medication=medication_name,
        time=f"{hour:02d}:{minute:02d}",
    )
    return job_id


async def cancel_patient_jobs(patient_id: str) -> int:
    """Cancel all scheduled jobs for a patient.

    Args:
        patient_id: The patient's database ID.

    Returns:
        Number of jobs cancelled.
    """
    scheduler = get_scheduler()
    cancelled = 0

    for job in scheduler.get_jobs():
        if job.id.endswith(patient_id) or f"_{patient_id}_" in job.id:
            scheduler.remove_job(job.id)
            cancelled += 1

    logger.info("Patient jobs cancelled", patient_id=patient_id, count=cancelled)
    return cancelled


async def list_patient_jobs(patient_id: str) -> list[dict]:
    """List all scheduled jobs for a patient."""
    scheduler = get_scheduler()
    jobs = []

    for job in scheduler.get_jobs():
        if patient_id in job.id:
            jobs.append({
                "job_id": job.id,
                "next_run": str(job.next_run_time) if job.next_run_time else None,
                "trigger": str(job.trigger),
            })

    return jobs
