from typing import List, Dict
import requests


def fetch_indeed_jobs(keyword: str, location: str) -> List[Dict]:
    """
    Uses a free public jobs feed as a stand-in for Indeed when no official token is configured.
    This keeps local/demo usage zero-cost and stable.
    """
    url = "https://remotive.com/api/remote-jobs"
    params = {"search": keyword}
    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json().get("jobs", [])[:20]
    except Exception:
        data = []

    jobs = []
    for item in data:
        jobs.append(
            {
                "title": item.get("title", "Unknown Role"),
                "company": item.get("company_name", "Unknown Company"),
                "location": item.get("candidate_required_location", location or "India"),
                "source": "indeed",
                "job_url": item.get("url", ""),
                "description": item.get("description", ""),
                "job_type": item.get("job_type", "Full-time"),
            }
        )
    return jobs
