"""Ensure each loan product has at most one offer-template default."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "k6l7m8n9o0p1"
down_revision: Union[str, Sequence[str], None] = "j5k6l7m8n9o0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    bind.execute(sa.text("""
        UPDATE offer_letter_template_products
        SET is_default = CASE WHEN id IN (
            SELECT MIN(id) FROM offer_letter_template_products WHERE is_default = 1 GROUP BY product_id
        ) THEN 1 ELSE 0 END
    """))


def downgrade() -> None:
    pass
