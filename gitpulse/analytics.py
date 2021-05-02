from sqlalchemy import text
 
from gitpulse.db import engine
 
 
def get_contributor_stats(org_id: int) -> list:
    with engine.connect() as conn:
        result = conn.execute(
            text("""
                SELECT
                    c.author_id,
                    c.author_login,
                    COUNT(*) AS commit_count
                FROM commits c
                JOIN repos r ON c.repo_id = r.id
                WHERE r.org_id = :org_id
                GROUP BY c.author_id, c.author_login
                ORDER BY commit_count DESC
            """),
            {"org_id": org_id},
        )
        return [dict(row) for row in result]
 
 
def get_pr_metrics(org_id: int) -> dict:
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
                ) sub
            """),
            {"org_id": org_id},
        )
        row = result.fetchone()
        return dict(row) if row else {}