# GitPulse
 
GitHub org analytics — contributor stats, PR metrics, bus factor.
 
## Setup
 
```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/Scripts/activate  # Git Bash
pip install -r requirements.txt
```
 
Copy `.env.example` to `.env` and fill in your values:
 
```
GITHUB_TOKEN=ghp_...
DATABASE_URL=postgresql://gitpulse:gitpulse@localhost:5432/gitpulse
```
 
Start the database:
 
```bash
docker-compose up -d
```
 
Run migrations:
 
```bash
alembic upgrade head
```
 
## Usage
 
Sync a GitHub org:
 
```bash
python -m gitpulse sync <org>
```
 
Start the API server:
 
```bash
uvicorn gitpulse.api:app --reload
```
 
API runs at `http://localhost:8000`. Endpoints:
 
- `GET /api/v1/orgs/{org}/contributors`
- `GET /api/v1/orgs/{org}/pr-metrics`
- `GET /api/v1/orgs/{org}/bus-factor`
- `GET /api/v1/sync-runs`
- `GET /health`
## TODO
 
- add performance benchmarks for large orgs