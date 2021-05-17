from dotenv import load_dotenv
load_dotenv()
 
import asyncio
import os
 
import click
from gitpulse.github_client import GitHubClient
from gitpulse.ingestion import SyncPipeline
 
 
@click.group()
def cli():
    pass
 
 
@cli.command()
@click.argument("org")
def sync(org):
    client = GitHubClient(token=os.environ["GITHUB_TOKEN"])
    pipeline = SyncPipeline(client=client)
    asyncio.run(pipeline.sync_org(org))
 
 
if __name__ == "__main__":
    cli()