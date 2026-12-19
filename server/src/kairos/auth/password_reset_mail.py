"""Send password reset links over SMTP."""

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
    with SMTP_SSL(
        settings.host,
        settings.port,
        timeout=SMTP_TIMEOUT_SECONDS,
        context=create_default_context(),
    ) as smtp:
        smtp.login(settings.username, settings.password.get_secret_value())
        smtp.send_message(message)
