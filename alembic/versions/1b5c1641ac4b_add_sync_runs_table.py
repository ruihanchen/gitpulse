"""add sync_runs table
 
Revision ID: 1b5c1641ac4b
Revises: 4e967b7fbad1
Create Date: 2021-04-24 14:09:14.831024
 
"""
from alembic import op
import sqlalchemy as sa
 
revision = '1b5c1641ac4b'
down_revision = '4e967b7fbad1'
branch_labels = None
depends_on = None
 
 
def upgrade() -> None:
    op.create_table(
        'sync_runs',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('org', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('finished_at', sa.DateTime(), nullable=True),
        sa.Column('commits_synced', sa.Integer(), nullable=True),
        sa.Column('prs_synced', sa.Integer(), nullable=True),
        sa.Column('reviews_synced', sa.Integer(), nullable=True),
        sa.Column('github_api_calls_made', sa.Integer(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )
 
 
def downgrade() -> None:
    op.drop_table('sync_runs')