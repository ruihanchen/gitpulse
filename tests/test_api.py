from fastapi.testclient import TestClient
 
from gitpulse.api import app
 
client = TestClient(app)
 
 
def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
 
 
def test_contributors_404_for_unsynced_org():
    response = client.get("/api/v1/orgs/org-that-does-not-exist/contributors")
    assert response.status_code == 404
 
 
def test_bus_factor_404_for_unsynced_org():
    response = client.get("/api/v1/orgs/org-that-does-not-exist/bus-factor")
    assert response.status_code == 404
 
 
def test_contributors_returns_data(test_org):
    response = client.get(f"/api/v1/orgs/{test_org['org_login']}/contributors")
    assert response.status_code == 200
    data = response.json()
    assert len(data) > 0
    assert "author_login" in data[0]
    assert "commit_count" in data[0]
 
 
def test_pr_metrics_returns_empty_when_no_prs(test_org):
    response = client.get(f"/api/v1/orgs/{test_org['org_login']}/pr-metrics")
    assert response.status_code == 200
    assert response.json() == {}