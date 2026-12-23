"""SMTP message format and relay integration."""

from email import policy
from email.parser import BytesParser
from secrets import token_hex
from unittest.mock import patch

from kairos.auth.password_reset_mail import send_reset_email
from kairos.config import SMTPSettings
from tests.utils.auth import ORIGIN


def test_smtp_message_delivers_clickable_reset_link(smtp_settings: SMTPSettings) -> None:
    token = token_hex(48)
    reset_url = f"{ORIGIN}/reset-password#token={token}"
    with patch("kairos.auth.password_reset_mail.SMTP_SSL") as smtp:
        send_reset_email(smtp_settings, "recipient@example.com", reset_url)
    assert smtp.call_args.args == ("smtp.kairos.test", 465)
    relay = smtp.return_value.__enter__.return_value
    relay.login.assert_called_once_with(
        smtp_settings.username, smtp_settings.password.get_secret_value()
    )
    message = relay.send_message.call_args.args[0]
    assert message["To"] == "recipient@example.com"
    assert message["From"] == smtp_settings.sender
    # Round-trip the actual MIME payload so transfer encoding cannot break the link.
    sent = BytesParser(policy=policy.default).parsebytes(message.as_bytes(policy=policy.SMTP))
    assert reset_url in sent.get_body(preferencelist=("plain",)).get_content()
    assert (
        f'<a href="{reset_url}">Reset your Kairos password</a>'
        in sent.get_body(preferencelist=("html",)).get_content()
    )
