from typing import Dict, List
import requests
from bs4 import BeautifulSoup


def fetch_naukri_jobs(keyword: str, location: str) -> List[Dict]:
    """
    Lightweight scraper-friendly fallback. Returns parsed card text when available;
    if blocked by bot protection it gracefully returns an empty list.
    """
    search_url = "https://www.naukri.com/{keyword}-jobs-in-{location}"
    url = search_url.format(
        keyword=keyword.replace(" ", "-").lower(),
        location=location.replace(" ", "-").lower(),
    )
    try:
        response = requests.get(
            url,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=15,
        )
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
    except Exception:
        return []

    jobs: List[Dict] = []
    cards = soup.select("article.jobTuple")[:20]
    for card in cards:
        title_tag = card.select_one("a.title")
        comp_tag = card.select_one("a.subTitle")
        loc_tag = card.select_one(".locWdth")
        url = title_tag.get("href", "").strip() if title_tag else ""

        jobs.append(
            {
                "title": title_tag.get_text(strip=True) if title_tag else "Unknown Role",
                "company": comp_tag.get_text(strip=True) if comp_tag else "Unknown Company",
                "location": loc_tag.get_text(strip=True) if loc_tag else location,
                "source": "naukri",
                "job_url": url,
                "description": card.get_text(" ", strip=True),
                "job_type": "Full-time",
            }
        )
    return jobs
