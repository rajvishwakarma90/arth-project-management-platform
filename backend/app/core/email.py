"""
Sends ONE email through an SMTP server.

We use `smtplib` and `email` - both are part of Python's standard library,
so no extra package is needed.

SMTP in one picture:
    our app  --(SMTP: "here is an email for X")-->  mail server  -->  inbox of X

Locally / in Docker the "mail server" is Mailpit: it accepts every email
and shows it in a web inbox instead of really delivering it.
"""

import logging
import smtplib
from email.message import EmailMessage

from app.core.config import settings

logger = logging.getLogger("app.email")


def send_email(to: str, subject: str, body: str) -> None:
    """Send a plain-text email. Raises an exception if sending fails
    (the caller decides what to do - we mark the notification 'failed')."""
    message = EmailMessage()
    message["From"] = settings.SMTP_FROM
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)

    # "with" closes the connection automatically, even if an error happens
    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=settings.SMTP_TIMEOUT_SECONDS) as server:
        if settings.SMTP_USE_TLS:
            server.starttls()  # encrypt the connection (needed by Gmail etc.)
        if settings.SMTP_USERNAME:
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        server.send_message(message)

    logger.info("Email sent to %s: %s", to, subject)
