"""Send password reset links and verification codes over SMTP."""

from email.message import EmailMessage
from html import escape
from smtplib import SMTP_SSL
from ssl import create_default_context

from kairos.config import SMTP_TIMEOUT_SECONDS, SMTPSettings


def send_reset_email(settings: SMTPSettings, recipient: str, reset_url: str) -> None:
    """Send plain-text and HTML reset links through the configured TLS relay."""
    message = EmailMessage()
    message["From"] = settings.sender
    message["To"] = recipient
    message["Subject"] = "Reset your Kairos password"
    instructions = (
        "This link can be used once and expires 30 minutes after your request. "
        "If you didn't request a reset, you can ignore this email."
    )
    message.set_content(f"Reset your Kairos password:\n\n{reset_url}\n\n{instructions}\n")
    message.add_alternative(
        f'<p><a href="{escape(reset_url)}">Reset your Kairos password</a></p>'
        f"<p>{instructions}</p>",
        subtype="html",
    )
    _send(settings, message)


def send_code_email(settings: SMTPSettings, recipient: str, code: str) -> None:
    """Send a plain-text verification code through the configured TLS relay."""
    message = EmailMessage()
    message["From"] = settings.sender
    message["To"] = recipient
    message["Subject"] = "Your Kairos verification code"
    message.set_content(
        f"Your Kairos verification code is {code}\n\n"
        "It expires in 10 minutes. If you didn't create an account, you can ignore this email.\n"
    )
    _send(settings, message)


def _send(settings: SMTPSettings, message: EmailMessage) -> None:
    with SMTP_SSL(
        settings.host,
        settings.port,
        timeout=SMTP_TIMEOUT_SECONDS,
        context=create_default_context(),
    ) as smtp:
        smtp.login(settings.username, settings.password.get_secret_value())
        smtp.send_message(message)
