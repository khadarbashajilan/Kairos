"""Store one outstanding password reset per account."""

import sqlalchemy as sa
from alembic import op


revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create the reset queue and indexes for delivery and expiry checks."""
    op.create_table(
        "password_resets",
        sa.Column(
            "user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column("nonce", sa.Uuid(), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("delivery_pending", sa.Boolean(), nullable=False),
        sa.Column("delivery_lease_until", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        "password_resets_pending_delivery_idx",
        "password_resets",
        ["expires_at", "user_id"],
        postgresql_where=sa.text("delivery_pending"),
    )
    op.create_index("password_resets_expires_at_idx", "password_resets", ["expires_at"])


def downgrade() -> None:
    """Remove the reset queue and its outstanding requests."""
    op.drop_table("password_resets")
