"""Authentication configuration and startup validation."""

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app import app
from kairos.config import SMTPSettings, Settings
from tests.utils.auth import ORIGIN, SIGNING_KEY


def test_startup_rejects_login_configuration_without_a_key(smtp_settings: SMTPSettings) -> None:
    """Reject startup when an allowed login origin has no signing key."""
    settings = Settings(
        database_url="postgresql+psycopg://localhost/kairos_test",
        auth_allowed_origin=ORIGIN,
        auth_jwt_signing_key=None,
        smtp=smtp_settings,
        _env_file=None,
    )

    with (
        patch("app.Settings", return_value=settings),
        pytest.raises(RuntimeError, match="Set AUTH_JWT_SIGNING_KEY"),
        TestClient(app),
    ):
        pass


def test_settings_reject_and_redact_a_malformed_signing_key(smtp_settings: SMTPSettings) -> None:
    """Report an invalid key format without including the key in the error."""
    invalid_key = "invalid-test-key"
    with pytest.raises(ValidationError, match="64 hexadecimal characters") as raised:
        Settings(
            database_url="postgresql+psycopg://localhost/kairos_test",
            auth_jwt_signing_key=invalid_key,
            smtp=smtp_settings,
            _env_file=None,
        )

    assert invalid_key not in str(raised.value)


@pytest.mark.parametrize("partial_config", [False, True])
def test_startup_requires_smtp(
    monkeypatch: pytest.MonkeyPatch, partial_config: bool
) -> None:
    for name in ("SMTP", "SMTP__HOST", "SMTP__PORT", "SMTP__SENDER", "SMTP__USERNAME", "SMTP__PASSWORD"):
        monkeypatch.delenv(name, raising=False)
    if partial_config:
        monkeypatch.setenv("SMTP__HOST", "smtp.kairos.test")

    def load_settings() -> Settings:
        return Settings(
            _env_file=None,
            database_url="postgresql+psycopg://localhost/kairos_test",
            auth_allowed_origin=None,
            auth_jwt_signing_key=None,
        )

    with (
        patch("app.Settings", side_effect=load_settings),
        patch("app.create_database_engine") as create_engine,
        pytest.raises(ValidationError) as raised,
        TestClient(app),
    ):
        pass

    missing_fields = {issue["loc"] for issue in raised.value.errors() if issue["type"] == "missing"}
    if partial_config:
        assert missing_fields == {("smtp", "sender"), ("smtp", "username"), ("smtp", "password")}
    else:
        assert missing_fields == {("smtp",)}
    create_engine.assert_not_called()


def test_shared_smtp_can_be_configured_without_auth(smtp_settings: SMTPSettings) -> None:
    settings = Settings(
        _env_file=None,
        database_url="postgresql+psycopg://localhost/kairos_test",
        auth_allowed_origin=None,
        auth_jwt_signing_key=None,
        smtp=smtp_settings,
    )
    assert settings.smtp == smtp_settings
    assert settings.get_password_reset_delivery() is None


@pytest.mark.parametrize(
    "origin", ["http://kairos.test", "http://localhost.kairos.test", "http://192.168.1.10:8080"]
)
def test_auth_rejects_plain_http_outside_localhost(
    smtp_settings: SMTPSettings, origin: str
) -> None:
    with pytest.raises(ValidationError, match="Use an HTTPS allowed origin"):
        Settings(
            _env_file=None,
            database_url="postgresql+psycopg://localhost/kairos_test",
            auth_allowed_origin=origin,
            auth_jwt_signing_key=SIGNING_KEY,
            smtp=smtp_settings,
        )


def test_auth_allows_plain_http_on_localhost(smtp_settings: SMTPSettings) -> None:
    settings = Settings(
        _env_file=None,
        database_url="postgresql+psycopg://localhost/kairos_test",
        auth_allowed_origin="http://localhost:8080",
        auth_jwt_signing_key=SIGNING_KEY,
        smtp=smtp_settings,
    )
    delivery = settings.get_password_reset_delivery()
    assert delivery is not None
    assert delivery.reset_page_url == "http://localhost:8080/reset-password"
