"""Account-scoped date plans and transactional completion changes."""

from datetime import date, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import text
from sqlalchemy.engine import Connection, Engine

from kairos.planning.schemas import DatePlan, Occurrence, Target


def workspace_date(connection: Connection, account_id: UUID, instant: datetime) -> date:
    zone = connection.execute(
        text("SELECT time_zone FROM users WHERE id = :owner"), {"owner": account_id}
    ).scalar_one()
    return instant.astimezone(ZoneInfo(zone)).date()


# One effective schedule per active routine, with completion keyed to this day.
_OCCURRENCES = """
    SELECT r.id AS routine_id, CAST(:day AS date) AS date, s.title, s.start_time,
           s.end_time, c.routine_id IS NOT NULL AS completed
    FROM routines r
    JOIN LATERAL (
        SELECT title, start_time, end_time FROM routine_schedules
        WHERE routine_id = r.id AND effective_from <= :day
        ORDER BY effective_from DESC LIMIT 1
    ) s ON true
    LEFT JOIN routine_completions c ON c.routine_id = r.id AND c.occurs_on = :day
    WHERE r.user_id = :owner AND (r.ends_on IS NULL OR r.ends_on > :day)
"""


def read_plan(engine: Engine, owner: UUID, instant: datetime, day: date | None = None) -> DatePlan:
    with engine.connect() as connection:
        # Targets and occurrences must reflect the same committed snapshot.
        connection.execution_options(isolation_level="REPEATABLE READ")
        day = day or workspace_date(connection, owner, instant)
        params = {"owner": owner, "day": day}
        targets = connection.execute(text("""
            SELECT id, title, scheduled_on, completed_at IS NOT NULL AS completed
            FROM tasks WHERE user_id = :owner AND scheduled_on = :day ORDER BY created_at, id
        """), params).mappings().all()
        occurrences = connection.execute(
            text(_OCCURRENCES + " ORDER BY s.start_time, r.id"), params
        ).mappings().all()
        return DatePlan(date=day, targets=[Target.model_validate(row) for row in targets],
                        routine_occurrences=[Occurrence.model_validate(row) for row in occurrences])
