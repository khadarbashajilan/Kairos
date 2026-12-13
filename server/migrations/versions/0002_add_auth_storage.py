"""Add password hash and session storage for authentication."""

import sqlalchemy as sa
from alembic import op


revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add password hashes to users and create the indexed session table."""
    op.add_column("users", sa.Column("password_hash", sa.Text(), nullable=True))
    op.create_table(
        "auth_sessions",
        sa.Column("token_hash", sa.LargeBinary(32), primary_key=True),
        sa.Column(
            "user_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("auth_sessions_user_id_idx", "auth_sessions", ["user_id"])
    op.create_index("auth_sessions_expires_at_idx", "auth_sessions", ["expires_at"])


def downgrade() -> None:
    """Remove the session table and user password hashes."""
    op.drop_table("auth_sessions")
    op.drop_column("users", "password_hash")
