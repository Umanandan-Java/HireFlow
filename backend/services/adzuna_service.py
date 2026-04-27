import os
from typing import Dict, List

import requests


ADZUNA_APP_ID = os.getenv("ADZUNA_APP_ID", "")
ADZUNA_APP_KEY = os.getenv("ADZUNA_APP_KEY", "")
ADZUNA_COUNTRY = os.getenv("ADZUNA_COUNTRY", "in")


def fetch_adzuna_jobs(keyword: str, location: str) -> List[Dict]:
    if not ADZUNA_APP_ID or not ADZUNA_APP_KEY:
        return []

    url = f"https://api.adzuna.com/v1/api/jobs/{ADZUNA_COUNTRY}/search/1"
    params = {
        "app_id": ADZUNA_APP_ID,
        "app_key": ADZUNA_APP_KEY,
        "what": keyword,
        "where": location,
        "results_per_page": 25,
        "content-type": "application/json",
    }

    try:
        response = requests.get(url, params=params, timeout=20)
        response.raise_for_status()
        data = response.json().get("results", [])
    except Exception:
        return []

    jobs: List[Dict] = []
    for item in data:
        jobs.append(
            {
                "title": item.get("title", "Unknown Role"),
                "company": item.get("company", {}).get("display_name", "Unknown Company"),
                "location": item.get("location", {}).get("display_name", location or "India"),
                "source": "adzuna",
                "job_url": item.get("redirect_url", ""),
                "description": item.get("description", ""),
                "job_type": item.get("contract_time") or item.get("contract_type") or "Unknown",
            }
        )
    return jobs
