from typing import List, Dict
import requests


def fetch_cutshort_jobs(keyword: str, location: str) -> List[Dict]:
    """
    Public feed fallback for startup-style jobs. Replace with official Cutshort API
    tokenized endpoint when available.
    """
    url = "https://arbeitnow.com/api/job-board-api"
    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        data = response.json().get("data", [])[:30]
    except Exception:
        data = []

    jobs: List[Dict] = []
    keyword_lower = keyword.lower()
    for item in data:
        title = item.get("title", "")
        desc = item.get("description", "")
        if keyword_lower not in f"{title} {desc}".lower():
            continue
        jobs.append(
            {
                "title": title or "Unknown Role",
                "company": item.get("company_name", "Unknown Company"),
                "location": location,
                "source": "cutshort",
                "job_url": item.get("url", ""),
                "description": desc,
                "job_type": "Full-time",
            }
        )
        if len(jobs) >= 20:
            break
    return jobs
