import logging
import os
import httpx

logger = logging.getLogger(__name__)


def send_email(to_address: str, subject: str, body: str) -> None:
    from app.core.config import settings

    # Try Resend API first if API key is configured
    resend_api_key = os.getenv("RESEND_API_KEY")
    if resend_api_key:
        _send_via_resend(to_address, subject, body, resend_api_key)
        return

    # Fallback to SMTP if configured (for local development)
    if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        # SMTP not configured — log to console so dev can still get the link
        logger.info("=" * 60)
        logger.info(f"[MAIL] TO: {to_address}")
        logger.info(f"[MAIL] SUBJECT: {subject}")
        logger.info(f"[MAIL] BODY:\n{body}")
        logger.info("=" * 60)
        return

    # SMTP fallback (deprecated but still supported for local dev)
    _send_via_smtp(to_address, subject, body, settings.SMTP_HOST, settings.SMTP_PORT,
                   settings.SMTP_USER, settings.SMTP_PASSWORD, settings.SMTP_FROM or settings.SMTP_USER)


def _send_via_resend(to_address: str, subject: str, body: str, api_key: str) -> None:
    """Send email via Resend HTTPS API."""
    try:
        with httpx.Client(timeout=10.0) as client:
            response = client.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "from": "onboarding@resend.dev",
                    "to": to_address,
                    "subject": subject,
                    "text": body,
                },
            )
        response.raise_for_status()
        logger.info(f"[MAIL] Sent '{subject}' to {to_address} via Resend")
    except httpx.HTTPStatusError as e:
        logger.error(f"[MAIL] Failed to send email to {to_address} via Resend (HTTP {e.response.status_code}): {e.response.text[:200]}")
    except Exception as e:
        logger.error(f"[MAIL] Failed to send email to {to_address} via Resend: {e}")


def _send_via_smtp(to_address: str, subject: str, body: str, host: str, port: int,
                   user: str, password: str, sender: str) -> None:
    """Send email via SMTP (legacy, for local development)."""
    import smtplib
    from email.mime.text import MIMEText

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to_address

    try:
        with smtplib.SMTP(host, port, timeout=10) as server:
            server.ehlo()
            server.starttls()
            server.login(user, password)
            server.sendmail(sender, [to_address], msg.as_string())
        logger.info(f"[MAIL] Sent '{subject}' to {to_address}")
    except Exception as e:
        logger.error(f"[MAIL] Failed to send email to {to_address}: {e}")


def send_verification_email(to_address: str, token: str) -> None:
    from app.core.config import settings

    link = f"{settings.BASE_URL}/api/v1/auth/verify-email?token={token}"
    subject = "Verify your email – Emergency Info System"
    body = (
        f"Hello,\n\n"
        f"Please verify your email by visiting the link below:\n\n"
        f"{link}\n\n"
        f"This link expires in 24 hours.\n\n"
        f"If you did not register, ignore this email."
    )
    send_email(to_address, subject, body)
