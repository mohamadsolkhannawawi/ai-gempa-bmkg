"""Send a plain-text email when SMTP is configured; otherwise print it to the log (F1.7)."""
import os
import smtplib
from email.message import EmailMessage


def public_url(path: str) -> str:
    return os.getenv("PUBLIC_BASE_URL", "http://localhost:8080").rstrip("/") + path


def send_mail(to: str, subject: str, body: str) -> bool:
    host = os.getenv("SMTP_HOST")
    if not host or not to:
        print(f"[mail] SMTP not configured; message for {to or '(no address)'}: {subject}\n{body}")
        return False
    msg = EmailMessage()
    msg["From"] = os.getenv("SMTP_FROM", "seisra@localhost")
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587")), timeout=10) as smtp:
        smtp.starttls()
        if os.getenv("SMTP_USER"):
            smtp.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD", ""))
        smtp.send_message(msg)
    return True
