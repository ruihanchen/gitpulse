from gitpulse.analytics import (
    calculate_bus_factor,
    get_commit_counts_by_repo,
    get_contributor_stats,
)
 
 
def test_empty():
    result = calculate_bus_factor([])
    assert result["bus_factor"] == 0
 
 
def test_single_contributor():
    result = calculate_bus_factor([100])
    assert result["bus_factor"] == 1
    assert result["risk_level"] == "HIGH"
 
 
def test_one_contributor_dominates():
    result = calculate_bus_factor([90, 5, 5])
    assert result["bus_factor"] == 1
 
 
def test_two_contributors_needed():
    # 30+30 = 60% crosses 50% threshold
    result = calculate_bus_factor([30, 30, 20, 20])
    assert result["bus_factor"] == 2
    assert result["risk_level"] == "MEDIUM"
 
 
def test_threshold_at_boundary():
    # exactly 50% each — only need 1 contributor to hit threshold
    result = calculate_bus_factor([50, 50], threshold=0.5)
    assert result["bus_factor"] == 1
 
 
def test_get_contributor_stats(test_org):
    result = get_contributor_stats(test_org["org_id"])
    logins = [r["author_login"] for r in result]
    assert "alice" in logins
    assert "bob" in logins
 
 
def test_get_commit_counts_by_repo(test_org):
    result = get_commit_counts_by_repo(test_org["org_id"])
    assert test_org["repo_id"] in result
    assert sum(result[test_org["repo_id"]]) == 3