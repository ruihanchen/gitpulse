import pytest
from sqlalchemy import text
 
from gitpulse.ingestion import SyncPipeline
 
 
class MockGitHubClient:
 
    def __init__(self):
        self._api_calls = 0
 
    @property
    def api_calls_made(self):
        return self._api_calls
 
    async def get_repos(self, org):
        self._api_calls += 1
        yield {
            "id": 1001,
            "name": "test-repo",
            "full_name": f"{org}/test-repo",
            "owner": {"id": 100, "login": org},
            "description": None,
            "default_branch": "main",
        }
 
    async def get_commits(self, repo_full_name, since=None):
        self._api_calls += 1
        yield {
            "sha": "abc123def456abc123def456abc123def456abcd",
            "author": {"id": 200, "login": "alice", "name": "Alice"},
            "commit": {
                "message": "initial commit",
                "author": {"date": "2021-06-01T00:00:00Z", "name": "Alice"},
            },
        }
 
    async def get_pull_requests(self, repo_full_name, state="all"):
        self._api_calls += 1
        return
        yield
 
    async def get_reviews(self, repo_full_name, pr_number):
        self._api_calls += 1
        return
        yield
 
    async def close(self):
        pass
 
 
@pytest.mark.asyncio
async def test_sync_is_idempotent(db_conn):
    client = MockGitHubClient()
    pipeline = SyncPipeline(client=client)
 
    await pipeline.sync_org("testorg")
    await pipeline.sync_org("testorg")
 
    result = db_conn.execute(
        text("SELECT COUNT(*) FROM orgs WHERE login = 'testorg'")
    )
    assert result.fetchone()[0] == 1
 
 
@pytest.mark.asyncio
async def test_sync_run_recorded(db_conn):
    client = MockGitHubClient()
    pipeline = SyncPipeline(client=client)
 
    await pipeline.sync_org("testorg")
 
    result = db_conn.execute(
        text(
            "SELECT status FROM sync_runs WHERE org = 'testorg' "
            "ORDER BY started_at DESC LIMIT 1"
        )
    )
    row = result.fetchone()
    assert row is not None
    assert row[0] == "success"