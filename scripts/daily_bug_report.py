"""Daily bug report: Azure DevOps Bugs (+ GitHub issues labelled "bug") -> HTML email.

Standard library only. Configure with environment variables (see
docs/AUTOMATION_SETUP.md). Set DRY_RUN=1 to print the email instead of sending it.
"""

from __future__ import annotations

import base64
import html
import json
import os
import smtplib
import ssl
import sys
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from zoneinfo import ZoneInfo

API = "7.1"
FIELDS = [
    "System.Id",
    "System.Title",
    "System.State",
    "System.AssignedTo",
    "System.CreatedDate",
    "System.ChangedDate",
    "Microsoft.VSTS.Common.Severity",
    "Microsoft.VSTS.Common.Priority",
    "Microsoft.VSTS.Common.ClosedDate",
    "Microsoft.VSTS.Common.ResolvedDate",
]
# Agile process: To Do=New, In Progress=Active, Code Review=Resolved, Deployed=Closed
STATE_LABEL = {"New": "To Do", "Active": "In Progress", "Resolved": "Code Review", "Closed": "Deployed"}


def env(name: str, default: str | None = None) -> str | None:
    value = os.environ.get(name, "").strip()
    return value or default


def http_json(url: str, headers: dict, body: dict | None = None) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    if data:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)


def parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


# ------------------------------------------------------------------ sources
def azure_bugs(org: str, project: str, pat: str) -> list[dict]:
    token = base64.b64encode(f":{pat}".encode()).decode()
    headers = {"Authorization": f"Basic {token}", "Accept": "application/json"}
    base = f"https://dev.azure.com/{org}/{urllib.parse.quote(project)}/_apis/wit"
    since = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
    wiql = {
        "query": (
            "SELECT [System.Id] FROM WorkItems "
            "WHERE [System.TeamProject] = @project AND [System.WorkItemType] = 'Bug' "
            f"AND ([System.State] <> 'Closed' OR [Microsoft.VSTS.Common.ClosedDate] >= '{since}') "
            "AND [System.State] <> 'Removed' "
            "ORDER BY [Microsoft.VSTS.Common.Severity] ASC, [System.CreatedDate] DESC"
        )
    }
    ids = [w["id"] for w in http_json(f"{base}/wiql?api-version={API}", headers, wiql)["workItems"]]
    items: list[dict] = []
    for i in range(0, len(ids), 200):
        chunk = ",".join(map(str, ids[i : i + 200]))
        url = f"{base}/workitems?ids={chunk}&fields={','.join(FIELDS)}&api-version={API}"
        for w in http_json(url, headers)["value"]:
            f = w["fields"]
            assigned = f.get("System.AssignedTo")
            state = f.get("System.State", "")
            items.append(
                {
                    "source": "Azure",
                    "id": w["id"],
                    "title": f.get("System.Title", ""),
                    "state": STATE_LABEL.get(state, state),
                    "open": state != "Closed",
                    "assignee": assigned.get("displayName") if isinstance(assigned, dict) else (assigned or "Unassigned"),
                    "severity": f.get("Microsoft.VSTS.Common.Severity", "3 - Medium"),
                    "priority": f.get("Microsoft.VSTS.Common.Priority", ""),
                    "created": parse_dt(f.get("System.CreatedDate")),
                    "closed": parse_dt(f.get("Microsoft.VSTS.Common.ClosedDate")),
                    "url": f"https://dev.azure.com/{org}/{urllib.parse.quote(project)}/_workitems/edit/{w['id']}",
                }
            )
    return items


def github_bugs(repo: str, token: str) -> list[dict]:
    since = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    items: list[dict] = []
    for state in ("open", "closed"):
        url = f"https://api.github.com/repos/{repo}/issues?labels=bug&state={state}&per_page=100"
        if state == "closed":
            url += f"&since={since}"
        for issue in http_json(url, headers):
            if "pull_request" in issue:
                continue
            closed = parse_dt(issue.get("closed_at"))
            if state == "closed" and (not closed or closed < parse_dt(since)):
                continue
            labels = {lbl["name"] for lbl in issue.get("labels", [])}
            sev = "3 - Medium"
            for level in ("1 - Critical", "2 - High", "4 - Low"):
                if f"severity:{level.split(' - ')[1].lower()}" in {x.lower() for x in labels}:
                    sev = level
            items.append(
                {
                    "source": "GitHub",
                    "id": issue["number"],
                    "title": issue["title"],
                    "state": "Open" if state == "open" else "Closed",
                    "open": state == "open",
                    "assignee": (issue.get("assignee") or {}).get("login", "Unassigned"),
                    "severity": sev,
                    "priority": "",
                    "created": parse_dt(issue.get("created_at")),
                    "closed": closed,
                    "url": issue["html_url"],
                }
            )
    return items


# ------------------------------------------------------------------- render
def render(bugs: list[dict], tz: ZoneInfo, warnings: list[str]) -> tuple[str, str]:
    now = datetime.now(timezone.utc)
    day_ago = now - timedelta(days=1)
    open_bugs = [b for b in bugs if b["open"]]
    new_today = [b for b in bugs if b["created"] and b["created"] >= day_ago]
    closed_today = [b for b in bugs if not b["open"] and b["closed"] and b["closed"] >= day_ago]
    critical = [b for b in open_bugs if str(b["severity"]).startswith(("1", "2"))]
    by_state = Counter(b["state"] for b in open_bugs)
    by_owner = Counter(b["assignee"] for b in open_bugs)

    date_str = now.astimezone(tz).strftime("%a %d %b %Y")
    subject = f"🐞 Bug report {date_str}: {len(open_bugs)} open, {len(new_today)} new, {len(closed_today)} fixed"
    if critical:
        subject += f", {len(critical)} critical/high"

    def esc(v) -> str:
        return html.escape(str(v))

    def table(rows: list[dict]) -> str:
        if not rows:
            return "<p style='color:#666'>None 🎉</p>"
        trs = "".join(
            f"<tr><td><a href='{esc(b['url'])}'>{esc(b['source'])} #{b['id']}</a></td>"
            f"<td>{esc(b['title'])}</td><td>{esc(b['severity'])}</td>"
            f"<td>{esc(b['state'])}</td><td>{esc(b['assignee'])}</td>"
            f"<td>{(now - b['created']).days if b['created'] else ''}d</td></tr>"
            for b in rows
        )
        return (
            "<table cellpadding='6' style='border-collapse:collapse;font-size:13px' border='1'>"
            "<tr style='background:#f3e8ff'><th>Item</th><th>Title</th><th>Severity</th>"
            f"<th>Stage</th><th>Owner</th><th>Age</th></tr>{trs}</table>"
        )

    def counts(c: Counter) -> str:
        return "".join(f"<li>{esc(k)}: <b>{v}</b></li>" for k, v in c.most_common()) or "<li>None</li>"

    warn = "".join(f"<p style='color:#b45309'>⚠️ {esc(w)}</p>" for w in warnings)
    body = f"""<div style="font-family:Segoe UI,Arial,sans-serif;max-width:900px">
<h2 style="color:#7c3aed">🎬 TicketBookingApp daily bug report: {esc(date_str)}</h2>{warn}
<p><b>{len(open_bugs)}</b> open · <b>{len(new_today)}</b> new in last 24h ·
<b>{len(closed_today)}</b> fixed in last 24h · <b style="color:#dc2626">{len(critical)}</b> critical/high open</p>
<table><tr><td valign="top"><h4>Open by stage</h4><ul>{counts(by_state)}</ul></td>
<td valign="top" style="padding-left:40px"><h4>Open by owner</h4><ul>{counts(by_owner)}</ul></td></tr></table>
<h3>🔥 Critical / high open</h3>{table(critical)}
<h3>🆕 New in last 24h</h3>{table(new_today)}
<h3>✅ Fixed in last 24h</h3>{table(closed_today)}
<h3>📋 All open bugs</h3>{table(open_bugs)}
</div>"""
    return subject, body


def send(subject: str, body: str) -> None:
    to = env("REPORT_TO")
    user, password = env("SMTP_USER"), env("SMTP_PASSWORD")
    if env("DRY_RUN") or not (to and user and password):
        print("DRY RUN (set REPORT_TO, SMTP_USER, SMTP_PASSWORD to send)\n", subject, "\n", body)
        return
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = subject, user, to
    msg.set_content("Open this email in an HTML-capable client.")
    msg.add_alternative(body, subtype="html")
    host, port = env("SMTP_HOST", "smtp.gmail.com"), int(env("SMTP_PORT", "465"))
    ctx = ssl.create_default_context()
    if port == 465:
        with smtplib.SMTP_SSL(host, port, context=ctx) as s:
            s.login(user, password)
            s.send_message(msg)
    else:
        with smtplib.SMTP(host, port) as s:
            s.starttls(context=ctx)
            s.login(user, password)
            s.send_message(msg)
    print(f"Sent: {subject}")


def main() -> int:
    bugs: list[dict] = []
    warnings: list[str] = []
    org, pat = env("AZDO_ORG"), env("AZDO_PAT")
    if org and pat:
        try:
            bugs += azure_bugs(org, env("AZDO_PROJECT", "TicketBookingApp"), pat)
        except Exception as exc:  # report the failure in the email instead of failing silently
            warnings.append(f"Could not read Azure DevOps: {exc}")
    else:
        warnings.append("Azure DevOps not configured (AZDO_ORG / AZDO_PAT); showing GitHub issues only.")
    repo, token = env("GITHUB_REPOSITORY"), env("GITHUB_TOKEN")
    if repo and token:
        try:
            bugs += github_bugs(repo, token)
        except Exception as exc:
            warnings.append(f"Could not read GitHub issues: {exc}")
    subject, body = render(bugs, ZoneInfo(env("REPORT_TZ", "Asia/Kolkata")), warnings)
    send(subject, body)
    return 0


if __name__ == "__main__":
    sys.exit(main())
