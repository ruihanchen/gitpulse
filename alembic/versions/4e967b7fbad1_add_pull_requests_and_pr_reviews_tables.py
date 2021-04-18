"""add pull_requests and pr_reviews tables
 
Revision ID: 4e967b7fbad1
Revises: 40a384376351
Create Date: 2021-04-17 21:29:15.482931
 
"""
from alembic import op
import sqlalchemy as sa
 
revision = '4e967b7fbad1'
down_revision = '40a384376351'
branch_labels = None
depends_on = None
 
 
def upgrade() -> None:
    op.create_table(
        'pull_requests',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('repo_id', sa.BigInteger(), nullable=False),
        sa.Column('number', sa.Integer(), nullable=False),
        sa.Column('title', sa.Text(), nullable=True),
        sa.Column('state', sa.String(), nullable=True),
        sa.Column('author_id', sa.BigInteger(), nullable=True),
        sa.Column('author_login', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('closed_at', sa.DateTime(), nullable=True),
        sa.Column('merged_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['author_id'], ['contributors.id']),
        sa.ForeignKeyConstraint(['repo_id'], ['repos.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('repo_id', 'number'),
    )
    op.create_table(
        'pr_reviews',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('pull_request_id', sa.BigInteger(), nullable=False),
        sa.Column('reviewer_id', sa.BigInteger(), nullable=True),
        sa.Column('reviewer_login', sa.String(), nullable=True),
        sa.Column('state', sa.String(), nullable=True),
        sa.Column('submitted_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['pull_request_id'], ['pull_requests.id']),
        sa.ForeignKeyConstraint(['reviewer_id'], ['contributors.id']),
        sa.PrimaryKeyConstraint('id'),
    )
 
 
def downgrade() -> None:
    op.drop_table('pr_reviews')
    op.drop_table('pull_requests')