"""initial schema

Revision ID: 40a384376351
Revises:
Create Date: 2021-04-10 12:58:22.104857

"""
from alembic import op
import sqlalchemy as sa

revision = '40a384376351'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'orgs',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('login', sa.String(), nullable=False),
        sa.Column('synced_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'repos',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('org_id', sa.BigInteger(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('full_name', sa.String(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('default_branch', sa.String(), nullable=True),
        sa.ForeignKeyConstraint(['org_id'], ['orgs.id']),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'contributors',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('login', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'commits',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('repo_id', sa.BigInteger(), nullable=False),
        sa.Column('sha', sa.String(40), nullable=False),
        sa.Column('author_id', sa.BigInteger(), nullable=True),
        sa.Column('author_login', sa.String(), nullable=True),
        sa.Column('message', sa.Text(), nullable=True),
        sa.Column('committed_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['author_id'], ['contributors.id']),
        sa.ForeignKeyConstraint(['repo_id'], ['repos.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('repo_id', 'sha'),
    )


def downgrade() -> None:
    op.drop_table('commits')
    op.drop_table('contributors')
    op.drop_table('repos')
    op.drop_table('orgs')