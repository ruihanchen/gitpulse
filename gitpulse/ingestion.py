from sqlalchemy import text
 
from gitpulse.db import engine
from gitpulse.github_client import GitHubClient
 
 
class SyncPipeline:
 
    def __init__(self, client: GitHubClient, verbose: bool = False):
        self.client = client
        self.verbose = verbose
 
    async def sync_org(self, org_name: str):
        org_id = None
 
        async for repo in self.client.get_repos(org_name):
            if org_id is None:
                org_id = repo["owner"]["id"]
                self._insert_org(org_id, org_name)
 
            self._insert_repo(org_id, repo)
            await self._sync_commits(repo["id"], repo["full_name"])
 
    def _insert_org(self, org_id: int, login: str):
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO orgs (id, login) VALUES (:id, :login) "
                    "ON CONFLICT DO NOTHING"
                ),
                {"id": org_id, "login": login},
            )
 
    def _insert_repo(self, org_id: int, repo: dict):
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
 
    async def _sync_commits(self, repo_id: int, repo_full_name: str):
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
 
                if self.verbose:
                    print(f"inserted {commit['sha'][:8]}")