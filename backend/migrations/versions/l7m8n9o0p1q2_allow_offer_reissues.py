"""Remove the legacy unique application index so offer versions can coexist."""

from typing import Sequence, Union

from alembic import op


revision: str = "l7m8n9o0p1q2"
down_revision: Union[str, Sequence[str], None] = "k6l7m8n9o0p1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index("ix_loan_offers_application_id", table_name="loan_offers")
    op.create_index("ix_loan_offers_application_id", "loan_offers", ["application_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_loan_offers_application_id", table_name="loan_offers")
    op.create_index("ix_loan_offers_application_id", "loan_offers", ["application_id"], unique=True)
