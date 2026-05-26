# Daily Pulse

A personal daily newsletter dashboard that aggregates your work across GitHub, Jira, Google (Email, Calendar, Docs), and Slack into a single beautiful view.

## Quick Start

```bash
cd daily-pulse
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # edit with your tokens
python app.py
```

Open http://127.0.0.1:8811 in your browser.

## Service Setup

### GitHub
1. Generate a personal access token at https://github.com/settings/tokens (classic, with `repo` scope)
2. Set `GITHUB_TOKEN` in `.env`

### Jira
1. Generate an API token at https://id.atlassian.com/manage-profile/security/api-tokens
2. Set `JIRA_EMAIL` and `JIRA_API_TOKEN` in `.env`

### Google (Email, Calendar, Docs)
1. Create a project at https://console.cloud.google.com
2. Enable Gmail, Calendar, and Drive APIs
3. Create OAuth2 credentials (Desktop app) and download `credentials.json` to project root
4. On first run, a browser window opens for consent. Token is cached to `token.json`

### Slack
1. Create a Slack app at https://api.slack.com/apps
2. Add `search:read` scope
3. Install to workspace and copy the Bot Token to `SLACK_BOT_TOKEN` in `.env`

## Features

- **Must Read/Watch** section auto-detects important emails (enablement, announcements, recordings)
- **Auto-refresh** every 30 minutes, or click Refresh manually
- **Graceful degradation** -- if a service is down, the rest still load
- Each service fetches in parallel for fast load times
