import json
import os
import subprocess
import logging
from datetime import datetime

import requests as req

logger = logging.getLogger(__name__)

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
API_BASE = "https://api.github.com"


def _api_get(path: str, params: dict | None = None) -> dict | list | None:
    """Try GitHub REST API with token first, fall back to gh CLI."""
    if GITHUB_TOKEN:
        try:
            resp = req.get(
                f"{API_BASE}{path}",
                headers={"Authorization": f"Bearer {GITHUB_TOKEN}", "Accept": "application/vnd.github+json"},
                params=params or {},
                timeout=15,
            )
            resp.raise_for_status()
            return resp.json()
        except req.RequestException as exc:
            logger.warning("GitHub API error: %s", exc)
            return None

    # Fallback: gh CLI
    try:
        args = ["gh", "api", path.lstrip("/")]
        if params:
            for k, v in params.items():
                args.extend(["-f", f"{k}={v}"])
        result = subprocess.run(args, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            logger.warning("gh CLI failed: %s", result.stderr.strip())
            return None
        return json.loads(result.stdout) if result.stdout.strip() else None
    except (subprocess.TimeoutExpired, FileNotFoundError, json.JSONDecodeError) as exc:
        logger.error("gh CLI error: %s", exc)
        return None


def _get_username() -> str | None:
    user = _api_get("/user")
    return user.get("login") if user else None


def _search_issues(query: str, limit: int = 20) -> list[dict]:
    raw = _api_get("/search/issues", {"q": query, "sort": "updated", "order": "desc", "per_page": str(limit)})
    if not raw:
        return []
    return [
        {
            "number": item["number"],
            "title": item["title"],
            "repo": item.get("repository_url", "").split("repos/")[-1],
            "url": item["html_url"],
            "labels": [l["name"] for l in item.get("labels", [])],
            "author": item.get("user", {}).get("login", ""),
            "state": item.get("state", ""),
            "updated": item.get("updated_at", ""),
            "draft": item.get("draft", False),
        }
        for item in raw.get("items", [])
    ]


def fetch_github_data() -> dict:
    if not GITHUB_TOKEN:
        return {"error": "GITHUB_TOKEN not configured in .env. Generate one at https://github.com/settings/tokens"}

    username = _get_username()
    if not username:
        return {"error": "Failed to get GitHub username. Check your GITHUB_TOKEN."}

    assigned = _search_issues(f"assignee:{username} is:open is:issue")
    review_requested = _search_issues(f"review-requested:{username} is:open is:pr")
    authored_prs = _search_issues(f"author:{username} is:open is:pr")

    return {
        "username": username,
        "assigned_issues": assigned,
        "review_requested_prs": review_requested,
        "authored_prs": authored_prs,
        "fetched_at": datetime.now().isoformat(),
    }
