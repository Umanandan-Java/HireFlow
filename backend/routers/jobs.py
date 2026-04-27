import ipaddress
import os
import socket
from typing import Optional
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, HttpUrl
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import Job, SourceConfig
from ..services.collection_service import collect_jobs_from_enabled_sources, ensure_default_sources, upsert_jobs

router = APIRouter(prefix="/jobs", tags=["Jobs"])

INGEST_API_KEY = os.getenv("INGEST_API_KEY", "")


class ParseUrlPayload(BaseModel):
    url: HttpUrl


class IngestJobPayload(BaseModel):
    title: str
    company: str = "Unknown Company"
    location: str = "India"
    source: str = "whatsapp"
    job_url: str
    description: str
    job_type: str = "Unknown"


class SourceConfigPayload(BaseModel):
    enabled: int = 1
    keywords: str
    location: str


def _ensure_safe_url(url: str):
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise HTTPException(status_code=400, detail="Only HTTP/HTTPS URLs are allowed.")

    host = parsed.hostname or ""
    if host.lower() in {"localhost", "127.0.0.1", "::1"}:
        raise HTTPException(status_code=400, detail="Local addresses are not allowed.")

    try:
        infos = socket.getaddrinfo(host, None)
        for info in infos:
            try:
                ip = ipaddress.ip_address(info[4][0])
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=f"Unrecognized IP address resolved for host: {host}") from exc
            if (
                ip.is_private
                or ip.is_loopback
                or ip.is_link_local
                or ip.is_multicast
                or ip.is_reserved
            ):
                raise HTTPException(status_code=400, detail="Private/internal hosts are not allowed.")
    except socket.gaierror as exc:
        raise HTTPException(status_code=400, detail=f"Unable to resolve hostname: {host}") from exc


@router.get("")
def get_jobs(
    min_score: float = Query(default=0, ge=0, le=100),
    source: Optional[str] = None,
    location: Optional[str] = None,
    job_type: Optional[str] = None,
    _user: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Job).filter(Job.match_score >= min_score)
    if source:
        query = query.filter(Job.source == source)
    if location:
        query = query.filter(Job.location.ilike(f"%{location}%"))
    if job_type:
        query = query.filter(Job.job_type.ilike(f"%{job_type}%"))
    jobs = query.order_by(Job.match_score.desc(), Job.created_at.desc()).all()
    return jobs


@router.post("/fetch")
def fetch_jobs(_user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    inserted = collect_jobs_from_enabled_sources(db)
    return {"message": "Job fetch completed", "inserted": inserted}


@router.post("/parse-url")
def parse_job_url(payload: ParseUrlPayload, _user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        _ensure_safe_url(str(payload.url))
        response = requests.get(str(payload.url), timeout=20, headers={"User-Agent": "Mozilla/5.0"})
        response.raise_for_status()
    except Exception as exc:
        if isinstance(exc, HTTPException):
            raise exc
        raise HTTPException(status_code=400, detail=f"Unable to fetch URL: {exc}") from exc

    try:
        soup = BeautifulSoup(response.text, "html.parser")
        title = (soup.title.string or "Manual Job") if soup.title else "Manual Job"
        text = soup.get_text(" ", strip=True)[:8000]
        inserted = upsert_jobs(
            db,
            [
                {
                    "title": title[:200],
                    "company": "Unknown Company",
                    "location": "India",
                    "source": "manual_url",
                    "job_url": str(payload.url),
                    "description": text,
                    "job_type": "Unknown",
                }
            ],
        )
        return {"message": "Job parsed and stored", "inserted": inserted}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to parse and store job URL: {exc}") from exc


@router.post("/ingest")
def ingest_job(payload: IngestJobPayload, x_api_key: Optional[str] = Header(default=None), db: Session = Depends(get_db)):
    if INGEST_API_KEY and x_api_key != INGEST_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid ingest API key")
    inserted = upsert_jobs(db, [payload.model_dump()])
    return {"message": "Job ingested", "inserted": inserted}


@router.get("/search")
def search_jobs(q: str, _user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    jobs = (
        db.query(Job)
        .filter((Job.title.ilike(f"%{q}%")) | (Job.company.ilike(f"%{q}%")) | (Job.description.ilike(f"%{q}%")))
        .order_by(Job.match_score.desc(), Job.created_at.desc())
        .all()
    )
    return jobs


@router.get("/sources")
def get_sources_config(_user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    ensure_default_sources(db)
    sources = db.query(SourceConfig).order_by(SourceConfig.source_name.asc()).all()
    return sources


@router.put("/sources/{source_name}")
def update_source_config(source_name: str, payload: SourceConfigPayload, _user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    source = db.query(SourceConfig).filter(SourceConfig.source_name == source_name).first()
    if not source:
        source = SourceConfig(source_name=source_name)
        db.add(source)
    source.enabled = payload.enabled
    source.keywords = payload.keywords
    source.location = payload.location
    db.commit()
    return {"message": "Source config updated", "source_name": source_name}


@router.get("/{job_id}/jd")
def get_job_description(job_id: int, _user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "job_id": job.id,
        "title": job.title,
        "company": job.company,
        "location": job.location,
        "job_type": job.job_type,
        "source": job.source,
        "job_url": job.job_url,
        "description": job.description,
    }


@router.get("/{job_id}")
def get_job(job_id: int, _user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job
