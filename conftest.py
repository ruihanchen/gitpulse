from dotenv import load_dotenv
load_dotenv()
 
import pytest
from sqlalchemy import text
 
from gitpulse.db import engine
 
 
@pytest.fixture(scope="session")
def db_engine():
    return engine
 
 
@pytest.fixture(scope="function")
def db_conn(db_engine):
    conn = db_engine.connect()
    trans = conn.begin()
    yield conn
    trans.rollback()
    conn.close()
 
 
@pytest.fixture(scope="function")
def test_org(db_engine):
    org_id = 8001
    repo_id = 80011
 
    with db_engine.begin() as conn:
        conn.execute(
            text("INSERT INTO orgs (id, login) VALUES (:id, :login) ON CONFLICT DO NOTHING"),
            {"id": org_id, "login": "testanalytics"},
        )
        conn.execute(
            text(
                "INSERT INTO repos (id, org_id, name, full_name) "
                "VALUES (:id, :org_id, :name, :full_name) ON CONFLICT DO NOTHING"
            ),
            {"id": repo_id, "org_id": org_id, "name": "test-repo", "full_name": "testanalytics/test-repo"},
        )
        for sha, author_login in [
            ("aaaa000000000000000000000000000000000001", "alice"),
            ("aaaa000000000000000000000000000000000002", "alice"),
            ("aaaa000000000000000000000000000000000003", "bob"),
        ]:
            conn.execute(
                text(
                    "INSERT INTO commits (repo_id, sha, author_login, committed_at) "
                    "VALUES (:repo_id, :sha, :author_login, NOW()) ON CONFLICT DO NOTHING"
                ),
                {"repo_id": repo_id, "sha": sha, "author_login": author_login},
            )
 
    yield {"org_id": org_id, "repo_id": repo_id, "org_login": "testanalytics"}
 
    with db_engine.begin() as conn:
        conn.execute(text("DELETE FROM commits WHERE repo_id = :repo_id"), {"repo_id": repo_id})
        conn.execute(text("DELETE FROM repos WHERE id = :id"), {"id": repo_id})
        conn.execute(text("DELETE FROM orgs WHERE id = :id"), {"id": org_id})