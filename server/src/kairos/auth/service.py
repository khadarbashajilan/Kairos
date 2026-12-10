from pwdlib import PasswordHash
from sqlalchemy import text
from sqlalchemy.engine import Engine

from kairos.auth.schemas import Account, Registration


password_hash = PasswordHash.recommended()


def create_account(engine: Engine, registration: Registration) -> Account | None:
    values = {
        "email": registration.email,
        "time_zone": registration.time_zone,
        "password_hash": password_hash.hash(registration.password.get_secret_value()),
    }

    with engine.begin() as connection:
        account = connection.execute(
            text("""
                INSERT INTO users (email, time_zone, password_hash)
                VALUES (:email, :time_zone, :password_hash)
                ON CONFLICT (email) DO NOTHING
                RETURNING id, email, time_zone
            """),
            values,
        ).mappings().one_or_none()
        return Account.model_validate(account) if account is not None else None
