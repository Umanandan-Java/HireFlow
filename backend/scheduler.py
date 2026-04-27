from apscheduler.schedulers.background import BackgroundScheduler
from datetime import date

from .database import SessionLocal
from .models import Application
from .services.collection_service import collect_jobs_from_enabled_sources


def _daily_collect():
    db = SessionLocal()
    try:
        collect_jobs_from_enabled_sources(db)
    finally:
        db.close()


def _mark_followup_due():
    db = SessionLocal()
    try:
        due_apps = (
            db.query(Application)
            .filter(Application.follow_up_date <= date.today())
            .filter(Application.status.in_(["Applied", "Waiting"]))
            .all()
        )
        for app in due_apps:
            if "[FOLLOWUP_DUE]" not in app.notes:
                app.notes = (app.notes + " [FOLLOWUP_DUE]").strip()
        db.commit()
    finally:
        db.close()


def create_scheduler():
    scheduler = BackgroundScheduler(timezone="Asia/Kolkata")
    scheduler.add_job(_daily_collect, "cron", hour=8, minute=0, id="morning_job_fetch", replace_existing=True)
    scheduler.add_job(_mark_followup_due, "cron", hour=9, minute=0, id="daily_followup_marker", replace_existing=True)
    return scheduler
