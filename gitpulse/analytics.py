from datetime import datetime, timedelta
 
from sqlalchemy import text
 
from gitpulse.db import engine
 
 
def get_contributor_stats(org_id: int) -> list[dict]:
    with engine.connect() as conn:
        result = conn.execute(
            text("""
                SELECT
                    COALESCE(c.author_login, 'ghost') AS author_login,
                    COUNT(*) AS commit_count
                FROM commits c
                JOIN repos r ON c.repo_id = r.id
                WHERE r.org_id = :org_id
                GROUP BY COALESCE(c.author_login, 'ghost')
                ORDER BY commit_count DESC
            """),
            {"org_id": org_id},
        )
        return [dict(row) for row in result]
 
 
def get_pr_metrics(org_id: int) -> dict:
    # PERCENTILE_CONT runs in the DB rather than pulling all rows into Python
    with engine.connect() as conn:
        result = conn.execute(
            text("""
                SELECT
                    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY turnaround_hours) AS p50,
                    PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY turnaround_hours) AS p75,
                    PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY turnaround_hours) AS p95,
                    AVG(turnaround_hours) AS mean_hours
                FROM (
                    SELECT
                        EXTRACT(EPOCH FROM (closed_at - created_at)) / 3600.0 AS turnaround_hours
                    FROM pull_requests pr
                    JOIN repos r ON pr.repo_id = r.id
                    WHERE r.org_id = :org_id
                      AND pr.closed_at IS NOT NULL
                      AND pr.created_at IS NOT NULL
                ) sub
                HAVING COUNT(*) > 0
            """),
            {"org_id": org_id},
        )
        row = result.fetchone()
        return dict(row) if row else {}
 
 
def get_commit_counts_by_repo(org_id: int, lookback_days: int = 180) -> dict[int, list[int]]:
    since = datetime.utcnow() - timedelta(days=lookback_days)
    with engine.connect() as conn:
        result = conn.execute(
            text("""
                SELECT
                    c.repo_id,
                    COALESCE(c.author_login, 'ghost') AS author_login,
                    COUNT(*) AS commit_count
                FROM commits c
                JOIN repos r ON c.repo_id = r.id
                WHERE r.org_id = :org_id
                  AND c.committed_at >= :since
                GROUP BY c.repo_id, COALESCE(c.author_login, 'ghost')
                ORDER BY c.repo_id, commit_count DESC
            """),
            {"org_id": org_id, "since": since},
        )
        counts_by_repo: dict[int, list[int]] = {}
        for row in result:
            repo_id = row.repo_id
            if repo_id not in counts_by_repo:
                counts_by_repo[repo_id] = []
            counts_by_repo[repo_id].append(row.commit_count)
        return counts_by_repo
 
 
def calculate_bus_factor(commit_counts: list[int], threshold: float = 0.5) -> dict:
    """Minimum contributors whose loss would leave >= threshold% unmaintained."""
    if not commit_counts:
        return {"bus_factor": 0, "risk_level": "LOW"}
 
    total = sum(commit_counts)
    if total == 0:
        return {"bus_factor": 0, "risk_level": "LOW"}
 
    sorted_counts = sorted(commit_counts, reverse=True)
    cumulative = 0
    for i, count in enumerate(sorted_counts):
        cumulative += count
        if cumulative / total >= threshold:
            bus_factor = i + 1
            break
    else:
        bus_factor = len(sorted_counts)
 
    if bus_factor <= 1:
        risk_level = "HIGH"
    elif bus_factor <= 2:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"
 
    return {"bus_factor": bus_factor, "risk_level": risk_level}