"""Merge the offer-letter template branch with the acceptance branch."""

from typing import Sequence, Union


revision: str = "h3i4j5k6l7m8"
down_revision: Union[str, Sequence[str], None] = ("a6c7d8e9f0b1", "g1h2i3j4k5l6")
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
