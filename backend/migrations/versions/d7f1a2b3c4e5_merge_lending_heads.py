"""Merge onboarding and lending migration branches."""

from typing import Sequence, Union


revision: str = "d7f1a2b3c4e5"
down_revision: Union[str, Sequence[str], None] = ("8d5e1f2a6b33", "c4e8b0a1d6f2")
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
