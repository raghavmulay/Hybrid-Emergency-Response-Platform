"""
Tests for email sending functionality using Resend API and SMTP fallback.
"""
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from app.main import app
from app.db.init_db import get_db
from app.db.models import User, Base
from app.core.security import create_email_verification_token
from app.core.config import settings
from sqlalchemy.pool import StaticPool
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
Base.metadata.create_all(bind=engine)
client = TestClient(app)


class TestMailResendIntegration:
    """Tests for Resend API email sending."""

    def test_send_email_via_resend_success(self, monkeypatch):
        """Test successful email sending via Resend API."""
        monkeypatch.setenv("RESEND_API_KEY", "re_123456789_mock")
        
        from app.core import mail
        original_send = mail._send_via_resend
        
        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.status_code = 200
        
        with patch('httpx.Client.post', return_value=mock_response) as mock_post:
            mail.send_email("test@example.com", "Test Subject", "Test Body")
            
            mock_post.assert_called_once()
            call_args = mock_post.call_args
            assert call_args[1]["json"]["to"] == "test@example.com"
            assert call_args[1]["json"]["subject"] == "Test Subject"
            assert call_args[1]["json"]["from"] == "onboarding@resend.dev"

    def test_send_email_via_resend_failure_logs_error(self, monkeypatch, caplog):
        """Test that Resend API failure is logged but doesn't crash."""
        monkeypatch.setenv("RESEND_API_KEY", "re_123456789_mock")
        
        from app.core import mail
        
        with patch('httpx.Client.post') as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 401
            mock_response.text = "Unauthorized"
            mock_response.raise_for_status.side_effect = Exception("401 Unauthorized")
            mock_post.return_value = mock_response
            
            mail.send_email("test@example.com", "Test", "Body")
            
            assert "Failed to send email" in caplog.text

    def test_resend_takes_precedence_over_smtp(self, monkeypatch):
        """Test that Resend is used when API key is set, even if SMTP is configured."""
        monkeypatch.setenv("RESEND_API_KEY", "re_123456789_mock")
        monkeypatch.setenv("SMTP_HOST", "smtp.gmail.com")
        monkeypatch.setenv("SMTP_USER", "test@gmail.com")
        monkeypatch.setenv("SMTP_PASSWORD", "password")
        
        from app.core import mail
        
        with patch('httpx.Client.post') as mock_http:
            mock_response = MagicMock()
            mock_response.raise_for_status = MagicMock()
            mock_http.return_value = mock_response
            
            mail.send_email("test@example.com", "Test", "Body")
            
            # Should call Resend, not SMTP
            mock_http.assert_called_once()
            assert "smtplib" not in str(mock_http.call_args)

    def test_smtp_fallback_when_no_resend_key(self, monkeypatch):
        """Test that SMTP is used when Resend API key is not set."""
        monkeypatch.delenv("RESEND_API_KEY", raising=False)
        monkeypatch.setenv("SMTP_HOST", "smtp.gmail.com")
        monkeypatch.setenv("SMTP_USER", "test@gmail.com")
        monkeypatch.setenv("SMTP_PASSWORD", "password")
        monkeypatch.setenv("SMTP_FROM", "test@gmail.com")
        
        from app.core import mail
        
        with patch('smtplib.SMTP') as mock_smtp:
            mock_server = MagicMock()
            mock_smtp.return_value.__enter__.return_value = mock_server
            
            mail.send_email("test@example.com", "Test", "Body")
            
            mock_smtp.assert_called_once()


class TestRegistrationWithMail:
    """Integration tests for registration with email verification."""

    def test_registration_triggers_verification_email(self, monkeypatch):
        """Test that registration triggers email sending (via mock)."""
        monkeypatch.setenv("RESEND_API_KEY", "re_123456789_mock")
        
        with patch('app.core.mail.send_email') as mock_send:
            mock_send.return_value = None
            r = client.post("/api/v1/auth/register", json={
                "email": "newuser@test.com",
                "password": "testpass123"
            })
            assert r.status_code == 201
            mock_send.assert_called_once()

    def test_registration_without_resend_key_logs_to_console(self, monkeypatch, caplog):
        """Test that registration logs to console when no email config."""
        monkeypatch.delenv("RESEND_API_KEY", raising=False)
        monkeypatch.delenv("SMTP_USER", raising=False)
        monkeypatch.delenv("SMTP_PASSWORD", raising=False)
        
        r = client.post("/api/v1/auth/register", json={
            "email": "newuser2@test.com",
            "password": "testpass123"
        })
        assert r.status_code == 201
        # Should log the email content to console
        assert "[MAIL]" in caplog.text or "TO:" in caplog.text
