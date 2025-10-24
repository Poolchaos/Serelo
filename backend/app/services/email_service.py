# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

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


    async def send_cancellation_confirmation_email(
        self,
        to_email: str,
        user_name: str,
        cancelled_posts_count: int,
        disconnected_accounts: list,
        downgrade_date: datetime
    ) -> bool:
        """Send cancellation confirmation email after subscription downgrade is enforced.

        Args:
            to_email: Recipient email address
            user_name: User's name
            cancelled_posts_count: Number of scheduled posts that were cancelled
            disconnected_accounts: List of social accounts that were disconnected
            downgrade_date: Date when the downgrade was enforced

        Returns:
            True if email sent successfully, False otherwise
        """
        subject = "Your Serelo Subscription Has Been Downgraded"

        # Format accounts list
        accounts_html = ""
        if disconnected_accounts:
            accounts_html = "<ul style='margin: 10px 0; padding-left: 20px;'>"
            for account in disconnected_accounts:
                platform = account.get("platform", "Unknown").capitalize()
                account_name = account.get("account_name", "Unknown")
                accounts_html += f"<li>{platform}: {account_name}</li>"
            accounts_html += "</ul>"
        else:
            accounts_html = "<p>No social accounts were connected.</p>"

        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Subscription Downgraded</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h1 style="color: #dc2626;">Subscription Downgraded to Free Plan</h1>

                <p>Hello {user_name},</p>

                <p>Your Serelo subscription has been downgraded to the Free plan as of {downgrade_date.strftime('%B %d, %Y')}.</p>

                <div style="background-color: #fef2f2; border-left: 4px solid #dc2626; padding: 15px; margin: 20px 0;">
                    <h3 style="margin-top: 0; color: #dc2626;">What Changed:</h3>
                    <ul style="margin: 10px 0;">
                        <li><strong>{cancelled_posts_count}</strong> scheduled posts were cancelled</li>
                        <li><strong>{len(disconnected_accounts)}</strong> social media accounts were disconnected</li>
                        <li>Your account has been limited to Free plan features</li>
                    </ul>
                </div>

                <h3>Disconnected Social Accounts:</h3>
                {accounts_html}

                <h3>Free Plan Limits:</h3>
                <ul style="margin: 10px 0; padding-left: 20px;">
                    <li>50 posts per month</li>
                    <li>Up to 3 connected social accounts</li>
                    <li>Basic AI features only</li>
                    <li>No bulk generation</li>
                </ul>

                <div style="background-color: #eff6ff; border-left: 4px solid #2563eb; padding: 15px; margin: 20px 0;">
                    <h3 style="margin-top: 0; color: #2563eb;">Want Your Features Back?</h3>
                    <p style="margin-bottom: 15px;">Reactivate your subscription anytime to regain access to:</p>
                    <ul style="margin: 10px 0;">
                        <li>Unlimited post generation</li>
                        <li>More connected social accounts</li>
                        <li>Advanced AI features</li>
                        <li>Bulk generation with CSV uploads</li>
                        <li>Priority support</li>
                    </ul>
                    <a href="{self.frontend_url}/billing" style="display: inline-block; background-color: #2563eb; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; margin-top: 10px;">Reactivate Subscription</a>
                </div>

                <p style="margin-top: 30px; color: #666; font-size: 14px;">
                    If you have any questions, please don't hesitate to contact our support team.
                </p>

                <p style="color: #666; font-size: 14px;">
                    Best regards,<br>
                    The Serelo Team
                </p>
            </div>
        </body>
        </html>
        """

        text_body = f"""
        Subscription Downgraded to Free Plan

        Hello {user_name},

        Your Serelo subscription has been downgraded to the Free plan as of {downgrade_date.strftime('%B %d, %Y')}.

        What Changed:
        - {cancelled_posts_count} scheduled posts were cancelled
        - {len(disconnected_accounts)} social media accounts were disconnected
        - Your account has been limited to Free plan features

        Free Plan Limits:
        - 50 posts per month
        - Up to 3 connected social accounts
        - Basic AI features only
        - No bulk generation

        Want Your Features Back?
        Reactivate your subscription anytime at: {self.frontend_url}/billing

        If you have any questions, please contact our support team.

        Best regards,
        The Serelo Team
        """

        return await self._send_email(to_email, subject, text_body, html_body)

    async def send_downgrade_confirmation_email(
        self,
        to_email: str,
        user_name: str,
        old_plan: str,
        new_plan: str,
        downgrade_date: datetime,
        cancelled_posts_count: int,
        disconnected_accounts_count: int
    ) -> bool:
        """Send confirmation email after plan downgrade (e.g., Pro to Starter).

        Args:
            to_email: Recipient email address
            user_name: User's name
            old_plan: Previous plan name
            new_plan: New plan name
            downgrade_date: Date when the downgrade was enforced
            cancelled_posts_count: Number of scheduled posts that were cancelled
            disconnected_accounts_count: Number of social accounts disconnected

        Returns:
            True if email sent successfully, False otherwise
        """
        subject = f"Your Serelo Subscription Has Been Downgraded to {new_plan.title()}"

        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Plan Downgraded</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h1 style="color: #f59e0b;">Plan Downgraded to {new_plan.title()}</h1>

                <p>Hello {user_name},</p>

                <p>Your Serelo subscription has been downgraded from <strong>{old_plan.title()}</strong> to <strong>{new_plan.title()}</strong> as of {downgrade_date.strftime('%B %d, %Y')}.</p>

                <div style="background-color: #fef3c7; border-left: 4px solid #f59e0b; padding: 15px; margin: 20px 0;">
                    <h3 style="margin-top: 0; color: #f59e0b;">What Changed:</h3>
                    <ul style="margin: 10px 0;">
                        <li><strong>{cancelled_posts_count}</strong> scheduled posts were cancelled (beyond your billing period)</li>
                        <li><strong>{disconnected_accounts_count}</strong> social media accounts were disconnected (exceeded plan limit)</li>
                        <li>Your account features are now limited to the {new_plan.title()} plan</li>
                    </ul>
                </div>

                <h3>{new_plan.title()} Plan Features:</h3>
                <ul style="margin: 10px 0; padding-left: 20px;">
                    {"<li>200 posts per month</li><li>Up to 5 connected social accounts</li>" if new_plan.lower() == "starter" else "<li>50 posts per month</li><li>Up to 3 connected social accounts</li>"}
                    <li>AI-powered content generation</li>
                    <li>Schedule and publish posts</li>
                </ul>

                <div style="background-color: #eff6ff; border-left: 4px solid #2563eb; padding: 15px; margin: 20px 0;">
                    <h3 style="margin-top: 0; color: #2563eb;">Want to Upgrade Again?</h3>
                    <p style="margin-bottom: 15px;">You can upgrade back to your previous plan anytime to regain access to:</p>
                    <ul style="margin: 10px 0;">
                        <li>Higher post limits</li>
                        <li>More connected social accounts</li>
                        <li>Advanced AI features</li>
                        <li>Bulk generation with CSV uploads</li>
                        <li>Priority support</li>
                    </ul>
                    <a href="{self.frontend_url}/billing" style="display: inline-block; background-color: #2563eb; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; margin-top: 10px;">Upgrade Your Plan</a>
                </div>

                <p style="margin-top: 30px; color: #666; font-size: 14px;">
                    If you have any questions, please don't hesitate to contact our support team.
                </p>

                <p style="color: #666; font-size: 14px;">
                    Best regards,<br>
                    The Serelo Team
                </p>
            </div>
        </body>
        </html>
        """

        text_body = f"""
        Plan Downgraded to {new_plan.title()}

        Hello {user_name},

        Your Serelo subscription has been downgraded from {old_plan.title()} to {new_plan.title()} as of {downgrade_date.strftime('%B %d, %Y')}.

        What Changed:
        - {cancelled_posts_count} scheduled posts were cancelled
        - {disconnected_accounts_count} social media accounts were disconnected
        - Your account features are now limited to the {new_plan.title()} plan

        Want to Upgrade Again?
        You can upgrade back to your previous plan anytime at: {self.frontend_url}/billing

        If you have any questions, please contact our support team.

        Best regards,
        The Serelo Team
        """

        return await self._send_email(to_email, subject, text_body, html_body)


    async def send_downgrade_warning_email(
        self,
        to_email: str,
        user_name: str,
        days_remaining: int,
        downgrade_date: datetime,
        current_plan: str,
        connected_accounts: list,
        scheduled_posts_count: int
    ) -> bool:
        """Send warning email about upcoming subscription downgrade.

        Args:
            to_email: Recipient email address
            user_name: User's name
            days_remaining: Days until downgrade (7, 3, or 1)
            downgrade_date: Date when downgrade will occur
            current_plan: Current subscription plan
            connected_accounts: List of connected social accounts
            scheduled_posts_count: Number of scheduled posts that will be cancelled

        Returns:
            True if email sent successfully, False otherwise
        """
        # Adjust urgency based on days remaining
        urgency_color = "#dc2626" if days_remaining == 1 else "#f59e0b" if days_remaining == 3 else "#2563eb"
        urgency_bg = "#fef2f2" if days_remaining == 1 else "#fef3c7" if days_remaining == 3 else "#eff6ff"

        days_text = "1 day" if days_remaining == 1 else f"{days_remaining} days"
        subject = f"⚠️ Your Serelo Subscription Ends in {days_text}"

        # Format accounts list
        accounts_html = ""
        if connected_accounts:
            accounts_html = "<ul style='margin: 10px 0; padding-left: 20px;'>"
            for account in connected_accounts[:5]:  # Show first 5
                platform = account.get("platform", "Unknown").capitalize()
                account_name = account.get("account_name", "Unknown")
                accounts_html += f"<li>{platform}: {account_name}</li>"
            if len(connected_accounts) > 5:
                accounts_html += f"<li><em>...and {len(connected_accounts) - 5} more</em></li>"
            accounts_html += "</ul>"

        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Subscription Ending Soon</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h1 style="color: {urgency_color};">⚠️ Your Subscription Ends in {days_text}</h1>

                <p>Hello {user_name},</p>

                <p>This is a reminder that your <strong>{current_plan.upper()}</strong> subscription will end on <strong>{downgrade_date.strftime('%B %d, %Y')}</strong>.</p>

                <div style="background-color: {urgency_bg}; border-left: 4px solid {urgency_color}; padding: 15px; margin: 20px 0;">
                    <h3 style="margin-top: 0; color: {urgency_color};">What Will Happen:</h3>
                    <ul style="margin: 10px 0;">
                        <li><strong>{scheduled_posts_count}</strong> scheduled posts will be cancelled</li>
                        <li><strong>{len(connected_accounts)}</strong> social media accounts will be disconnected</li>
                        <li>Your account will be downgraded to the Free plan</li>
                    </ul>
                </div>

                <h3>Social Accounts That Will Be Disconnected:</h3>
                {accounts_html}

                <h3>Features You'll Lose:</h3>
                <ul style="margin: 10px 0; padding-left: 20px;">
                    <li>Bulk generation (CSV uploads)</li>
                    <li>Advanced AI features</li>
                    <li>Higher post limits</li>
                    <li>Priority support</li>
                </ul>

                <div style="background-color: #dcfce7; border-left: 4px solid #16a34a; padding: 15px; margin: 20px 0;">
                    <h3 style="margin-top: 0; color: #16a34a;">Keep Your Access - Reactivate Now!</h3>
                    <p style="margin-bottom: 15px;">Reactivate your subscription to maintain uninterrupted access to all features.</p>
                    <a href="{self.frontend_url}/billing" style="display: inline-block; background-color: #16a34a; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; margin-top: 10px; font-weight: bold;">Reactivate Subscription</a>
                </div>

                <p style="margin-top: 30px; color: #666; font-size: 14px;">
                    If you intended to cancel, you can safely ignore this email. Your account will automatically downgrade to the Free plan on {downgrade_date.strftime('%B %d, %Y')}.
                </p>

                <p style="color: #666; font-size: 14px;">
                    Best regards,<br>
                    The Serelo Team
                </p>
            </div>
        </body>
        </html>
        """

        text_body = f"""
        ⚠️ Your Subscription Ends in {days_text}

        Hello {user_name},

        This is a reminder that your {current_plan.upper()} subscription will end on {downgrade_date.strftime('%B %d, %Y')}.

        What Will Happen:
        - {scheduled_posts_count} scheduled posts will be cancelled
        - {len(connected_accounts)} social media accounts will be disconnected
        - Your account will be downgraded to the Free plan

        Keep Your Access - Reactivate Now!
        Visit: {self.frontend_url}/billing

        If you intended to cancel, you can safely ignore this email.

        Best regards,
        The Serelo Team
        """

        return await self._send_email(to_email, subject, text_body, html_body)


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