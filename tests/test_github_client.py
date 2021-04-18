import time
from unittest.mock import AsyncMock, patch
 
import httpx
import pytest
import respx
 
from gitpulse.github_client import GitHubClient, _next_page
 
 
def test_next_page_returns_next_url():
    response = httpx.Response(
        200,
        json=[],
        headers={
            "Link": (
                '<https://api.github.com/repos?page=2>; rel="next", '
                '<https://api.github.com/repos?page=5>; rel="last"'
            ),
        },
    )
    assert _next_page(response) == "https://api.github.com/repos?page=2"
 
 
def test_next_page_returns_none_without_link_header():
    response = httpx.Response(200, json=[], headers={})
    assert _next_page(response) is None
 
 
@pytest.mark.asyncio
async def test_sleeps_when_rate_limit_exhausted():
    reset_time = int(time.time()) + 60
 
    with respx.mock:
        respx.get("https://api.github.com/test").mock(
            return_value=httpx.Response(
                200,
                json={},
                headers={
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(reset_time),
                },
            )
        )
 
        with patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            client = GitHubClient(token="fake-token")
            await client._get("https://api.github.com/test")
            await client.close()
 
    assert mock_sleep.called
    sleep_duration = mock_sleep.call_args[0][0]
    assert sleep_duration > 0