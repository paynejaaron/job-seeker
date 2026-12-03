# Job Seeker

A daily feed of US-remote job postings for program and project management, strategy and operations (including chief of staff), and governance, risk, compliance and audit roles. Newest postings show first.

## How it works

1. `scripts/refresh.py` pulls postings from the public Himalayas and Remotive APIs, and from the USAJobs.gov API when a key is set.
2. It keeps fully remote US roles in the three role families, from full-time and contract work, with no salary floor.
3. `.github/workflows/refresh.yml` runs it once a day so the feed is ready by 12:00 ET, and commits `data/jobs.json`.
4. `index.html` (GitHub Pages) reads `data/jobs.json`, scores each posting 0–100 and lets you filter, sort, save and hide. Saved and hidden marks stay on the device.

## USAJobs.gov

1. Request a free API key at https://developer.usajobs.gov.
2. In the repo, go to Settings > Secrets and variables > Actions and add `USAJOBS_EMAIL` (the email used for the key) and `USAJOBS_KEY`.

## Run a refresh now

Actions > Daily job refresh > Run workflow.

## Sources and terms

Himalayas and Remotive listings are shown for personal use with links back to each posting, and are not re-published to other job sites.
