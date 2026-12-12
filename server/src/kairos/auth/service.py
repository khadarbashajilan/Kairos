from pwdlib import PasswordHash
from sqlalchemy import text
from sqlalchemy.engine import Engine

from kairos.auth.schemas import Account, Registration


_password_hasher = PasswordHash.recommended()
_INSERT_ACCOUNT = text("""
    INSERT INTO users (email, time_zone, password_hash)
    VALUES (:email, :time_zone, :password_hash)
    ON CONFLICT (email) DO NOTHING
    RETURNING id, email, time_zone
""")


def create_account(engine: Engine, registration: Registration) -> Account | None:
    values = {
        "email": registration.email,
        "time_zone": registration.time_zone,
        "password_hash": _password_hasher.hash(registration.password.get_secret_value()),
    }

    with engine.begin() as connection:
        account = connection.execute(_INSERT_ACCOUNT, values).mappings().one_or_none()
        if account is None:
            return None

        # Validate before committing so a failed response model rolls back the insert.
        return Account.model_validate(account)
