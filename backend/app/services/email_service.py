"""Email service for sending transactional emails."""
import os
import secrets
from datetime import datetime, timedelta
from typing import Optional
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


class EmailService:
    """Service for sending transactional emails."""

    def __init__(self):
        # Email configuration from environment variables
        self.smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.smtp_username = os.getenv("SMTP_USERNAME", "")
        self.smtp_password = os.getenv("SMTP_PASSWORD", "")
        self.from_email = os.getenv("FROM_EMAIL", "noreply@artemisinnovations.co.za")
        self.from_name = os.getenv("FROM_NAME", "Serelo")
        self.frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000")

    async def send_verification_email(self, to_email: str, verification_token: str, user_name: str = None) -> bool:
        """Send email verification email to user.

        Args:
            to_email: Recipient email address
            verification_token: Unique verification token
            user_name: Optional user name for personalization

        Returns:
            True if email sent successfully, False otherwise
        """
        verification_url = f"{self.frontend_url}/auth/verify-email?token={verification_token}"

        greeting = f"Hello {user_name}," if user_name else "Hello,"
        subject = "Verify your Serelo account"

        # HTML email template
        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Verify your Serelo account</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h1 style="color: #2563eb;">Welcome to Serelo!</h1>

                <p>{greeting}</p>
                <p>Thank you for creating your Serelo account. To get started, please verify your email address by clicking the button below:</p>

                <div style="text-align: center; margin: 30px 0;">
                    <a href="{verification_url}"
                       style="background-color: #2563eb; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block;">
                        Verify Email Address
                    </a>
                </div>

                <p>If the button doesn't work, you can also copy and paste this link into your browser:</p>
                <p style="word-break: break-all; color: #666;">{verification_url}</p>

                <p style="margin-top: 30px; font-size: 14px; color: #666;">
                    This verification link will expire in 1 hour for security reasons.
                </p>

                <hr style="margin: 30px 0; border: none; border-top: 1px solid #eee;">

                <p style="font-size: 12px; color: #999;">
                    If you didn't create a Serelo account, you can safely ignore this email.
                </p>
            </div>
        </body>
        </html>
        """

        # Plain text fallback
        text_body = f"""
        Welcome to Serelo!

        Thank you for creating your Serelo account. To get started, please verify your email address by visiting this link:

        {verification_url}

        This verification link will expire in 1 hour for security reasons.

        If you didn't create a Serelo account, you can safely ignore this email.
        """

        return await self._send_email(to_email, subject, text_body, html_body)

    async def send_password_reset_email(self, to_email: str, reset_token: str) -> bool:
        """Send password reset email to user.

        Args:
            to_email: Recipient email address
            reset_token: Unique password reset token

        Returns:
            True if email sent successfully, False otherwise
        """
        reset_url = f"{self.frontend_url}/auth/reset-password?token={reset_token}"

        subject = "Reset your Serelo password"

        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Reset your Serelo password</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h1 style="color: #2563eb;">Reset your password</h1>

                <p>We received a request to reset the password for your Serelo account. Click the button below to set a new password:</p>

                <div style="text-align: center; margin: 30px 0;">
                    <a href="{reset_url}"
                       style="background-color: #2563eb; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block;">
                        Reset Password
                    </a>
                </div>

                <p>If the button doesn't work, you can also copy and paste this link into your browser:</p>
                <p style="word-break: break-all; color: #666;">{reset_url}</p>

                <p style="margin-top: 30px; font-size: 14px; color: #666;">
                    This password reset link will expire in 1 hour for security reasons.
                </p>

                <hr style="margin: 30px 0; border: none; border-top: 1px solid #eee;">

                <p style="font-size: 12px; color: #999;">
                    If you didn't request a password reset, you can safely ignore this email. Your password will not be changed.
                </p>
            </div>
        </body>
        </html>
        """

        text_body = f"""
        Reset your Serelo password

        We received a request to reset the password for your Serelo account. Visit this link to set a new password:

        {reset_url}

        This password reset link will expire in 1 hour for security reasons.

        If you didn't request a password reset, you can safely ignore this email. Your password will not be changed.
        """

        return await self._send_email(to_email, subject, text_body, html_body)

    async def _send_email(self, to_email: str, subject: str, text_body: str, html_body: str) -> bool:
        """Send email using SMTP.

        Args:
            to_email: Recipient email address
            subject: Email subject
            text_body: Plain text body
            html_body: HTML body

        Returns:
            True if email sent successfully, False otherwise
        """
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = f"{self.from_name} <{self.from_email}>"
            msg['To'] = to_email

            # Add text and HTML parts
            text_part = MIMEText(text_body, 'plain', 'utf-8')
            html_part = MIMEText(html_body, 'html', 'utf-8')

            msg.attach(text_part)
            msg.attach(html_part)

            # Send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                if self.smtp_username and self.smtp_password:
                    server.login(self.smtp_username, self.smtp_password)
                server.send_message(msg)

            return True

        except Exception as e:
            # Log error in production, but don't expose details
            print(f"Email sending failed: {e}")
            return False


def generate_verification_token() -> str:
    """Generate a secure verification token."""
    return secrets.token_urlsafe(32)


def is_token_expired(expires_at: Optional[datetime]) -> bool:
    """Check if a token has expired."""
    if expires_at is None:
        return True
    return datetime.utcnow() > expires_at


# Global email service instance
email_service = EmailService()