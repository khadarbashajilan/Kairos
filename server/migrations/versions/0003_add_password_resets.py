"""Store one outstanding password reset per account."""

import sqlalchemy as sa
from alembic import op


revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Store the token and expiry for each outstanding reset."""
    op.create_table(
        "password_resets",
        sa.Column(
            "user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column("nonce", sa.Uuid(), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("password_resets_expires_at_idx", "password_resets", ["expires_at"])


def downgrade() -> None:
    """Remove outstanding password resets."""
    op.drop_table("password_resets")
