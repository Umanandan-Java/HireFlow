import json
from datetime import datetime
from typing import Dict, List

from sqlalchemy.orm import Session

from ..models import Job, SourceConfig, UserProfile
from .adzuna_service import fetch_adzuna_jobs
from .ats_service import fetch_ashby_jobs, fetch_greenhouse_jobs, fetch_lever_jobs
from .cutshort_service import fetch_cutshort_jobs
from .indeed_service import fetch_indeed_jobs
from .matching_service import score_job
from .naukri_scraper import fetch_naukri_jobs


DEFAULT_SOURCE_CONFIGS = [
    {"source_name": "adzuna", "enabled": 1, "keywords": "python developer", "location": "India"},
    {"source_name": "indeed", "enabled": 1, "keywords": "python developer", "location": "India"},
    {"source_name": "cutshort", "enabled": 1, "keywords": "python developer", "location": "India"},
    {"source_name": "greenhouse", "enabled": 1, "keywords": "stripe,airbnb,databricks", "location": ""},
    {"source_name": "lever", "enabled": 0, "keywords": "", "location": ""},
    {"source_name": "ashby", "enabled": 1, "keywords": "openai,notion", "location": ""},
    {"source_name": "naukri", "enabled": 0, "keywords": "python developer", "location": "India"},
]


def ensure_default_sources(db: Session) -> None:
    existing = {row.source_name for row in db.query(SourceConfig).all()}
    missing = [SourceConfig(**cfg) for cfg in DEFAULT_SOURCE_CONFIGS if cfg["source_name"] not in existing]
    if missing:
        db.add_all(missing)
        db.commit()


def upsert_jobs(db: Session, items: List[Dict]) -> int:
    profile = db.query(UserProfile).first()
    profile_text = profile.resume_text if profile else ""
    profile_vec = profile.profile_vector if profile else ""
    inserted = 0

    for item in items:
        job_url = item.get("job_url", "").strip()
        if not job_url:
            continue
        exists = db.query(Job).filter(Job.job_url == job_url).first()
        if exists:
            continue
        score, matched, missing = score_job(profile_text, profile_vec, item.get("description", ""))
        db.add(
            Job(
                title=item.get("title", "Unknown Role"),
                company=item.get("company", "Unknown Company"),
                location=item.get("location", "India"),
                source=item.get("source", "manual"),
                job_url=job_url,
                description=item.get("description", ""),
                job_type=item.get("job_type", "Full-time"),
                match_score=score,
                matched_skills=json.dumps(matched),
                missing_skills=json.dumps(missing),
                created_at=datetime.utcnow(),
            )
        )
        inserted += 1
    db.commit()
    return inserted


def collect_jobs_from_enabled_sources(db: Session) -> int:
    ensure_default_sources(db)
    configs = db.query(SourceConfig).filter(SourceConfig.enabled == 1).all()

    inserted = 0
    for cfg in configs:
        source_name = cfg.source_name.lower().strip()
        if source_name == "adzuna":
            inserted += upsert_jobs(db, fetch_adzuna_jobs(cfg.keywords, cfg.location))
        elif source_name == "indeed":
            inserted += upsert_jobs(db, fetch_indeed_jobs(cfg.keywords, cfg.location))
        elif source_name == "naukri":
            inserted += upsert_jobs(db, fetch_naukri_jobs(cfg.keywords, cfg.location))
        elif source_name == "cutshort":
            inserted += upsert_jobs(db, fetch_cutshort_jobs(cfg.keywords, cfg.location))
        elif source_name == "greenhouse":
            inserted += upsert_jobs(db, fetch_greenhouse_jobs(cfg.keywords))
        elif source_name == "lever":
            inserted += upsert_jobs(db, fetch_lever_jobs(cfg.keywords))
        elif source_name == "ashby":
            inserted += upsert_jobs(db, fetch_ashby_jobs(cfg.keywords))
    return inserted
