"""Initial LOTLINE 23-entity schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-16 00:12:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.database import Base
import app.models  # noqa: F401

revision: str = "0001_initial"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
