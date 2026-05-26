import logging

logger = logging.getLogger(__name__)

MAX_ITEMS = 0  # 0 = no limit

AI_KEYWORDS = [
    "ai first", "ai-first", "adlc", "agentic", "sdlc", "strat builder",
    "strat creator", "rfe builder", "rfe creator", "skills registry",
    "ambient code", "acp", "mcp", "model context protocol",
    "claude", "cursor", "copilot", "ai quality", "ai agent",
    "llm", "large language model", "generative ai", "gen ai",
    "openshift ai", "rhoai", "mlflow", "feature store", "feast",
    "machine learning", "ml pipeline", "inference", "fine-tun",
    "rag", "retrieval augmented", "vector database", "embedding",
    "code gen", "test gen", "autofix", "tiger team",
    "ai engineering", "ai initiative", "ai weekly",
    "prompt engineering", "ai safety", "responsible ai",
]


def _score_relevance(title: str, snippet: str) -> int:
    text = f"{title} {snippet}".lower()
    return sum(1 for kw in AI_KEYWORDS if kw in text)


def _categorize(title: str, snippet: str) -> str:
    text = f"{title} {snippet}".lower()
    if any(k in text for k in ["release", "launch", "announce", "new feature", "v0.", "v1.", "v2.", "ga ", "ea1", "ea2"]):
        return "release"
    if any(k in text for k in ["enablement", "session", "recording", "lunch n learn", "demo", "materials", "slides", "deck"]):
        return "meeting"
    if any(k in text for k in ["process", "workflow", "sdlc", "adlc", "ai first initiative", "roadmap", "phase"]):
        return "process"
    if any(k in text for k in ["blog", "article", "post", "paper", "read"]):
        return "blog"
    return "news"


CATEGORY_META = {
    "release": {"label": "New Release", "icon": "&#127881;", "color": "text-green-600 bg-green-50"},
    "blog": {"label": "Blog / Read", "icon": "&#128214;", "color": "text-blue-600 bg-blue-50"},
    "meeting": {"label": "Enablement / Watch", "icon": "&#127909;", "color": "text-purple-600 bg-purple-50"},
    "process": {"label": "Process Update", "icon": "&#9881;", "color": "text-orange-600 bg-orange-50"},
    "news": {"label": "AI Update", "icon": "&#9889;", "color": "text-sky-600 bg-sky-50"},
}


def extract_ai_news(all_data: dict) -> list[dict]:
    """Extract AI news exclusively from emails (last 30 days, fetched by google service)."""
    ai_emails = all_data.get("google", {}).get("ai_emails", {}).get("emails", [])

    items = []
    for em in ai_emails:
        title = em.get("subject", "")
        snippet = em.get("snippet", "")
        sender = em.get("from", "").split("<")[0].strip()
        cat = _categorize(title, snippet)
        items.append({
            "title": title,
            "source": sender,
            "snippet": snippet[:180],
            "date": em.get("date", ""),
            "category": cat,
            "relevance": _score_relevance(title, snippet),
            "url": None,
        })

    # Deduplicate by title (e.g. replies in same thread)
    seen = set()
    unique = []
    for item in items:
        key = item["title"].lower().lstrip("re: ").lstrip("fwd: ")[:60]
        if key not in seen:
            seen.add(key)
            unique.append(item)

    unique.sort(key=lambda x: x["relevance"], reverse=True)
    return unique[:MAX_ITEMS] if MAX_ITEMS else unique


def get_category_meta() -> dict:
    return CATEGORY_META
