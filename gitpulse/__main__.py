from dotenv import load_dotenv
load_dotenv()
 
import asyncio
import logging
import os
import time
 
import click
from gitpulse.github_client import GitHubClient
from gitpulse.ingestion import SyncPipeline
 
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    datefmt="%H:%M:%S",
)
 
 
@click.group()
def cli():
    pass
 
 
@cli.command()
@click.argument("org")
def sync(org):
    client = GitHubClient(token=os.environ["GITHUB_TOKEN"])
    pipeline = SyncPipeline(client=client)
    start = time.time()
    asyncio.run(pipeline.sync_org(org))
    elapsed = int(time.time() - start)
    mins, secs = divmod(elapsed, 60)
    click.echo(
        f"synced {org}: {pipeline._commits_synced} commits, "
        f"{pipeline._prs_synced} PRs in {mins}m {secs}s "
        f"({client.api_calls_made} API calls)"
    )
 
 
if __name__ == "__main__":
    cli()