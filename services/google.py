import os
import logging
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)

CREDENTIALS_FILE = Path(os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json"))
TOKEN_FILE = Path(os.getenv("GOOGLE_TOKEN_FILE", "token.json"))
SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/calendar.readonly",
    "https://www.googleapis.com/auth/drive.metadata.readonly",
]


def _get_creds():
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError:
        logger.error("Google API libraries not installed. Run: pip install google-api-python-client google-auth-oauthlib")
        return None

    creds = None
    if TOKEN_FILE.exists():
        try:
            creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
        except Exception as exc:
            logger.error("Failed to load token.json: %s", exc)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception as exc:
                logger.error("Failed to refresh Google token: %s", exc)
                creds = None
        if not creds or not creds.valid:
            if CREDENTIALS_FILE.exists():
                flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_FILE), SCOPES)
                creds = flow.run_local_server(port=0)
            else:
                logger.warning("No Google credentials.json found at %s", CREDENTIALS_FILE)
                return None
        TOKEN_FILE.write_text(creds.to_json())

    return creds


def _fetch_emails(creds) -> dict:
    try:
        from googleapiclient.discovery import build

        service = build("gmail", "v1", credentials=creds)
        results = service.users().messages().list(
            userId="me", q="is:unread", maxResults=20
        ).execute()

        messages = []
        for msg_meta in results.get("messages", [])[:20]:
            msg = service.users().messages().get(
                userId="me", id=msg_meta["id"], format="metadata",
                metadataHeaders=["From", "Subject", "Date"]
            ).execute()
            headers = {h["name"]: h["value"] for h in msg.get("payload", {}).get("headers", [])}
            messages.append({
                "id": msg_meta["id"],
                "from": headers.get("From", ""),
                "subject": headers.get("Subject", ""),
                "date": headers.get("Date", ""),
                "snippet": msg.get("snippet", ""),
            })
        return {"emails": messages, "total": results.get("resultSizeEstimate", 0)}
    except Exception as exc:
        logger.error("Failed to fetch emails: %s", exc)
        return {"error": str(exc)}


def _fetch_calendar(creds) -> dict:
    try:
        from googleapiclient.discovery import build

        service = build("calendar", "v3", credentials=creds)
        now = datetime.now(timezone.utc).isoformat()
        results = service.events().list(
            calendarId="primary", timeMin=now,
            maxResults=15, singleEvents=True, orderBy="startTime"
        ).execute()

        events = []
        for event in results.get("items", []):
            start = event.get("start", {})
            end = event.get("end", {})
            events.append({
                "summary": event.get("summary", "(No title)"),
                "start": start.get("dateTime", start.get("date", "")),
                "end": end.get("dateTime", end.get("date", "")),
                "attendees": len(event.get("attendees", [])),
                "meet_link": event.get("hangoutLink", ""),
                "html_link": event.get("htmlLink", ""),
                "status": event.get("status", ""),
            })
        return {"events": events}
    except Exception as exc:
        logger.error("Failed to fetch calendar: %s", exc)
        return {"error": str(exc)}


def _fetch_docs(creds) -> dict:
    try:
        from googleapiclient.discovery import build

        service = build("drive", "v3", credentials=creds)
        results = service.files().list(
            q="mimeType='application/vnd.google-apps.document'",
            orderBy="modifiedTime desc",
            pageSize=10,
            fields="files(id,name,modifiedTime,webViewLink)"
        ).execute()

        docs = [
            {
                "id": f["id"],
                "name": f["name"],
                "modified": f.get("modifiedTime", ""),
                "url": f.get("webViewLink", ""),
            }
            for f in results.get("files", [])
        ]
        return {"docs": docs}
    except Exception as exc:
        logger.error("Failed to fetch docs: %s", exc)
        return {"error": str(exc)}


def _fetch_ai_emails(creds) -> dict:
    """Fetch AI-related emails from the last 30 days for the AI Radar sidebar."""
    try:
        from googleapiclient.discovery import build

        ai_terms = [
            "ai first", "ai-first", "adlc", "agentic", "strat builder",
            "strat creator", "rfe builder", "rfe creator", "skills registry",
            "ambient code", "ai quality", "ai agent", "tiger team",
            "openshift ai", "rhoai", "mlflow", "feature store",
            "ai engineering", "ai initiative", "enablement materials",
            "weekly update", "lunch n learn", "community of practice",
        ]
        q_parts = " OR ".join(f'"{t}"' for t in ai_terms)
        query = f"newer_than:30d ({q_parts})"

        service = build("gmail", "v1", credentials=creds)
        results = service.users().messages().list(
            userId="me", q=query, maxResults=30
        ).execute()

        messages = []
        for msg_meta in results.get("messages", [])[:30]:
            msg = service.users().messages().get(
                userId="me", id=msg_meta["id"], format="metadata",
                metadataHeaders=["From", "Subject", "Date"]
            ).execute()
            headers = {h["name"]: h["value"] for h in msg.get("payload", {}).get("headers", [])}
            messages.append({
                "id": msg_meta["id"],
                "from": headers.get("From", ""),
                "subject": headers.get("Subject", ""),
                "date": headers.get("Date", ""),
                "snippet": msg.get("snippet", ""),
            })
        return {"emails": messages, "total": results.get("resultSizeEstimate", 0)}
    except Exception as exc:
        logger.error("Failed to fetch AI emails: %s", exc)
        return {"error": str(exc)}


def fetch_google_data() -> dict:
    creds = _get_creds()
    if not creds:
        return {"error": "Google not authenticated. Place credentials.json in project root and restart."}

    return {
        "email": _fetch_emails(creds),
        "ai_emails": _fetch_ai_emails(creds),
        "calendar": _fetch_calendar(creds),
        "docs": _fetch_docs(creds),
        "fetched_at": datetime.now().isoformat(),
    }
