import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import Job, TailoredResume, UserProfile
from ..services.gemini_service import analyze_job_description, generate_cover_letter, keyword_density, tailor_resume
from ..services.pdf_service import generate_resume_pdf

router = APIRouter(prefix="/resume", tags=["Resume"])


class CoverLetterUpdatePayload(BaseModel):
    cover_letter: str


def _profile_payload(profile: UserProfile):
    return {
        "name": profile.name,
        "email": profile.email,
        "phone": profile.phone,
        "linkedin_url": profile.linkedin_url,
        "github_url": profile.github_url,
        "resume_text": profile.resume_text,
        "skills": json.loads(profile.skills_json or "[]"),
        "experience": json.loads(profile.experience_json or "[]"),
        "education": json.loads(profile.education_json or "[]"),
    }


@router.post("/tailor/{job_id}")
def tailor(job_id: int, _user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(UserProfile).first()
    job = db.query(Job).filter(Job.id == job_id).first()
    if not profile or not profile.resume_text:
        raise HTTPException(status_code=400, detail="Upload profile first")
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    tailored = tailor_resume(
        _profile_payload(profile),
        {"title": job.title, "company": job.company, "description": job.description},
    )
    combined_resume_text = " ".join(
        [tailored.get("summary", "")]
        + tailored.get("skills", [])
        + [b for exp in tailored.get("experience", []) for b in exp.get("bullets", [])]
    )
    kd = keyword_density(combined_resume_text, job.description)
    cover_letter = generate_cover_letter(_profile_payload(profile), {"title": job.title, "company": job.company, "description": job.description})

    entity = db.query(TailoredResume).filter(TailoredResume.job_id == job_id).first()
    if not entity:
        entity = TailoredResume(job_id=job_id)
        db.add(entity)
    entity.summary = tailored.get("summary", "")
    entity.skills_json = json.dumps(tailored.get("skills", []))
    entity.experience_json = json.dumps(tailored.get("experience", []))
    entity.projects_json = json.dumps(tailored.get("projects", []))
    entity.cover_letter = cover_letter
    entity.keyword_density = kd["density"]
    db.commit()

    return {"message": "Tailored resume generated", "keyword_density": kd}


@router.get("/download/{job_id}")
def download_resume(job_id: int, _user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(UserProfile).first()
    job = db.query(Job).filter(Job.id == job_id).first()
    tailored = db.query(TailoredResume).filter(TailoredResume.job_id == job_id).first()
    if not profile or not job or not tailored:
        raise HTTPException(status_code=404, detail="Tailored resume not found. Generate it first.")

    output_dir = Path("generated")
    output_dir.mkdir(exist_ok=True)
    output_file = output_dir / f"resume_job_{job_id}.pdf"
    template_path = Path(__file__).resolve().parents[1] / "templates" / "resume_template.html"
    context = {
        "name": profile.name or "Candidate",
        "email": profile.email,
        "phone": profile.phone,
        "linkedin_url": profile.linkedin_url,
        "github_url": profile.github_url,
        "summary": tailored.summary,
        "skills": json.loads(tailored.skills_json or "[]"),
        "experience": json.loads(tailored.experience_json or "[]"),
        "education": json.loads(profile.education_json or "[]"),
        "projects": json.loads(tailored.projects_json or "[]"),
    }
    generate_resume_pdf(str(template_path), context, str(output_file))
    return FileResponse(str(output_file), media_type="application/pdf", filename=output_file.name)


@router.get("/cover-letter/{job_id}")
def get_cover_letter(job_id: int, _user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.query(TailoredResume).filter(TailoredResume.job_id == job_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Generate tailored resume first.")
    return {"job_id": job_id, "cover_letter": item.cover_letter}


@router.put("/cover-letter/{job_id}")
def update_cover_letter(job_id: int, payload: CoverLetterUpdatePayload, _user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.query(TailoredResume).filter(TailoredResume.job_id == job_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Generate tailored resume first.")
    item.cover_letter = payload.cover_letter.strip()
    db.commit()
    return {"message": "Cover letter updated", "job_id": job_id, "cover_letter": item.cover_letter}


@router.get("/keywords/{job_id}")
def get_keyword_density(job_id: int, _user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.query(TailoredResume).filter(TailoredResume.job_id == job_id).first()
    job = db.query(Job).filter(Job.id == job_id).first()
    if not item or not job:
        raise HTTPException(status_code=404, detail="Generate tailored resume first.")
    resume_text = f"{item.summary} {' '.join(json.loads(item.skills_json or '[]'))}"
    return keyword_density(resume_text, job.description)


@router.get("/jd/{job_id}")
def get_jd_analysis(job_id: int, _user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return analyze_job_description(
        {
            "title": job.title,
            "company": job.company,
            "location": job.location,
            "job_type": job.job_type,
            "description": job.description,
        }
    )


@router.get("/{job_id}")
def get_tailored_resume(job_id: int, _user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.query(TailoredResume).filter(TailoredResume.job_id == job_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Generate tailored resume first.")
    return {
        "job_id": job_id,
        "summary": item.summary,
        "skills": json.loads(item.skills_json or "[]"),
        "experience": json.loads(item.experience_json or "[]"),
        "projects": json.loads(item.projects_json or "[]"),
        "cover_letter": item.cover_letter,
        "keyword_density": item.keyword_density,
    }
