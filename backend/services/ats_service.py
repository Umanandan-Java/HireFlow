from typing import Dict, List

import requests


def _split_slugs(raw: str) -> List[str]:
    return [slug.strip() for slug in (raw or "").split(",") if slug.strip()]


def fetch_greenhouse_jobs(slugs: str) -> List[Dict]:
    jobs: List[Dict] = []
    for slug in _split_slugs(slugs):
        url = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs"
        try:
            response = requests.get(url, params={"content": "true"}, timeout=20)
            response.raise_for_status()
            items = response.json().get("jobs", [])
        except Exception:
            continue

        for item in items:
            location = item.get("location", {}).get("name", "Remote/Unspecified")
            jobs.append(
                {
                    "title": item.get("title", "Unknown Role"),
                    "company": slug,
                    "location": location,
                    "source": "greenhouse",
                    "job_url": item.get("absolute_url", ""),
                    "description": item.get("content", ""),
                    "job_type": "Unknown",
                }
            )
    return jobs


def fetch_lever_jobs(slugs: str) -> List[Dict]:
    jobs: List[Dict] = []
    for slug in _split_slugs(slugs):
        url = f"https://api.lever.co/v0/postings/{slug}"
        try:
            response = requests.get(url, params={"mode": "json"}, timeout=20)
            response.raise_for_status()
            items = response.json()
        except Exception:
            continue

        for item in items:
            categories = item.get("categories", {}) or {}
            jobs.append(
                {
                    "title": item.get("text", "Unknown Role"),
                    "company": slug,
                    "location": categories.get("location", "Remote/Unspecified"),
                    "source": "lever",
                    "job_url": item.get("hostedUrl", ""),
                    "description": item.get("descriptionPlain") or item.get("description", ""),
                    "job_type": categories.get("commitment", "Unknown"),
                }
            )
    return jobs


def fetch_ashby_jobs(slugs: str) -> List[Dict]:
    jobs: List[Dict] = []
    for slug in _split_slugs(slugs):
        url = f"https://api.ashbyhq.com/posting-api/job-board/{slug}"
        try:
            response = requests.get(url, timeout=20)
            response.raise_for_status()
            payload = response.json()
            items = payload.get("jobs") or payload.get("data", {}).get("jobs", [])
        except Exception:
            continue

        for item in items:
            location = item.get("locationName") or item.get("location", "Remote/Unspecified")
            job_url = item.get("jobUrl") or item.get("url") or f"https://jobs.ashbyhq.com/{slug}/{item.get('id', '')}"
            jobs.append(
                {
                    "title": item.get("title", "Unknown Role"),
                    "company": slug,
                    "location": location,
                    "source": "ashby",
                    "job_url": job_url,
                    "description": item.get("descriptionPlain") or item.get("descriptionHtml") or item.get("description", ""),
                    "job_type": item.get("employmentType", "Unknown"),
                }
            )
    return jobs
