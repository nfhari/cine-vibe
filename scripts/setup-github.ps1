# One-time GitHub setup for TicketBookingApp. Needs GitHub CLI (`gh auth login`) and admin on the repo.
# Usage:  .\scripts\setup-github.ps1 -Repo "your-user/ticket-booking-app"
param([Parameter(Mandatory = $true)][string]$Repo)
$ErrorActionPreference = "Stop"

# The GitHub config ships as _github\ (remote tools may not write .github\). Move it into place.
$root = Split-Path $PSScriptRoot -Parent
if (Test-Path "$root\_github") {
  Write-Host "0/4 Installing _github -> .github"
  New-Item -ItemType Directory -Force "$root\.github" | Out-Null
  Copy-Item "$root\_github\*" "$root\.github\" -Recurse -Force
  Remove-Item "$root\_github" -Recurse -Force
  Write-Host "    Commit and push .github before continuing (branch protection needs the checks to exist)."
}

Write-Host "1/4 Repo settings: squash merge only, auto-merge on, delete merged branches"
gh api -X PATCH "repos/$Repo" -F allow_squash_merge=true -F allow_merge_commit=false `
  -F allow_rebase_merge=false -F allow_auto_merge=true -F delete_branch_on_merge=true | Out-Null

Write-Host "2/4 Let GitHub Actions approve PRs (needed for the AI reviewer's approval)"
gh api -X PUT "repos/$Repo/actions/permissions/workflow" `
  -f default_workflow_permissions=read -F can_approve_pull_request_reviews=true | Out-Null

Write-Host "3/4 Protect main: PRs only, 1 approval, all checks green, conversations resolved"
$protection = @'
{
  "required_status_checks": {
    "strict": false,
    "contexts": ["PR hygiene", "Frontend (lint, test, build)", "Backend (lint, test)", "AI code review"]
  },
  "enforce_admins": false,
  "required_pull_request_reviews": {
    "required_approving_review_count": 1,
    "dismiss_stale_reviews": true,
    "require_code_owner_reviews": false
  },
  "required_conversation_resolution": true,
  "restrictions": null,
  "allow_force_pushes": false,
  "allow_deletions": false
}
'@
$protection | gh api -X PUT "repos/$Repo/branches/main/protection" --input - | Out-Null

Write-Host "4/4 Labels"
gh label create bug --color d73a4a --force --repo $Repo
gh label create no-automerge --color fbca04 --description "Keep this PR open for a human" --force --repo $Repo
foreach ($s in "critical", "high", "medium", "low") { gh label create "severity:$s" --color b60205 --force --repo $Repo }

Write-Host "Done. Now add the secrets listed in docs/AUTOMATION_SETUP.md"
