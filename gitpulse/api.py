from dotenv import load_dotenv
load_dotenv()
 
import os
 
from fastapi import FastAPI, HTTPException
from sqlalchemy import text
 
from gitpulse.analytics import (
    calculate_bus_factor,
    get_commit_counts_by_repo,
    get_contributor_stats,
    get_pr_metrics,
)
from gitpulse.db import engine
 
app = FastAPI()
 
 
def _get_org_id(org: str) -> int:
    # query local DB: endpoint means "has been synced", not "exists on GitHub"
    with engine.connect() as conn:
        result = conn.execute(
            text("SELECT id FROM orgs WHERE login = :login"),
            {"login": org},
        )
        row = result.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="org not found, run sync first")
        return row.id
 
 
@app.get("/health")
def health():
    return {"status": "ok"}
 
 
@app.get("/api/v1/sync-runs")
def list_sync_runs():
    with engine.connect() as conn:
        result = conn.execute(
            text("SELECT * FROM sync_runs ORDER BY started_at DESC LIMIT 20")
        )
        return [dict(row) for row in result]
 
 
@app.get("/api/v1/orgs/{org}/contributors")
def get_contributors(org: str):
    org_id = _get_org_id(org)
    return get_contributor_stats(org_id)
 
 
@app.get("/api/v1/orgs/{org}/pr-metrics")
def get_pr_metrics_endpoint(org: str):
    org_id = _get_org_id(org)
    return get_pr_metrics(org_id)
 
 
@app.get("/api/v1/orgs/{org}/bus-factor")
def get_bus_factor(org: str, threshold: float = 0.5):
    org_id = _get_org_id(org)
    counts_by_repo = get_commit_counts_by_repo(org_id)
    results = {}
    for repo_id, counts in counts_by_repo.items():
        results[repo_id] = calculate_bus_factor(counts, threshold=threshold)
    return results