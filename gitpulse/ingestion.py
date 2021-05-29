import logging
from typing import Optional
 
from sqlalchemy import text
 
from gitpulse.db import engine
from gitpulse.github_client import GitHubClient
 
logger = logging.getLogger(__name__)
 
 
class SyncPipeline:
 
    def __init__(self, client: GitHubClient):
        self.client = client
 
    async def sync_org(self, org_name: str) -> None:
        self._commits_synced = 0
        self._prs_synced = 0
        self._reviews_synced = 0
 
        run_id = self._start_sync_run(org_name)
        logger.info("starting sync for org=%s", org_name)
 
        try:
            org_id = None
 
            async for repo in self.client.get_repos(org_name):
                if org_id is None:
                    org_id = repo["owner"]["id"]
                    self._insert_org(org_id, org_name)
 
                logger.info("syncing %s", repo["full_name"])
                self._insert_repo(org_id, repo)
                await self._sync_commits(repo["id"], repo["full_name"])
                await self._sync_prs(repo["id"], repo["full_name"])
 
            self._finish_sync_run(run_id, "success")
            logger.info(
                "sync complete: %d commits, %d PRs (%d API calls)",
                self._commits_synced,
                self._prs_synced,
                self.client.api_calls_made,
            )
        except Exception as e:
            self._finish_sync_run(run_id, "failed", error=str(e))
            logger.error("sync failed for org=%s", org_name, exc_info=True)
            raise
 
    def _start_sync_run(self, org_name: str) -> int:
        with engine.begin() as conn:
            result = conn.execute(
                text(
                    "INSERT INTO sync_runs (org, status, started_at) "
                    "VALUES (:org, 'running', NOW()) RETURNING id"
                ),
                {"org": org_name},
            )
            return result.fetchone()[0]
 
    def _finish_sync_run(self, run_id: int, status: str, error: Optional[str] = None) -> None:
        with engine.begin() as conn:
            conn.execute(
                text("""
                    UPDATE sync_runs SET
                        status = :status,
                        finished_at = NOW(),
                        commits_synced = :commits_synced,
                        prs_synced = :prs_synced,
                        reviews_synced = :reviews_synced,
                        github_api_calls_made = :github_api_calls_made,
                        error_message = :error_message
                    WHERE id = :id
                """),
                {
                    "id": run_id,
                    "status": status,
                    "commits_synced": self._commits_synced,
                    "prs_synced": self._prs_synced,
                    "reviews_synced": self._reviews_synced,
                    "github_api_calls_made": self.client.api_calls_made,
                    "error_message": error,
                },
            )
 
    def _insert_org(self, org_id: int, login: str) -> None:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO orgs (id, login) VALUES (:id, :login) "
                    "ON CONFLICT DO NOTHING"
                ),
                {"id": org_id, "login": login},
            )
 
    def _insert_repo(self, org_id: int, repo: dict) -> None:
        with engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO repos (id, org_id, name, full_name, description, default_branch)
                    VALUES (:id, :org_id, :name, :full_name, :description, :default_branch)
                    ON CONFLICT DO NOTHING
                """),
                {
                    "id": repo["id"],
                    "org_id": org_id,
                    "name": repo["name"],
                    "full_name": repo["full_name"],
                    "description": repo.get("description"),
                    "default_branch": repo.get("default_branch"),
                },
            )
 
    async def _sync_commits(self, repo_id: int, repo_full_name: str) -> None:
        with engine.begin() as conn:
            async for commit in self.client.get_commits(repo_full_name):
                author = commit.get("author")
 
                if author:
                    conn.execute(
                        text(
                            "INSERT INTO contributors (id, login, name) "
                            "VALUES (:id, :login, :name) "
                            "ON CONFLICT DO NOTHING"
                        ),
                        {
                            "id": author["id"],
                            "login": author["login"],
                            "name": author.get("name"),
                        },
                    )
 
                conn.execute(
                    text("""
                        INSERT INTO commits
                            (repo_id, sha, author_id, author_login, message, committed_at)
                        VALUES
                            (:repo_id, :sha, :author_id, :author_login, :message, :committed_at)
                        ON CONFLICT DO NOTHING
                    """),
                    {
                        "repo_id": repo_id,
                        "sha": commit["sha"],
                        "author_id": author["id"] if author else None,
                        "author_login": (
                            author["login"] if author
                            else commit["commit"]["author"].get("name")
                        ),
                        "message": commit["commit"]["message"],
                        "committed_at": commit["commit"]["author"]["date"],
                    },
                )
 
                self._commits_synced += 1
 
    async def _sync_prs(self, repo_id: int, repo_full_name: str) -> None:
        async for pr in self.client.get_pull_requests(repo_full_name):
            author = pr.get("user")
 
            with engine.begin() as conn:
                if author:
                    conn.execute(
                        text(
                            "INSERT INTO contributors (id, login, name) "
                            "VALUES (:id, :login, :name) "
                            "ON CONFLICT DO NOTHING"
                        ),
                        {
                            "id": author["id"],
                            "login": author["login"],
                            "name": author.get("name"),
                        },
                    )
 
                conn.execute(
                    text("""
                        INSERT INTO pull_requests
                            (id, repo_id, number, title, state, author_id, author_login,
                             created_at, closed_at, merged_at)
                        VALUES
                            (:id, :repo_id, :number, :title, :state, :author_id, :author_login,
                             :created_at, :closed_at, :merged_at)
                        ON CONFLICT DO NOTHING
                    """),
                    {
                        "id": pr["id"],
                        "repo_id": repo_id,
                        "number": pr["number"],
                        "title": pr.get("title"),
                        "state": pr.get("state"),
                        "author_id": author["id"] if author else None,
                        "author_login": author["login"] if author else None,
                        "created_at": pr.get("created_at"),
                        "closed_at": pr.get("closed_at"),
                        "merged_at": pr.get("merged_at"),
                    },
                )
 
            self._prs_synced += 1
 
            await self._sync_reviews(pr["id"], repo_full_name, pr["number"])
 
    async def _sync_reviews(self, pr_id: int, repo_full_name: str, pr_number: int) -> None:
        with engine.begin() as conn:
            async for review in self.client.get_reviews(repo_full_name, pr_number):
                reviewer = review.get("user")
 
                if reviewer:
                    conn.execute(
                        text(
                            "INSERT INTO contributors (id, login, name) "
                            "VALUES (:id, :login, :name) "
                            "ON CONFLICT DO NOTHING"
                        ),
                        {
                            "id": reviewer["id"],
                            "login": reviewer["login"],
                            "name": reviewer.get("name"),
                        },
                    )
 
                conn.execute(
                    text(
                        "INSERT INTO pr_reviews "
                        "(id, pull_request_id, reviewer_id, reviewer_login, state, submitted_at) "
                        "VALUES (:id, :pull_request_id, :reviewer_id, :reviewer_login, :state, :submitted_at) "
                        "ON CONFLICT DO NOTHING"
                    ),
                    {
                        "id": review["id"],
                        "pull_request_id": pr_id,
                        "reviewer_id": reviewer["id"] if reviewer else None,
                        "reviewer_login": reviewer["login"] if reviewer else None,
                        "state": review.get("state"),
                        "submitted_at": review.get("submitted_at"),
                    },
                )
 
                self._reviews_synced += 1