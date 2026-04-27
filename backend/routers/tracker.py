from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import Application, Job

router = APIRouter(prefix="/tracker", tags=["Tracker"])

VALID_STATUSES = ["Applied", "Waiting", "Interview Scheduled", "Rejected", "Offer Received"]


class StatusPayload(BaseModel):
    status: str
    notes: Optional[str] = ""


@router.post("/apply/{job_id}")
def apply_to_job(job_id: int, _user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    app = db.query(Application).filter(Application.job_id == job_id).first()
    if not app:
        app = Application(
            job_id=job_id,
            applied_date=date.today(),
            status="Applied",
            follow_up_date=date.today() + timedelta(days=7),
            notes="",
        )
        db.add(app)
    else:
        app.status = "Applied"
    db.commit()
    return {"message": "Application logged", "job_id": job_id, "status": app.status}


@router.put("/status/{job_id}")
def update_status(job_id: int, payload: StatusPayload, _user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.status not in VALID_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status. Use one of: {VALID_STATUSES}")
    app = db.query(Application).filter(Application.job_id == job_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    app.status = payload.status
    app.notes = payload.notes or app.notes
    db.commit()
    return {"message": "Status updated", "job_id": job_id, "status": app.status}


@router.get("/applications")
def list_applications(_user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    apps = db.query(Application).all()
    output = []
    for app in apps:
        output.append(
            {
                "job_id": app.job_id,
                "title": app.job.title if app.job else "",
                "company": app.job.company if app.job else "",
                "source": app.job.source if app.job else "",
                "match_score": app.job.match_score if app.job else 0,
                "status": app.status,
                "applied_date": str(app.applied_date),
                "follow_up_date": str(app.follow_up_date),
                "notes": app.notes,
            }
        )
    return output


@router.get("/stats")
def weekly_stats(_user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    week_start = date.today() - timedelta(days=7)
    apps = db.query(Application).filter(Application.applied_date >= week_start).all()
    total = len(apps)
    interviews = len([a for a in apps if a.status == "Interview Scheduled"])
    offers = len([a for a in apps if a.status == "Offer Received"])
    rejected = len([a for a in apps if a.status == "Rejected"])
    response_rate = round(((interviews + offers) / total) * 100, 2) if total else 0.0

    by_source = {}
    match_scores = []
    for app in apps:
        source = app.job.source if app.job else "unknown"
        by_source[source] = by_source.get(source, 0) + 1
        if app.job and app.job.match_score is not None:
            match_scores.append(app.job.match_score)

    return {
        "last_7_days_total_applications": total,
        "interviews": interviews,
        "offers": offers,
        "rejected": rejected,
        "response_rate_percent": response_rate,
        "average_match_score": round(sum(match_scores) / len(match_scores), 2) if match_scores else 0.0,
        "applications_by_source": by_source,
    }


@router.get("/reminders")
def pending_followups(_user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    today = date.today()
    apps = (
        db.query(Application)
        .filter(Application.follow_up_date <= today)
        .filter(Application.status.in_(["Applied", "Waiting"]))
        .all()
    )
    output = []
    for app in apps:
        output.append(
            {
                "job_id": app.job_id,
                "title": app.job.title if app.job else "",
                "company": app.job.company if app.job else "",
                "follow_up_date": str(app.follow_up_date),
                "status": app.status,
            }
        )
    return output


@router.get("/rejection-analysis")
def rejection_analysis(_user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    rejected_apps = db.query(Application).filter(Application.status == "Rejected").all()
    by_role = {}
    by_source = {}
    for app in rejected_apps:
        role = (app.job.title if app.job else "Unknown").lower()
        source = app.job.source if app.job else "unknown"
        key = " ".join(role.split()[:2]) if role else "unknown"
        by_role[key] = by_role.get(key, 0) + 1
        by_source[source] = by_source.get(source, 0) + 1
    return {
        "total_rejections": len(rejected_apps),
        "by_role": by_role,
        "by_source": by_source,
    }
