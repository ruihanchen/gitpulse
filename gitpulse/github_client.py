import asyncio
import logging
import random
import time
from typing import AsyncIterator, Optional
 
import httpx
 
 
BASE_URL = "https://api.github.com"
 
logger = logging.getLogger(__name__)
 
 
class GitHubClient:
 
    def __init__(self, token: str):
        self._client = httpx.AsyncClient(
            headers={
                "Authorization": f"token {token}",
                "Accept": "application/vnd.github.v3+json",
            }
        )
        self._api_calls = 0
 
    @property
    def api_calls_made(self) -> int:
        return self._api_calls
 
    async def _get(self, url: str, params: dict = None) -> httpx.Response:
        self._api_calls += 1
        delay = 1
 
        for _ in range(5):
            response = await self._client.get(url, params=params)
 
            if response.status_code not in (429, 500, 502, 503):
                break
 
            # secondary rate limits aren't reflected in X-RateLimit-Remaining
            logger.warning("got %d, retrying in %.0fs", response.status_code, delay)
            await asyncio.sleep(delay + random.uniform(0, delay * 0.1))
            delay = min(delay * 2, 60)
 
        response.raise_for_status()
 
        remaining = int(response.headers.get("X-RateLimit-Remaining", 1))
        reset_at = int(response.headers.get("X-RateLimit-Reset", 0))
 
        # +10 buffer because GitHub's rate limit header can lag behind actual quota
        if remaining <= 10:
            sleep_for = max(reset_at - time.time(), 0) + 1
            logger.info("rate limit: %d remaining, sleeping %.0fs", remaining, sleep_for)
            await asyncio.sleep(sleep_for)
 
        return response
 
    async def get_repos(self, org: str) -> AsyncIterator[dict]:
        url = f"{BASE_URL}/orgs/{org}/repos"
        params = {"type": "all", "per_page": 100}
 
        while url:
            response = await self._get(url, params=params)
            for repo in response.json():
                yield repo
            url = _next_page(response)
            params = None
 
    async def get_commits(
        self, repo_full_name: str, since: Optional[str] = None
    ) -> AsyncIterator[dict]:
        url = f"{BASE_URL}/repos/{repo_full_name}/commits"
        params = {"per_page": 100}
        if since:
            params["since"] = since
 
        while url:
            response = await self._get(url, params=params)
            for commit in response.json():
                yield commit
            url = _next_page(response)
            params = None
 
    async def get_pull_requests(
        self, repo_full_name: str, state: str = "all"
    ) -> AsyncIterator[dict]:
        url = f"{BASE_URL}/repos/{repo_full_name}/pulls"
        params = {"state": state, "per_page": 100}
 
        while url:
            response = await self._get(url, params=params)
            for pr in response.json():
                yield pr
            url = _next_page(response)
            params = None
 
    async def get_reviews(
        self, repo_full_name: str, pr_number: int
    ) -> AsyncIterator[dict]:
        url = f"{BASE_URL}/repos/{repo_full_name}/pulls/{pr_number}/reviews"
        params = {"per_page": 100}
 
        while url:
            response = await self._get(url, params=params)
            for review in response.json():
                yield review
            url = _next_page(response)
            params = None
 
    async def close(self):
        await self._client.aclose()
 
 
def _next_page(response: httpx.Response) -> Optional[str]:
    # Link header format: <url>; rel="next", <url>; rel="last"
    link = response.headers.get("Link", "")
    for part in link.split(","):
        if 'rel="next"' in part:
            return part.split(";")[0].strip().strip("<>")
    return None