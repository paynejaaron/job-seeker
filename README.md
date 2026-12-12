# Job Seeker

A daily feed of US-remote job postings for program and project management, strategy and operations (including chief of staff), and governance, risk, compliance and audit roles. Newest postings show first.

## How it works

1. `scripts/refresh.py` pulls postings from the public Himalayas and Remotive APIs, and from the USAJobs.gov API when a key is set.
2. It keeps fully remote US roles in the three role families, from full-time and contract work, with no salary floor.
3. `.github/workflows/refresh.yml` runs it every hour and commits `data/jobs.json`.
4. `index.html` (GitHub Pages) reads `data/jobs.json` and pulls Remotive, Remote OK and Jobicy live on every visit (Jobicy at most once an hour per device) (and when the tab comes back into view). It scores each posting 0–100 and lets you filter, sort, save and hide. Saved and hidden marks stay on the device.

## USAJobs.gov

1. Request a free API key at https://developer.usajobs.gov.
2. In the repo, go to Settings > Secrets and variables > Actions and add `USAJOBS_EMAIL` (the email used for the key) and `USAJOBS_KEY`.

## Run a refresh now

Actions > Hourly job refresh > Run workflow.

## Sources and terms

Listings from Himalayas, Remotive, Remote OK and Jobicy are shown for personal use, name their source, and link back to each posting on that site. They are not re-published to other job sites.

## Last-known-good snapshots

Before each major change, the current working version is saved as a branch:

1. `last-known-good`: always the most recent snapshot.
2. `lkg/YYYYMMDD-HHMM`: a dated snapshot that is never moved.

To roll back, reset `main` to the snapshot: `git checkout main && git reset --hard origin/last-known-good && git push --force origin main`.

## Maternity leave priority

The left pane (or Filters on a phone) has a "Maternity leave: Prioritize" chip. When on, postings that mention maternity or parental leave move to the top of every tab, and each one shows a leave tag. Detection reads the posting text; a posting with no tag may still offer leave. USAJobs.gov roles that are not temporary carry the federal benefit: up to 12 weeks of paid parental leave after 12 months of qualifying service (Federal Employee Paid Leave Act).
