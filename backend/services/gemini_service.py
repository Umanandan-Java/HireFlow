import json
import os
import re
from typing import Dict, List

import requests
from dotenv import load_dotenv

from .matching_service import COMMON_SKILLS


load_dotenv()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")


def _call_gemini(prompt: str) -> str:
    if not GEMINI_API_KEY:
        return ""
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    )
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    try:
        res = requests.post(url, json=payload, timeout=40)
        res.raise_for_status()
        data = res.json()
        return (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", "")
        )
    except Exception:
        return ""


def _safe_json_loads(text: str) -> Dict:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?", "", text, flags=re.IGNORECASE).strip()
        text = re.sub(r"```$", "", text).strip()
    try:
        return json.loads(text)
    except Exception:
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except Exception:
                return {}
        return {}


def extract_resume_facts(resume_text: str) -> Dict:
    lines = [line.strip() for line in resume_text.splitlines() if line.strip()]
    email_match = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", resume_text)
    phone_match = re.search(r"(\+?\d[\d\s().-]{8,}\d)", resume_text)
    links = re.findall(r"https?://\S+|(?:github|linkedin)\.com/\S+", resume_text, flags=re.IGNORECASE)

    likely_name = ""
    for line in lines[:5]:
        if "@" not in line and not re.search(r"\d", line) and 2 <= len(line.split()) <= 4:
            likely_name = line
            break

    bullets = [line.lstrip("-•* ").strip() for line in lines if len(line) > 20]
    return {
        "name": likely_name,
        "email": email_match.group(0) if email_match else "",
        "phone": phone_match.group(0).strip() if phone_match else "",
        "links": links[:5],
        "evidence_lines": bullets[:80],
        "raw_text": resume_text[:12000],
    }


def analyze_job_description(job: Dict) -> Dict:
    prompt = f"""
Extract structured facts from this job description. Return strict JSON only.
Job:
{json.dumps(job, ensure_ascii=False)}

Schema:
{{
  "role_title": "...",
  "company": "...",
  "location": "...",
  "must_have_skills": ["..."],
  "nice_to_have_skills": ["..."],
  "responsibilities": ["..."],
  "keywords": ["..."],
  "seniority": "...",
  "job_type": "..."
}}
Rules:
1) Only extract what is present or clearly implied by the JD.
2) Do not invent salary, benefits, visa, remote status, or requirements.
"""
    raw = _call_gemini(prompt)
    parsed = _safe_json_loads(raw)
    if parsed:
        return parsed

    desc = job.get("description", "")
    lowered = desc.lower()
    must_have = [skill for skill in COMMON_SKILLS if skill in lowered]
    sentences = [s.strip() for s in re.split(r"[.\n]", desc) if len(s.strip()) > 20]
    keywords = sorted(set(must_have + [w.lower().strip(".,:;()[]{}") for w in desc.split() if len(w) > 5]))[:50]
    return {
        "role_title": job.get("title", ""),
        "company": job.get("company", ""),
        "location": job.get("location", ""),
        "must_have_skills": must_have,
        "nice_to_have_skills": [],
        "responsibilities": sentences[:8],
        "keywords": keywords,
        "seniority": "",
        "job_type": job.get("job_type", ""),
    }


def parse_resume_profile(resume_text: str, known_skills: List[str]) -> Dict:
    facts = extract_resume_facts(resume_text)
    prompt = f"""
Extract resume facts into structured sections. Return strict JSON only.
Resume facts:
{json.dumps(facts, ensure_ascii=False)}
Known skills:
{json.dumps(known_skills, ensure_ascii=False)}

Schema:
{{
  "name": "...",
  "email": "...",
  "phone": "...",
  "linkedin_url": "...",
  "github_url": "...",
  "skills": ["..."],
  "experience": [
    {{
      "role": "...",
      "company": "...",
      "duration": "...",
      "bullets": ["..."]
    }}
  ],
  "education": [
    {{
      "degree": "...",
      "institute": "...",
      "year": "..."
    }}
  ],
  "projects": [
    {{
      "name": "...",
      "bullets": ["..."]
    }}
  ]
}}
Rules:
1) Extract only facts present in the resume text.
2) Do not invent missing dates, employers, degrees, metrics, skills, or links.
3) Empty arrays are allowed when a section is not clear.
"""
    parsed = _safe_json_loads(_call_gemini(prompt))
    if parsed:
        return parsed

    links = facts.get("links", [])
    return {
        "name": facts.get("name", ""),
        "email": facts.get("email", ""),
        "phone": facts.get("phone", ""),
        "linkedin_url": next((l for l in links if "linkedin" in l.lower()), ""),
        "github_url": next((l for l in links if "github" in l.lower()), ""),
        "skills": known_skills,
        "experience": [],
        "education": [],
        "projects": [],
    }


def tailor_resume(profile: Dict, job: Dict) -> Dict:
    resume_facts = extract_resume_facts(profile.get("resume_text", ""))
    jd_facts = analyze_job_description(job)
    prompt = f"""
You are a fact-preserving resume tailoring assistant. Return strict JSON only.

Candidate source facts extracted from the uploaded resume:
{json.dumps(resume_facts, ensure_ascii=False)}

Known profile fields:
{json.dumps({k: v for k, v in profile.items() if k != "resume_text"}, ensure_ascii=False)}

Structured job description:
{json.dumps(jd_facts, ensure_ascii=False)}

Output schema:
{{
  "summary": "one paragraph",
  "skills": ["ordered", "by", "relevance"],
  "experience": [
    {{
      "role": "...",
      "company": "...",
      "duration": "...",
      "bullets": ["...", "...", "..."]
    }}
  ],
  "projects": [
    {{
      "name": "...",
      "bullets": ["..."]
    }}
  ]
}}
Rules:
1) Use ONLY candidate facts that appear in Candidate source facts or Known profile fields.
2) Do not invent employers, job titles, dates, degrees, certifications, metrics, tools, links, or projects.
3) If a JD keyword is not supported by candidate facts, do not claim experience with it.
4) You may reorder skills and rephrase existing bullets, but every bullet must be traceable to source facts.
5) Keep factual names, contact details, education, employers, and dates unchanged.
6) If experience/project facts are unavailable, return empty arrays for those sections.
"""
    raw = _call_gemini(prompt)
    parsed = _safe_json_loads(raw)
    if parsed:
        return sanitize_tailored_resume(parsed, profile, resume_facts)

    skills = profile.get("skills", [])
    return {
        "summary": factual_summary(profile, job),
        "skills": skills,
        "experience": profile.get("experience", []),
        "projects": [],
    }


def generate_cover_letter(profile: Dict, job: Dict) -> str:
    resume_facts = extract_resume_facts(profile.get("resume_text", ""))
    jd_facts = analyze_job_description(job)
    prompt = f"""
Write a concise 3-paragraph cover letter for this job using only facts from the candidate resume.
Candidate facts:
{json.dumps(resume_facts, ensure_ascii=False)}
Known profile fields:
{json.dumps({k: v for k, v in profile.items() if k != "resume_text"}, ensure_ascii=False)}
Structured job:
{json.dumps(jd_facts, ensure_ascii=False)}
Rules:
1) Do not invent achievements, years, employers, degrees, or tools.
2) If a requirement is not supported by the resume, do not claim it.
3) Keep it professional and specific.
"""
    result = _call_gemini(prompt)
    if result.strip():
        return result.strip()
    return (
        f"Dear Hiring Team,\n\nI am excited to apply for the {job.get('title', 'position')} role at "
        f"{job.get('company', 'your company')}. Based on my resume, I am interested in contributing to this role "
        "with the skills and project experience already reflected in my profile.\n\n"
        "I would welcome the chance to discuss how my documented experience maps to your requirements.\n\n"
        "Thank you for your time and consideration. I would welcome the opportunity to discuss how I can contribute."
    )


def factual_summary(profile: Dict, job: Dict) -> str:
    skills = profile.get("skills", [])
    skill_text = ", ".join(skills[:6])
    role = job.get("title", "this role")
    if skill_text:
        return f"Candidate applying for {role} with resume-documented skills in {skill_text}."
    return f"Candidate applying for {role} based on the uploaded resume."


def sanitize_tailored_resume(parsed: Dict, profile: Dict, resume_facts: Dict) -> Dict:
    raw_text = resume_facts.get("raw_text", "").lower()
    known_skills = [str(s) for s in profile.get("skills", [])]
    safe_skills = [s for s in parsed.get("skills", []) if str(s).lower() in raw_text or s in known_skills]

    def safe_item(item: Dict) -> Dict:
        return {
            "role": item.get("role", ""),
            "company": item.get("company", ""),
            "duration": item.get("duration", ""),
            "bullets": [b for b in item.get("bullets", []) if _has_resume_overlap(str(b), raw_text)][:5],
        }

    def safe_project(item: Dict) -> Dict:
        return {
            "name": item.get("name", ""),
            "bullets": [b for b in item.get("bullets", []) if _has_resume_overlap(str(b), raw_text)][:5],
        }

    return {
        "summary": factual_summary(profile, {}),
        "skills": safe_skills,
        "experience": [safe_item(exp) for exp in parsed.get("experience", []) if safe_item(exp)["bullets"]],
        "projects": [safe_project(proj) for proj in parsed.get("projects", []) if safe_project(proj)["bullets"]],
    }


def _has_resume_overlap(text: str, raw_resume_lower: str) -> bool:
    tokens = [t for t in re.findall(r"[a-zA-Z0-9+#.]+", text.lower()) if len(t) > 3]
    if not tokens:
        return False
    matches = sum(1 for token in tokens if token in raw_resume_lower)
    return matches >= max(2, min(4, len(tokens) // 3))


def keyword_density(resume_text: str, job_description: str) -> Dict:
    jd_tokens = [w.lower() for w in job_description.split() if len(w) > 3]
    important = sorted(set(jd_tokens))[:80]
    if not important:
        return {"density": 0.0, "matched_keywords": [], "missing_keywords": []}
    resume_lower = resume_text.lower()
    matched = [k for k in important if k in resume_lower]
    missing = [k for k in important if k not in resume_lower]
    density = round((len(matched) / len(important)) * 100, 2)
    return {"density": density, "matched_keywords": matched[:30], "missing_keywords": missing[:30]}
