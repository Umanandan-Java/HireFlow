import json
import tempfile
from pathlib import Path
from typing import List

import fitz
from docx import Document
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import Job, UserProfile
from ..services.gemini_service import parse_resume_profile
from ..services.matching_service import embed_text, score_job

router = APIRouter(prefix="/profile", tags=["Profile"])


class SkillsPayload(BaseModel):
    skills: List[str]


class ProfileUpdatePayload(BaseModel):
    name: str = ""
    email: str = ""
    phone: str = ""
    linkedin_url: str = ""
    github_url: str = ""


def _extract_text_from_file(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        with fitz.open(path) as doc:
            return "\n".join(page.get_text() for page in doc)
    if path.suffix.lower() == ".docx":
        doc = Document(str(path))
        return "\n".join(p.text for p in doc.paragraphs)
    raise ValueError("Unsupported file format. Use PDF or DOCX.")


@router.post("/upload")
async def upload_profile(file: UploadFile = File(...), _user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in {".pdf", ".docx"}:
        raise HTTPException(status_code=400, detail="Only PDF and DOCX are supported.")

    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        tmp.write(await file.read())
        temp_path = Path(tmp.name)
    try:
        resume_text = _extract_text_from_file(temp_path)
    finally:
        if temp_path.exists():
            temp_path.unlink()

    profile = db.query(UserProfile).first()
    if not profile:
        profile = UserProfile()
        db.add(profile)

    profile.resume_text = resume_text
    extracted_skills = []
    for token in ["python", "java", "react", "fastapi", "sql", "docker", "aws", "nlp"]:
        if token.lower() in resume_text.lower():
            extracted_skills.append(token)
    parsed_profile = parse_resume_profile(resume_text, sorted(set(extracted_skills)))
    profile.name = parsed_profile.get("name") or profile.name
    profile.email = parsed_profile.get("email") or profile.email
    profile.phone = parsed_profile.get("phone") or profile.phone
    profile.linkedin_url = parsed_profile.get("linkedin_url") or profile.linkedin_url
    profile.github_url = parsed_profile.get("github_url") or profile.github_url
    profile.skills_json = json.dumps(sorted(set(extracted_skills)))
    if parsed_profile.get("skills"):
        profile.skills_json = json.dumps(sorted(set(parsed_profile.get("skills", extracted_skills))))
    profile.experience_json = json.dumps(parsed_profile.get("experience", []))
    profile.education_json = json.dumps(parsed_profile.get("education", []))
    profile.profile_vector = json.dumps(embed_text(resume_text))
    db.commit()
    return {"message": "Profile uploaded and parsed", "skills": json.loads(profile.skills_json or "[]")}


@router.get("")
def get_profile(_user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(UserProfile).first()
    if not profile:
        return {"message": "No profile found"}
    return {
        "id": profile.id,
        "name": profile.name,
        "email": profile.email,
        "phone": profile.phone,
        "linkedin_url": profile.linkedin_url,
        "github_url": profile.github_url,
        "skills": json.loads(profile.skills_json or "[]"),
        "experience": json.loads(profile.experience_json or "[]"),
        "education": json.loads(profile.education_json or "[]"),
        "resume_text": profile.resume_text,
    }


@router.put("/skills")
def update_skills(payload: SkillsPayload, _user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(UserProfile).first()
    if not profile:
        profile = UserProfile()
        db.add(profile)
    profile.skills_json = json.dumps(payload.skills)
    db.commit()
    return {"message": "Skills updated", "skills": payload.skills}


@router.put("")
def update_profile(payload: ProfileUpdatePayload, _user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(UserProfile).first()
    if not profile:
        profile = UserProfile()
        db.add(profile)

    profile.name = payload.name.strip() or profile.name
    profile.email = payload.email.strip()
    profile.phone = payload.phone.strip()
    profile.linkedin_url = payload.linkedin_url.strip()
    profile.github_url = payload.github_url.strip()
    db.commit()

    return {
        "message": "Profile details updated",
        "profile": {
            "id": profile.id,
            "name": profile.name,
            "email": profile.email,
            "phone": profile.phone,
            "linkedin_url": profile.linkedin_url,
            "github_url": profile.github_url,
            "skills": json.loads(profile.skills_json or "[]"),
            "experience": json.loads(profile.experience_json or "[]"),
            "education": json.loads(profile.education_json or "[]"),
            "resume_text": profile.resume_text,
        },
    }


@router.post("/match-all")
def rematch_all_jobs(_user: str = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(UserProfile).first()
    if not profile or not profile.resume_text:
        raise HTTPException(status_code=400, detail="Upload profile first.")

    jobs = db.query(Job).all()
    updated = 0
    for job in jobs:
        score, matched, missing = score_job(profile.resume_text, profile.profile_vector, job.description)
        job.match_score = score
        job.matched_skills = json.dumps(matched)
        job.missing_skills = json.dumps(missing)
        updated += 1
    db.commit()
    return {"message": "Matching complete", "updated_jobs": updated}
