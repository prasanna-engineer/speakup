"""
email.py — Sending emails (for now: password reset links).

In development (EMAIL_BACKEND=console) we don't send anything: the email is
printed in the backend terminal, so you can copy the link from there.
When we deploy to AWS, a "ses" backend will send real emails with Amazon SES.
The rest of the app only calls send_email(), so nothing else will need to change.
"""

import logging

from app.config import settings

log = logging.getLogger("speakup.email")


def send_email(to: str, subject: str, body: str) -> None:
    if settings.email_backend == "console":
        # print() so it shows up clearly in the uvicorn terminal
        print(f"\n===== EMAIL (not really sent) =====\nTo: {to}\nSubject: {subject}\n\n{body}\n===================================\n", flush=True)
        return
    # Any other value is a setup mistake: say so loudly instead of silently dropping emails.
    log.error("Unknown EMAIL_BACKEND %r; email to %s was NOT sent", settings.email_backend, to)
