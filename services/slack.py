import os
import logging
from datetime import datetime

import requests

logger = logging.getLogger(__name__)

SLACK_TOKEN = os.getenv("SLACK_BOT_TOKEN", "")
SLACK_BASE = "https://slack.com/api"


def _slack_get(method: str, params: dict | None = None) -> dict | None:
    if not SLACK_TOKEN:
        return None
    try:
        resp = requests.get(
            f"{SLACK_BASE}/{method}",
            headers={"Authorization": f"Bearer {SLACK_TOKEN}"},
            params=params or {},
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
        if not data.get("ok"):
            logger.warning("Slack %s error: %s", method, data.get("error"))
            return None
        return data
    except requests.RequestException as exc:
        logger.error("Slack request failed: %s", exc)
        return None


def fetch_slack_data() -> dict:
    if not SLACK_TOKEN:
        return {"error": "SLACK_BOT_TOKEN not configured in .env"}

    # Fetch recent DMs and mentions
    mentions = []
    search_result = _slack_get("search.messages", {"query": "to:me", "count": 15, "sort": "timestamp"})
    if search_result:
        for match in search_result.get("messages", {}).get("matches", []):
            mentions.append({
                "text": match.get("text", "")[:200],
                "username": match.get("username", ""),
                "channel": match.get("channel", {}).get("name", ""),
                "timestamp": match.get("ts", ""),
                "permalink": match.get("permalink", ""),
            })

    return {
        "mentions": mentions,
        "fetched_at": datetime.now().isoformat(),
    }
