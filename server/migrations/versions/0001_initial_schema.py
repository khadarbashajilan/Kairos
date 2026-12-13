"""Create the initial Kairos workspace schema."""

import sqlalchemy as sa
from alembic import op


revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create users, notes, tasks, and routine tables with their constraints."""
    op.create_table(
        "users",
        sa.Column(
            "id",
            sa.Uuid(),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("email", sa.Text(), nullable=False, unique=True),
        sa.Column("time_zone", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "email <> '' AND email = lower(btrim(email))",
            name="users_email_normalized",
        ),
        sa.CheckConstraint(
            "time_zone ~ '[^[:space:]]'",
            name="users_time_zone_nonblank",
        ),
    )

    op.create_table(
        "notes",
        sa.Column(
            "id",
            sa.Uuid(),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "user_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False, server_default=""),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint("title ~ '[^[:space:]]'", name="notes_title_nonblank"),
        sa.CheckConstraint("char_length(body) <= 2000", name="notes_body_length"),
    )
    op.create_index("notes_user_id_idx", "notes", ["user_id"])

    op.create_table(
        "tasks",
        sa.Column(
            "id",
            sa.Uuid(),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "user_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("scheduled_on", sa.Date(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint("title ~ '[^[:space:]]'", name="tasks_title_nonblank"),
    )
    op.create_index("tasks_user_id_scheduled_on_idx", "tasks", ["user_id", "scheduled_on"])

    op.create_table(
        "routines",
        sa.Column(
            "id",
            sa.Uuid(),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "user_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        # The routine stops appearing on this date.
        sa.Column("ends_on", sa.Date()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("routines_user_id_idx", "routines", ["user_id"])

    # The earliest schedule starts the routine. Later rows take effect on their dates.
    op.create_table(
        "routine_schedules",
        sa.Column(
            "routine_id",
            sa.Uuid(),
            sa.ForeignKey("routines.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("effective_from", sa.Date(), primary_key=True),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.CheckConstraint(
            "title ~ '[^[:space:]]'",
            name="routine_schedules_title_nonblank",
        ),
        sa.CheckConstraint(
            "start_time < end_time AND end_time < TIME '24:00'",
            name="routine_schedules_same_day_time_range",
        ),
    )

    # A scheduled occurrence is open when there is no completion row for its date.
    op.create_table(
        "routine_completions",
        sa.Column(
            "routine_id",
            sa.Uuid(),
            sa.ForeignKey("routines.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("occurs_on", sa.Date(), primary_key=True),
        sa.Column(
            "completed_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )


def downgrade() -> None:
    """Drop the initial tables in foreign-key dependency order."""
    op.drop_table("routine_completions")
    op.drop_table("routine_schedules")
    op.drop_table("routines")
    op.drop_table("tasks")
    op.drop_table("notes")
    op.drop_table("users")
