# Automation setup: PRs, AI review, deploys, daily bug email

## How it works

```
developer pushes branch ─► opens PR (title "feat(x): ...", body has AB#123)
        │
        ├─ PR hygiene ─────── title format + Azure Boards link
        ├─ Frontend ───────── npm ci, lint, test, build
        ├─ Backend ────────── ruff, pytest against a real Postgres 16
        ├─ Vercel preview ─── preview URL commented on the PR
        └─ AI code review ─── (after checks pass) Claude posts inline comments,
                              then APPROVES if 0 blockers/majors, else REQUESTS CHANGES
        │
auto-merge (squash) fires when all checks are green + approved
        │
main ─► Vercel production deploy (GitHub Actions)
     ─► Render redeploys the API (autoDeployTrigger: checksPass)
     ─► Azure Boards card moves to Closed/Deployed via AB# link

every day 08:00 IST ─► bug summary email (Azure DevOps Bugs + GitHub "bug" issues)
```

Add the label `no-automerge` to any PR a human must look at before it merges.

## Files

| File | Purpose |
|---|---|
| `.github/workflows/pipeline.yml` | checks, preview, AI review + auto-approve, prod frontend deploy |
| `.github/workflows/auto-merge.yml` | turns on squash auto-merge for ready PRs |
| `.github/workflows/daily-bug-report.yml` + `scripts/daily_bug_report.py` | daily bug email |
| `.github/review-guidelines.md` | what the AI reviewer blocks on (edit freely) |
| `.github/pull_request_template.md`, `ISSUE_TEMPLATE/` | PR and bug forms |
| `.github/CODEOWNERS` | auto-request the right engineer (fill in usernames) |
| `.github/dependabot.yml` | weekly dependency PRs (they go through the same review) |
| `render.yaml` | FastAPI on Render free plan |
| `frontend/vercel.json` | Vite SPA config; turns off Vercel's own Git deploys so CI controls them |
| `scripts/setup-github.ps1` | branch protection, merge settings, labels |

The app must expose `GET /health` on the API and read `DATABASE_URL`, `CORS_ORIGINS`
(backend) and `VITE_API_URL` (frontend).

## One-time setup (about 30 minutes)

### 1. GitHub repo
1. Move `_github\` to `.github\` (the setup script below does it for you, or run
   `Move-Item _github .github`). Then create a **private** repo and push the project to `main`.
2. Install the Claude GitHub App on it: https://github.com/apps/claude
3. Install GitHub CLI, `gh auth login`, then in PowerShell from the repo root:
   `.\scripts\setup-github.ps1 -Repo "<you>/ticket-booking-app"`

### 2. Claude reviewer
Add **one** repo secret (Settings › Secrets and variables › Actions):
- `ANTHROPIC_API_KEY` from https://platform.claude.com, **or**
- `CLAUDE_CODE_OAUTH_TOKEN` from `claude setup-token` (uses your Claude subscription). If you pick this,
  swap the commented line in `pipeline.yml`.

### 3. Database: Neon (free)
1. https://neon.tech › new project `ticketbooking`, region close to Render (Singapore).
2. Copy the pooled connection string (ends with `?sslmode=require`).

### 4. API: Render (free)
1. https://render.com › New › Blueprint › pick the repo. It reads `render.yaml`.
2. Paste `DATABASE_URL` (Neon) and `CORS_ORIGINS` (your Vercel URL, add later if needed).
3. Free instances sleep after ~15 min idle; first request takes ~30-60 s to wake.

### 5. Frontend: Vercel (free Hobby)
1. https://vercel.com › Add New Project › import the repo, **Root Directory = `frontend`**.
2. Project › Settings › Environment Variables: `VITE_API_URL` = your Render URL.
3. Create a token (Account Settings › Tokens). Run `npx vercel link` inside the repo, then read
   `.vercel/project.json` for the ids.
4. GitHub repo secrets: `VERCEL_TOKEN`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID`.

### 6. Azure Boards link
Install the **Azure Boards** app for GitHub (Azure DevOps › Project settings › GitHub connections)
and connect the repo. `AB#123` in a PR then links the work item, and merging moves it to Closed.

### 7. Daily bug email
Repo **variables**: `AZDO_ORG` (org name), `AZDO_PROJECT` (`TicketBookingApp`), `REPORT_TO`
(comma-separated emails), optional `REPORT_TZ` (default `Asia/Kolkata`).
Repo **secrets**:
- `AZDO_PAT`: Azure DevOps PAT with *Work Items: Read* only.
- `SMTP_USER` / `SMTP_PASSWORD`: a Gmail address and a Gmail **App Password**
  (Google Account › Security › 2-Step Verification › App passwords). For another provider set
  `SMTP_HOST` / `SMTP_PORT` variables.

Test it: Actions › Daily bug report › Run workflow.
Change the time in the `cron` line (UTC). `30 2 * * *` = 08:00 IST.

## Notes and limits
- The AI reviewer only runs on PRs from branches in this repo (not forks) and only after checks pass.
- Anything in a PR telling the reviewer to approve is treated as a blocker, but auto-approval is still
  a trust trade-off. Use `no-automerge` for payments/auth/migration PRs, or raise
  `required_approving_review_count` to 2 to always need a human too.
- Each review uses API tokens (or subscription usage). `--max-turns 40` and a 20 min timeout cap it.
- GitHub Actions minutes: unlimited on public repos, 2,000/month free on private repos.
