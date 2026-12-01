"""orchestration runs can pause between steps

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-01 14:00:00.000000

"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '0010'
down_revision: Union[str, Sequence[str], None] = '0009'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

OLD = ("planned", "running", "completed", "failed", "cancelled")
NEW = ("planned", "running", "paused", "completed", "failed", "cancelled")
NAME = "status_valid"  # the metadata naming convention adds the ck_<table>_ prefix


def _in(values: tuple[str, ...]) -> str:
    return f"status IN ({', '.join(repr(v) for v in values)})"


def upgrade() -> None:
    op.drop_constraint(NAME, "orchestration_runs", type_="check")
    op.create_check_constraint(NAME, "orchestration_runs", _in(NEW))


def downgrade() -> None:
    op.execute("UPDATE orchestration_runs SET status = 'running' WHERE status = 'paused'")
    op.drop_constraint(NAME, "orchestration_runs", type_="check")
    op.create_check_constraint(NAME, "orchestration_runs", _in(OLD))
