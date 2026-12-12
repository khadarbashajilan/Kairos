import os
from concurrent.futures import ThreadPoolExecutor
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, SQLAlchemyError

from app import app
from kairos.auth.schemas import Account


REGISTER = "/api/auth/register"


class RegistrationTests(TestCase):
    def setUp(self) -> None:
        self.enterContext(patch.dict(os.environ, {
            "DATABASE_URL": os.environ["KAIROS_TEST_DATABASE_URL"],
            "DATABASE_STATEMENT_TIMEOUT_MS": "10000",
        }))
        self.email = f"registration-{uuid4().hex}@example.com"
        self.payload = {
            "email": self.email.upper(),
            "password": "integration-test-password",
        }

    def account_count(self, email: str) -> int:
        with app.state.engine.connect() as connection:
            return connection.execute(
                text("SELECT count(*) FROM users WHERE email = :email"),
                {"email": email},
            ).scalar_one()

    def test_register_and_reject_duplicate(self) -> None:
        with TestClient(app) as client:
            try:
                with ThreadPoolExecutor(max_workers=2) as executor:
                    requests = [executor.submit(client.post, REGISTER, json=self.payload) for _ in range(2)]
                    responses = [request.result(timeout=5) for request in requests]
                created, duplicate = sorted(responses, key=lambda response: response.status_code)
                self.assertEqual(created.status_code, 201, created.text)
                self.assertEqual(duplicate.status_code, 409, duplicate.text)
                account = created.json()
                self.assertEqual(set(account), {"id", "email", "time_zone"})
                self.assertEqual(account["email"], self.email)
                self.assertEqual(account["time_zone"], "Asia/Kolkata")
                with app.state.engine.connect() as connection:
                    password_hash = connection.execute(
                        text("SELECT password_hash FROM users WHERE email = :email"),
                        {"email": self.email},
                    ).scalar_one()
                self.assertTrue(password_hash.startswith("$argon2id$"))
            finally:
                with app.state.engine.begin() as connection:
                    connection.execute(text("DELETE FROM users WHERE email = :email"), {"email": self.email})

    def test_startup_refuses_a_database_without_migrations(self) -> None:
        with (
            patch("kairos.db.MigrationContext.get_current_heads", return_value=()),
            self.assertRaisesRegex(RuntimeError, "Database schema is out of date"),
            TestClient(app),
        ):
            self.fail("The API started against an unmigrated database.")

    def test_database_statement_timeout_and_connection_recovery(self) -> None:
        with (
            patch.dict(os.environ, {"DATABASE_STATEMENT_TIMEOUT_MS": "100"}),
            TestClient(app),
        ):
            engine = app.state.engine
            with self.assertRaises(DBAPIError) as raised, engine.connect() as connection:
                connection.execute(text("SELECT pg_sleep(1)"))
            self.assertEqual(raised.exception.orig.sqlstate, "57014")

            with engine.connect() as connection:
                timeout = connection.execute(text("SHOW statement_timeout")).scalar_one()
                self.assertEqual(timeout, "100ms")
                self.assertEqual(connection.execute(text("SELECT 1")).scalar_one(), 1)

    def test_validate_email_after_lowercasing(self) -> None:
        domain = ".".join(["a" * 60, "b" * 60, uuid4().hex + "c" * 8, "com"])
        email = f"{'İ' * 40}@{domain}"
        with TestClient(app) as client:
            response = client.post(REGISTER, json={**self.payload, "email": email})
            self.assertEqual(response.status_code, 422, response.text)
            self.assertEqual(response.json()["detail"][0]["loc"], ["body", "email"])
            self.assertEqual(self.account_count(email.lower()), 0)

    def test_validate_portable_time_zone_and_redact_password(self) -> None:
        with TestClient(app) as client:
            response = client.post(REGISTER, json={
                **self.payload,
                "password": "test!",
                "time_zone": "posixrules",
            })
            self.assertEqual(response.status_code, 422, response.text)
            self.assertNotIn("test!", response.text)
            self.assertEqual(
                {issue["loc"][-1] for issue in response.json()["detail"]},
                {"password", "time_zone"},
            )

    def test_roll_back_if_account_response_validation_fails(self) -> None:
        with TestClient(app, raise_server_exceptions=False) as client:
            with patch.object(Account, "model_validate", side_effect=ValueError):
                response = client.post(REGISTER, json=self.payload)
            self.assertEqual(response.status_code, 500)
            self.assertEqual(self.account_count(self.email), 0)

    def test_hide_database_parameters_and_return_generic_error(self) -> None:
        with TestClient(app) as client:
            with self.assertRaises(SQLAlchemyError) as raised:
                with app.state.engine.connect() as connection:
                    connection.execute(text("SELECT 1 / :divisor, :secret"), {
                        "divisor": 0,
                        "secret": self.payload["password"],
                    })
            self.assertNotIn(self.payload["password"], str(raised.exception))
            with (
                patch("kairos.auth.routes.create_account", side_effect=raised.exception),
                self.assertLogs("kairos.errors", level="ERROR") as logs,
            ):
                response = client.post(REGISTER, json=self.payload)
            self.assertEqual(response.status_code, 503, response.text)
            self.assertEqual(response.json(), {"detail": "Database temporarily unavailable."})
            self.assertNotIn(self.payload["password"], " ".join(logs.output))
