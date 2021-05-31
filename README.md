# GitPulse
 
![tests](https://github.com/ruihanchen/gitpulse/actions/workflows/test.yml/badge.svg)
![coverage](https://img.shields.io/badge/coverage-64%25-yellowgreen)
 
Pulls commit and PR data from a GitHub org and exposes contributor stats, PR turnaround percentiles, and bus factor calculations through a REST API. Sync runs as a CLI batch job; results are served by a FastAPI app.
 
## Setup
 
**Prerequisites:** Python 3.9, Docker
 
```bash
git clone https://github.com/ruihanchen/gitpulse
cd gitpulse
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
```
 
Copy `.env.example` to `.env` and fill in your GitHub token and database URL:
 
```
GITHUB_TOKEN=ghp_...
DATABASE_URL=postgresql://gitpulse:gitpulse@localhost:5432/gitpulse
```
 
Start Postgres:
 
```bash
docker-compose up -d
```
 
Run migrations:
 
```bash
alembic upgrade head
```
 
## Usage
 
Sync a GitHub org (fetches repos, commits, PRs, and reviews):
 
```bash
python -m gitpulse sync <org>
# e.g.
python -m gitpulse sync encode
```
 
![sync output](assets/sync-output.png)
 
Start the API:
 
```bash
uvicorn gitpulse.api:app --reload
```
 
### Endpoints
 
```
GET /health
GET /api/v1/sync-runs
GET /api/v1/orgs/{org}/contributors
GET /api/v1/orgs/{org}/pr-metrics
GET /api/v1/orgs/{org}/bus-factor?threshold=0.5
```
 
Examples:
 
```bash
curl localhost:8000/api/v1/orgs/encode/contributors
curl localhost:8000/api/v1/orgs/encode/pr-metrics
curl localhost:8000/api/v1/orgs/encode/bus-factor
```
 
![bus-factor response](assets/bus-factor.png)
 
Endpoints return 404 if the org hasn't been synced yet. Run the CLI sync first.
 
## Design decisions
 
### ON CONFLICT DO NOTHING, not DO UPDATE
 
When re-syncing an org, we'll try to insert rows that already exist. I used `ON CONFLICT DO NOTHING` rather than `DO UPDATE` because commit SHAs are immutable — if we already have a row for a given SHA, we don't need to touch it. `DO UPDATE` would silently overwrite fields on every re-sync, which makes it harder to detect bugs in the ingestion mapping. With `DO NOTHING`, a re-sync is safe to run at any time and won't corrupt existing data. The trade-off is that fields like author login won't update if a GitHub account is renamed, but that's an edge case I'm not worried about for v1.
 
### Bus factor in Python, not SQL
 
The bus factor algorithm takes per-repo commit counts and finds the minimum number of contributors whose combined commits exceed a threshold. I could have done this in SQL with window functions, but keeping it as a pure Python function makes it easy to unit test without a database. The SQL query to get commit counts per contributor is straightforward; the interesting logic is the algorithm itself, and I wanted that to be testable in isolation.
 
### asyncio.sleep, not time.sleep
 
The GitHub client uses httpx's async API, so everything runs in an event loop. When we hit the rate limit and need to wait before the next request, calling `time.sleep` blocks the entire event loop instead of just yielding. Sync was hanging mid-pagination on larger orgs until I tracked this down. `asyncio.sleep` yields control back while waiting, which is what you want in an async context.
 
### PERCENTILE_CONT in Postgres
 
PR turnaround percentiles are computed in SQL using `PERCENTILE_CONT` rather than pulling all PR rows into Python. For an org with thousands of PRs, loading all that data just to compute a few aggregates doesn't make sense when the database can do it directly.
 
## What's missing
 
- **PR state isn't updated on re-sync.** If a PR is open when first synced and later merged, re-running sync won't update it. Would need a separate update pass or webhook support to handle this properly.
- **No real-time sync.** Everything is batch. For analytics use cases this is fine, but there's no way to get fresh data without re-running the CLI.
- **Single user only.** The GitHub token lives in `.env`. No auth layer on the API, no multi-tenant support.
- **Ghost users in contributor stats.** Commits without a linked GitHub account are grouped by `author_login` with a fallback to `'ghost'`. The stats are accurate but the `'ghost'` bucket can be noisy for orgs with a lot of external contributors.