import os
import logging
from datetime import datetime

import requests

logger = logging.getLogger(__name__)

JIRA_BASE = os.getenv("JIRA_BASE_URL", "https://redhat.atlassian.net")
JIRA_EMAIL = os.getenv("JIRA_EMAIL", "")
JIRA_TOKEN = os.getenv("JIRA_API_TOKEN", "")


def _jira_get(path: str, params: dict | None = None) -> dict | None:
    if not JIRA_EMAIL or not JIRA_TOKEN:
        return None
    try:
        resp = requests.get(
            f"{JIRA_BASE}/rest/api/3{path}",
            auth=(JIRA_EMAIL, JIRA_TOKEN),
            params=params or {},
            headers={"Accept": "application/json"},
            timeout=15,
        )
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException as exc:
        logger.error("Jira request failed (%s): %s", path, exc)
        if hasattr(exc, 'response') and exc.response is not None:
            logger.error("Jira response %s: %s", exc.response.status_code, exc.response.text[:300])
        return None


def fetch_jira_data() -> dict:
    if not JIRA_EMAIL or not JIRA_TOKEN:
        return {"error": "JIRA_EMAIL and JIRA_API_TOKEN not configured in .env"}

    jql = "assignee = currentUser() AND statusCategory != Done ORDER BY updated DESC"
    data = _jira_get("/search/jql", {
        "jql": jql,
        "maxResults": 30,
        "fields": "summary,status,priority,issuetype,updated,project,labels,fixVersions",
    })

    if not data:
        return {"error": "Failed to fetch Jira issues. Check JIRA_EMAIL and JIRA_API_TOKEN in .env, and server logs for details."}

    issues = []
    for item in data.get("issues", []):
        fields = item.get("fields", {})
        issues.append({
            "key": item["key"],
            "summary": fields.get("summary", ""),
            "status": fields.get("status", {}).get("name", ""),
            "priority": fields.get("priority", {}).get("name", ""),
            "type": fields.get("issuetype", {}).get("name", ""),
            "project": fields.get("project", {}).get("name", ""),
            "project_key": fields.get("project", {}).get("key", ""),
            "updated": fields.get("updated", ""),
            "labels": fields.get("labels", []),
            "fix_versions": [v["name"] for v in fields.get("fixVersions", [])],
            "url": f"{JIRA_BASE}/browse/{item['key']}",
        })

    return {
        "issues": issues,
        "total": data.get("total", len(issues)),
        "fetched_at": datetime.now().isoformat(),
    }
