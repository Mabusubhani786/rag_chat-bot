"""Send Qivo activation mail over authenticated TLS SMTP."""

import smtplib
import ssl
from email.headerregistry import Address
from email.message import EmailMessage

from starlette.concurrency import run_in_threadpool

from app.core.config import Settings


class MailUnavailable(RuntimeError):
    """SMTP did not confirm that it accepted the message."""


def _deliver(settings: Settings, recipient: str, password: str) -> None:
    secret = "".join(settings.smtp_password.get_secret_value().split())
    if not (settings.smtp_user and secret):
        raise MailUnavailable
    message = EmailMessage()
    try:
        message["From"] = Address("Qivo", addr_spec=settings.smtp_user)
        message["To"] = Address(addr_spec=recipient)
        message["Subject"] = "Activate your Qivo account"
        message.set_content(
            f"Use this temporary password to verify your Qivo account.\n\n{password}\n\n"
            "It expires in 24 hours. Choose a new password during activation before signing in.\n"
            "If you did not request a Qivo account, you can ignore this email.\n"
        )
        context = ssl.create_default_context()
        if settings.smtp_port == 465:
            with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=8, context=context) as smtp:
                smtp.login(settings.smtp_user, secret)
                smtp.send_message(message)
        else:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=8) as smtp:
                smtp.starttls(context=context)
                smtp.login(settings.smtp_user, secret)
                smtp.send_message(message)
    except (OSError, ValueError):
        raise MailUnavailable from None


async def send_activation(settings: Settings, recipient: str, password: str) -> None:
    await run_in_threadpool(_deliver, settings, recipient, password)
