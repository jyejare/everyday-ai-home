import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

load_dotenv()

from services import fetch_github_data, fetch_jira_data, fetch_google_data, fetch_slack_data
from services.ai_news import extract_ai_news, get_category_meta

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(levelname)s: %(message)s")
logger = logging.getLogger("daily-pulse")

app = FastAPI(title="Daily Pulse")

STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# In-memory cache
_cache: dict = {}

MUST_READ_KEYWORDS = [
    "enablement", "recording", "materials", "announcement", "important",
    "must read", "action required", "fyi", "deadline", "mandatory",
    "all-hands", "all hands", "weekly update", "roadmap",
]


def _extract_must_reads(data: dict) -> list[dict]:
    """Pull out emails/messages that look like must-read/watch items."""
    items = []
    emails = data.get("google", {}).get("email", {}).get("emails", [])
    for email in emails:
        text = f"{email.get('subject', '')} {email.get('snippet', '')}".lower()
        if any(kw in text for kw in MUST_READ_KEYWORDS):
            items.append({
                "source": "email",
                "title": email.get("subject", ""),
                "from": email.get("from", ""),
                "snippet": email.get("snippet", ""),
                "date": email.get("date", ""),
            })
    return items


def _fetch_all() -> dict:
    results = {}
    service_map = {
        "github": fetch_github_data,
        "jira": fetch_jira_data,
        "google": fetch_google_data,
        "slack": fetch_slack_data,
    }
    errors = {}

    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(fn): name for name, fn in service_map.items()}
        for future in as_completed(futures):
            name = futures[future]
            try:
                data = future.result()
                if "error" in data and len(data) <= 2:
                    errors[name] = data["error"]
                results[name] = data
            except Exception as exc:
                logger.exception("Service %s crashed", name)
                errors[name] = str(exc)
                results[name] = {"error": str(exc)}

    results["must_reads"] = _extract_must_reads(results)
    results["ai_news"] = extract_ai_news(results)
    results["ai_news_categories"] = get_category_meta()
    results["errors"] = errors
    results["fetched_at"] = datetime.now().isoformat()
    return results


@app.get("/")
async def index():
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.get("/api/refresh")
async def refresh():
    global _cache
    _cache = _fetch_all()
    return JSONResponse(_cache)


@app.get("/api/cached")
async def cached():
    if not _cache:
        return JSONResponse({"empty": True, "message": "No data yet. Hit /api/refresh first."})
    return JSONResponse(_cache)


@app.get("/api/github")
async def github_only():
    return JSONResponse(fetch_github_data())


@app.get("/api/jira")
async def jira_only():
    return JSONResponse(fetch_jira_data())


@app.get("/api/google")
async def google_only():
    return JSONResponse(fetch_google_data())


@app.get("/api/slack")
async def slack_only():
    return JSONResponse(fetch_slack_data())


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="127.0.0.1", port=8811, reload=True)
