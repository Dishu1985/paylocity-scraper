import asyncio
import aiohttp
import json
import re
from bs4 import BeautifulSoup

LISTING_URL = (
    "Enter the Paylocity job listings page here"
)

BASE = "https://recruiting.paylocity.com"

CONCURRENCY = 5
MAX_RETRIES = 3
BACKOFF_BASE = 1.5

# ---------- HELPERS ----------

def clean_html(text):
    return re.sub(r"\s+", " ", text).strip() if text else None

def extract_page_data(html):
    match = re.search(
        r"window\.pageData\s*=\s*({.*?});",
        html,
        re.S
    )
    if not match:
        raise RuntimeError("window.pageData not found")
    return json.loads(match.group(1))

# ---------- NETWORK ----------

async def fetch(session, url):
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            async with session.get(url, timeout=20) as r:
                r.raise_for_status()
                return await r.text()
        except Exception:
            if attempt == MAX_RETRIES:
                raise
            await asyncio.sleep(BACKOFF_BASE ** attempt)

# ---------- SCRAPERS ----------

async def get_jobs_from_landing(session):
    html = await fetch(session, LISTING_URL)
    page_data = extract_page_data(html)

    jobs = []
    for job in page_data.get("Jobs", []):
        job_id = job["JobId"]
        jobs.append({
            "jobId": job_id,
            "title": job.get("JobTitle"),
            "city": job.get("JobLocation", {}).get("City"),
            "state": job.get("JobLocation", {}).get("State"),
            "sourceUrl": f"{BASE}/Recruiting/Jobs/Details/{job_id}",
            "applyUrl": f"{BASE}/Recruiting/Jobs/Apply/{job_id}",
        })
    return jobs

async def enrich_job(session, job, sem):
    async with sem:
        html = await fetch(session, job["sourceUrl"])
        soup = BeautifulSoup(html, "html.parser")

        ld = soup.find("script", type="application/ld+json")
        if not ld:
            return job

        data = json.loads(ld.string)
        address = data.get("jobLocation", {}).get("address", {})

        job.update({
            "description": clean_html(data.get("description")),
            "city": address.get("addressLocality") or job["city"],
            "state": address.get("addressRegion") or job["state"],
        })

        return job

# ---------- MAIN ----------

async def run():
    async with aiohttp.ClientSession(
        headers={"User-Agent": "Mozilla/5.0"}
    ) as session:

        print(">>> Fetching landing page")
        jobs = await get_jobs_from_landing(session)
        print(f">>> Found {len(jobs)} jobs")

        sem = asyncio.Semaphore(CONCURRENCY)
        tasks = [enrich_job(session, job, sem) for job in jobs]
        results = await asyncio.gather(*tasks)

        with open("jobs.json", "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)

        print("✅ jobs.json written")

if __name__ == "__main__":
    asyncio.run(run())
