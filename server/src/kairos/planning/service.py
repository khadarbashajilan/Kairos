"""Account-scoped date plans and transactional completion changes."""

from datetime import date, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import text
from sqlalchemy.engine import Connection, Engine

from kairos.planning.schemas import DatePlan, Occurrence, Target


class PlanItemMissing(Exception):
    """The account has no matching target or active occurrence."""


class DateReadOnly(Exception):
    """The requested item is outside its editable date range."""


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


def complete_target(engine: Engine, owner: UUID, target_id: UUID, completed: bool,
                    instant: datetime) -> Target:
    with engine.begin() as connection:
        params = {"owner": owner, "id": target_id}
        row = connection.execute(text("""
            SELECT id, title, scheduled_on, completed_at IS NOT NULL AS completed
            FROM tasks WHERE user_id = :owner AND id = :id FOR UPDATE
        """), params).mappings().one_or_none()
        if row is None:
            raise PlanItemMissing
        target = Target.model_validate(row)
        if target.scheduled_on < workspace_date(connection, owner, instant):
            raise DateReadOnly
        if target.completed != completed:
            connection.execute(text("""
                UPDATE tasks SET completed_at = CASE WHEN :completed THEN now() END,
                                 updated_at = now()
                WHERE user_id = :owner AND id = :id
            """), {**params, "completed": completed})
            target.completed = completed
        return target


def complete_occurrence(engine: Engine, owner: UUID, routine_id: UUID, day: date,
                        completed: bool, instant: datetime) -> Occurrence:
    with engine.begin() as connection:
        params = {"owner": owner, "id": routine_id, "day": day}
        # Serialize completion and schedule changes on the parent routine.
        locked = connection.execute(text("""
            SELECT id FROM routines WHERE user_id = :owner AND id = :id FOR UPDATE
        """), params).scalar_one_or_none()
        if locked is None:
            raise PlanItemMissing
        row = connection.execute(text(_OCCURRENCES + " AND r.id = :id"), params).mappings().one_or_none()
        if row is None:
            raise PlanItemMissing
        if day != workspace_date(connection, owner, instant):
            raise DateReadOnly
        occurrence = Occurrence.model_validate(row)
        if occurrence.completed == completed:
            return occurrence
        if completed:
            connection.execute(text("""
                INSERT INTO routine_completions (routine_id, occurs_on) VALUES (:id, :day)
            """), params)
        else:
            connection.execute(text("""
                DELETE FROM routine_completions WHERE routine_id = :id AND occurs_on = :day
            """), params)
        occurrence.completed = completed
        return occurrence
