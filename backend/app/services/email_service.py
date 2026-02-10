# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Email service for sending transactional emails."""
import logging
import os
import secrets
from datetime import datetime, timedelta
from typing import Optional
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

logger = logging.getLogger(__name__)


class EmailService:
    """Service for sending transactional emails."""

    def __init__(self):
        # Email configuration from environment variables
        self.smtp_server = os.getenv("SMTP_HOST", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.smtp_username = os.getenv("SMTP_USERNAME", "")
        self.smtp_password = os.getenv("SMTP_PASSWORD", "")
        self.smtp_use_ssl = os.getenv("SMTP_USE_SSL", "False").lower() == "true"
        self.from_email = os.getenv("EMAIL_FROM", "noreply@artemisinnovations.co.za")
        self.from_name = os.getenv("EMAIL_FROM_NAME", "Serelo")
        self.frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000")

        # Debug logging
        logger.debug(f"Email Service Config: host={self.smtp_server}, port={self.smtp_port}, use_ssl={self.smtp_use_ssl}, from={self.from_email}")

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

    async def send_email_change_notification(
        self,
        old_email: str,
        new_email: str,
        user_name: str = None,
        change_timestamp: datetime = None
    ) -> bool:
        """Send notification to old email address when email is changed.

        Args:
            old_email: Previous email address (notification recipient)
            new_email: New email address
            user_name: Optional user name for personalization
            change_timestamp: When the change occurred (defaults to now)

        Returns:
            True if email sent successfully, False otherwise
        """
        if change_timestamp is None:
            change_timestamp = datetime.utcnow()

        # Mask the new email for security (show first 2 chars and domain)
        email_parts = new_email.split('@')
        if len(email_parts[0]) > 2:
            masked_new_email = f"{email_parts[0][:2]}***@{email_parts[1]}"
        else:
            masked_new_email = f"***@{email_parts[1]}"

        greeting = f"Hello {user_name}," if user_name else "Hello,"
        subject = "Your Serelo account email has been changed"
        formatted_time = change_timestamp.strftime("%B %d, %Y at %H:%M UTC")

        # Create security/help URL
        help_url = f"{self.frontend_url}/settings/profile"
        password_change_url = f"{self.frontend_url}/auth/forgot-password"

        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Email Address Changed</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h1 style="color: #dc2626;">Email Address Changed</h1>

                <p>{greeting}</p>
                <p>This is a security notification to inform you that the email address for your Serelo account has been changed.</p>

                <div style="background-color: #fef2f2; border-left: 4px solid #dc2626; padding: 15px; margin: 20px 0;">
                    <p style="margin: 0;"><strong>Change Details:</strong></p>
                    <p style="margin: 10px 0 0 0;"><strong>Previous Email:</strong> {old_email}</p>
                    <p style="margin: 10px 0 0 0;"><strong>New Email:</strong> {masked_new_email}</p>
                    <p style="margin: 10px 0 0 0;"><strong>Date:</strong> {formatted_time}</p>
                </div>

                <div style="background-color: #fff3cd; border-left: 4px solid #ffc107; padding: 15px; margin: 20px 0;">
                    <p style="margin: 0; color: #856404;">
                        <strong>⚠️ Didn't make this change?</strong>
                    </p>
                    <p style="margin: 10px 0 0 0; color: #856404;">
                        If you did not authorize this email change, your account may be compromised. Take action immediately:
                    </p>
                </div>

                <ol style="margin: 20px 0; padding-left: 20px; line-height: 1.8;">
                    <li><strong>Change your password immediately</strong> to secure your account</li>
                    <li><strong>Review your account activity</strong> for any suspicious changes</li>
                    <li><strong>Contact our support team</strong> if you need assistance</li>
                </ol>

                <div style="text-align: center; margin: 30px 0;">
                    <a href="{password_change_url}"
                       style="background-color: #dc2626; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block; margin-right: 10px;">
                        Change Password Now
                    </a>
                    <a href="{help_url}"
                       style="background-color: #2563eb; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block;">
                        View Account Settings
                    </a>
                </div>

                <p style="margin-top: 30px; font-size: 14px; color: #666;">
                    <strong>Note:</strong> The new email address must be verified before it becomes fully active.
                    If this was you, please check your new email inbox for the verification link.
                </p>

                <hr style="margin: 30px 0; border: none; border-top: 1px solid #eee;">

                <p style="font-size: 12px; color: #999;">
                    This is an automated security notification. You're receiving this because the email address
                    associated with your Serelo account was changed. If you made this change, no action is needed.
                </p>
            </div>
        </body>
        </html>
        """

        text_body = f"""
        Email Address Changed - Serelo Security Notification

        {greeting if user_name else "Hello,"}

        This is a security notification to inform you that the email address for your Serelo account has been changed.

        Change Details:
        - Previous Email: {old_email}
        - New Email: {masked_new_email}
        - Date: {formatted_time}

        ⚠️ DIDN'T MAKE THIS CHANGE?

        If you did not authorize this email change, your account may be compromised. Take action immediately:

        1. Change your password immediately to secure your account
        2. Review your account activity for any suspicious changes
        3. Contact our support team if you need assistance

        Change Password: {password_change_url}
        View Account Settings: {help_url}

        Note: The new email address must be verified before it becomes fully active.

        ---
        This is an automated security notification. If you made this change, no action is needed.
        """

        return await self._send_email(old_email, subject, text_body, html_body)

    async def send_organization_invitation(
        self,
        to_email: str,
        organization_name: str,
        inviter_name: str,
        role: str,
        invitation_token: str
    ) -> bool:
        """Send organization invitation email.

        Args:
            to_email: Recipient email address
            organization_name: Name of the organization
            inviter_name: Name of person sending invitation
            role: Role being offered (owner, editor, writer)
            invitation_token: Unique invitation token

        Returns:
            True if email sent successfully, False otherwise
        """
        invitation_url = f"{self.frontend_url}/organizations/accept-invitation?token={invitation_token}"

        subject = f"You've been invited to join {organization_name} on Serelo"

        # Capitalize role for display
        role_display = role.capitalize()

        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Organization Invitation</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h1 style="color: #2563eb;">You've been invited!</h1>

                <p>Hello,</p>
                <p><strong>{inviter_name}</strong> has invited you to join <strong>{organization_name}</strong> on Serelo.</p>

                <div style="background-color: #f3f4f6; padding: 15px; border-radius: 6px; margin: 20px 0;">
                    <p style="margin: 0;"><strong>Organization:</strong> {organization_name}</p>
                    <p style="margin: 10px 0 0 0;"><strong>Role:</strong> {role_display}</p>
                </div>

                <p>As a <strong>{role_display}</strong>, you'll be able to:</p>

                <ul style="margin: 10px 0; padding-left: 20px;">
                    {"<li>Manage projects, create content, and manage team members</li>" if role == "owner" else ""}
                    {"<li>Create and edit projects and posts</li>" if role in ["owner", "editor"] else ""}
                    {"<li>Write content for assigned projects</li>" if role == "writer" else ""}
                </ul>

                <div style="text-align: center; margin: 30px 0;">
                    <a href="{invitation_url}"
                       style="background-color: #2563eb; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block;">
                        Accept Invitation
                    </a>
                </div>

                <p>If the button doesn't work, you can also copy and paste this link into your browser:</p>
                <p style="word-break: break-all; color: #666;">{invitation_url}</p>

                <p style="margin-top: 30px; font-size: 14px; color: #666;">
                    This invitation link will expire in 7 days for security reasons.
                </p>

                <hr style="margin: 30px 0; border: none; border-top: 1px solid #eee;">

                <p style="font-size: 12px; color: #999;">
                    If you don't want to join this organization, you can safely ignore this email.
                </p>
            </div>
        </body>
        </html>
        """

        text_body = f"""
        You've been invited to join {organization_name} on Serelo!

        {inviter_name} has invited you to join {organization_name} on Serelo.

        Organization: {organization_name}
        Role: {role_display}

        To accept this invitation, visit the following link:

        {invitation_url}

        This invitation link will expire in 7 days for security reasons.

        If you don't want to join this organization, you can safely ignore this email.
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
        # Debug logging for testing
        testing_env = os.getenv("TESTING")
        smtp_disabled_env = os.getenv("SMTP_DISABLED", "").lower()
        logger.debug(f"[EMAIL] TESTING={testing_env}, SMTP_DISABLED={smtp_disabled_env}")

        # Skip actual SMTP operations in test environment
        if os.getenv("SMTP_DISABLED", "").lower() == "true" or os.getenv("TESTING") == "1":
            logger.info(f"SMTP disabled (testing={os.getenv('TESTING')}) - skipping email to {to_email} with subject: {subject}")
            return True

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

            # Send email - use SSL or STARTTLS based on configuration
            logger.info(f"Sending email via {'SSL' if self.smtp_use_ssl else 'STARTTLS'} on port {self.smtp_port}")
            if self.smtp_use_ssl:
                # Use SMTP_SSL for port 465 (Gmail)
                logger.debug(f"Using SMTP_SSL to connect to {self.smtp_server}:{self.smtp_port}")
                with smtplib.SMTP_SSL(self.smtp_server, self.smtp_port) as server:
                    if self.smtp_username and self.smtp_password:
                        server.login(self.smtp_username, self.smtp_password)
                    server.send_message(msg)
            else:
                # Use SMTP with STARTTLS for port 587
                logger.debug(f"Using SMTP with STARTTLS to connect to {self.smtp_server}:{self.smtp_port}")
                with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                    server.starttls()
                    if self.smtp_username and self.smtp_password:
                        server.login(self.smtp_username, self.smtp_password)
                    server.send_message(msg)

            logger.info("Email sent successfully")
            return True

        except Exception as e:
            # Log error in production, but don't expose details
            logger.error(f"Email sending failed: {e}")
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

    async def send_downgrade_scheduled_email(
        self,
        to_email: str,
        user_name: str,
        current_plan: str,
        new_plan: str,
        effective_date: datetime
    ) -> bool:
        """Send email when user schedules a downgrade (NOT executed yet).

        This email is sent IMMEDIATELY when user selects a lower-tier plan,
        confirming the downgrade is scheduled for their billing period end.

        Args:
            to_email: Recipient email address
            user_name: User's name
            current_plan: Current plan they're on (will stay on until effective_date)
            new_plan: Plan they're downgrading to (takes effect at effective_date)
            effective_date: Date when downgrade will take effect (billing_cycle_end)

        Returns:
            True if email sent successfully, False otherwise
        """
        from app.models.billing import PLAN_DEFINITIONS

        current_plan_info = PLAN_DEFINITIONS.get(current_plan.lower(), {})
        new_plan_info = PLAN_DEFINITIONS.get(new_plan.lower(), {})

        subject = f"Downgrade to {new_plan.title()} Scheduled"

        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Downgrade Scheduled</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h1 style="color: #2563eb;">Downgrade Scheduled</h1>

                <p>Hello {user_name},</p>

                <p>You've successfully scheduled a downgrade from <strong>{current_plan.title()}</strong> to <strong>{new_plan.title()}</strong>.</p>

                <div style="background-color: #eff6ff; border-left: 4px solid #2563eb; padding: 15px; margin: 20px 0;">
                    <h3 style="margin-top: 0; color: #2563eb;">Important Information:</h3>
                    <ul style="margin: 10px 0;">
                        <li>Your <strong>{current_plan.title()}</strong> plan remains active until <strong>{effective_date.strftime('%B %d, %Y')}</strong></li>
                        <li>You keep full access to all {current_plan.title()} features until then</li>
                        <li>On {effective_date.strftime('%B %d, %Y')}, your plan will automatically change to {new_plan.title()}</li>
                        <li>No payment will be charged until the downgrade takes effect</li>
                    </ul>
                </div>

                <div style="background-color: #fef3c7; border-left: 4px solid #f59e0b; padding: 15px; margin: 20px 0;">
                    <h3 style="margin-top: 0; color: #f59e0b;">What Will Change on {effective_date.strftime('%B %d, %Y')}:</h3>
                    <ul style="margin: 10px 0;">
                        <li>Post limit: {current_plan_info.get('post_limit_display', 'Current')} → {new_plan_info.get('post_limit_display', 'New limit')}</li>
                        <li>Connected accounts: {current_plan_info.get('max_users_display', 'Current')} → {new_plan_info.get('max_users_display', 'New limit')}</li>
                        <li>Scheduled posts beyond the billing period may be cancelled</li>
                        <li>Excess social accounts may be disconnected</li>
                    </ul>
                </div>

                <h3>{new_plan.title()} Plan Features:</h3>
                <ul style="margin: 10px 0; padding-left: 20px;">
                    {self._format_features_list(new_plan_info.get('features', []))}
                </ul>

                <div style="background-color: #dcfce7; border-left: 4px solid #16a34a; padding: 15px; margin: 20px 0;">
                    <h3 style="margin-top: 0; color: #16a34a;">Changed Your Mind?</h3>
                    <p style="margin-bottom: 15px;">You can cancel the downgrade or upgrade to a different plan anytime before {effective_date.strftime('%B %d, %Y')}.</p>
                    <a href="{self.frontend_url}/billing" style="display: inline-block; background-color: #16a34a; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; margin-top: 10px;">Manage Your Plan</a>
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
        Downgrade Scheduled

        Hello {user_name},

        You've successfully scheduled a downgrade from {current_plan.title()} to {new_plan.title()}.

        Important Information:
        - Your {current_plan.title()} plan remains active until {effective_date.strftime('%B %d, %Y')}
        - You keep full access to all {current_plan.title()} features until then
        - On {effective_date.strftime('%B %d, %Y')}, your plan will automatically change to {new_plan.title()}
        - No payment will be charged until the downgrade takes effect

        Changed Your Mind?
        You can cancel the downgrade or upgrade to a different plan anytime before {effective_date.strftime('%B %d, %Y')}.

        Manage your plan at: {self.frontend_url}/billing

        Best regards,
        The Serelo Team
        """

        return await self._send_email(to_email, subject, text_body, html_body)

    def _format_features_list(self, features: list) -> str:
        """Helper to format features as HTML list items"""
        if not features:
            return ""
        return "".join([f"<li>{feature}</li>" for feature in features])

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

    async def send_plan_downgrade_warning_email(
        self,
        to_email: str,
        user_name: str,
        days_remaining: int,
        downgrade_date: datetime,
        current_plan: str,
        downgrade_to_plan: str,
        connected_accounts: list,
        scheduled_posts_count: int
    ) -> bool:
        """Send warning email about upcoming plan downgrade (not cancellation).

        This is specifically for plan changes (e.g., Pro to Starter), not for
        cancellations that downgrade to Free. Includes option to cancel the downgrade.

        Args:
            to_email: Recipient email address
            user_name: User's name
            days_remaining: Days until downgrade (7, 3, or 1)
            downgrade_date: Date when downgrade will occur
            current_plan: Current subscription plan
            downgrade_to_plan: Plan user is downgrading to
            connected_accounts: List of connected social accounts
            scheduled_posts_count: Number of scheduled posts that will be cancelled

        Returns:
            True if email sent successfully, False otherwise
        """
        # Adjust urgency based on days remaining
        urgency_color = "#dc2626" if days_remaining == 1 else "#f59e0b" if days_remaining == 3 else "#2563eb"
        urgency_bg = "#fef2f2" if days_remaining == 1 else "#fef3c7" if days_remaining == 3 else "#eff6ff"

        days_text = "1 day" if days_remaining == 1 else f"{days_remaining} days"
        subject = f"⚠️ Your Plan Changes to {downgrade_to_plan.upper()} in {days_text}"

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
            <title>Plan Downgrade Notice</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h1 style="color: {urgency_color};">⚠️ Plan Change in {days_text}</h1>

                <p>Hello {user_name},</p>

                <p>This is a reminder that your plan will change from <strong>{current_plan.upper()}</strong> to <strong>{downgrade_to_plan.upper()}</strong> on <strong>{downgrade_date.strftime('%B %d, %Y')}</strong>.</p>

                <div style="background-color: {urgency_bg}; border-left: 4px solid {urgency_color}; padding: 15px; margin: 20px 0;">
                    <h3 style="margin-top: 0; color: {urgency_color};">What Will Change:</h3>
                    <ul style="margin: 10px 0;">
                        <li><strong>{scheduled_posts_count}</strong> scheduled posts exceeding your new limit will be cancelled</li>
                        <li>Some features will be limited or unavailable on the {downgrade_to_plan.upper()} plan</li>
                        <li>Your connected accounts ({len(connected_accounts)} total) will remain active</li>
                    </ul>
                </div>

                <h3>Your Connected Social Accounts:</h3>
                {accounts_html}

                <h3>Features You'll Lose:</h3>
                <ul style="margin: 10px 0; padding-left: 20px;">
                    <li>Some advanced AI features</li>
                    <li>Higher post generation limits</li>
                    <li>Advanced scheduling options</li>
                    <li>Priority support (depending on plan)</li>
                </ul>

                <div style="background-color: #dcfce7; border-left: 4px solid #16a34a; padding: 15px; margin: 20px 0;">
                    <h3 style="margin-top: 0; color: #16a34a;">Changed Your Mind?</h3>
                    <p style="margin-bottom: 15px;">You can cancel this downgrade and keep your current {current_plan.upper()} plan.</p>
                    <a href="{self.frontend_url}/billing" style="display: inline-block; background-color: #16a34a; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; margin-top: 10px; font-weight: bold;">Cancel Downgrade</a>
                </div>

                <p style="margin-top: 30px; color: #666; font-size: 14px;">
                    If you're happy with the plan change, you don't need to do anything. The change will happen automatically on {downgrade_date.strftime('%B %d, %Y')}.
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
        ⚠️ Plan Change in {days_text}

        Hello {user_name},

        This is a reminder that your plan will change from {current_plan.upper()} to {downgrade_to_plan.upper()} on {downgrade_date.strftime('%B %d, %Y')}.

        What Will Change:
        - {scheduled_posts_count} scheduled posts exceeding your new limit will be cancelled
        - Some features will be limited or unavailable on the {downgrade_to_plan.upper()} plan
        - Your connected accounts ({len(connected_accounts)} total) will remain active

        Changed Your Mind?
        You can cancel this downgrade and keep your current {current_plan.upper()} plan.
        Visit: {self.frontend_url}/billing

        If you're happy with the plan change, you don't need to do anything.

        Best regards,
        The Serelo Team
        """

        return await self._send_email(to_email, subject, text_body, html_body)

    async def send_inactive_account_warning_email(
        self,
        to_email: str,
        user_name: str,
        days_inactive: int,
        deletion_date: str,
        warning_type: str = "first"
    ) -> bool:
        """Send warning email about inactive account approaching deletion.

        Args:
            to_email: User's email address
            user_name: User's name for personalization
            days_inactive: Number of days account has been inactive
            deletion_date: Date when account will be deleted (formatted string)
            warning_type: "first" (90 days) or "final" (120 days)

        Returns:
            True if email sent successfully
        """
        is_final = warning_type == "final"
        subject = "🚨 FINAL WARNING: Your Serelo account will be deleted" if is_final else "⚠️ Your Serelo account is inactive"
        login_url = f"{self.frontend_url}/auth/login"

        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Account Inactivity Warning</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h1 style="color: {'#dc2626' if is_final else '#f59e0b'};">{"⚠️ FINAL WARNING" if is_final else "Account Inactivity Notice"}</h1>

                <p>Hello {user_name},</p>

                <p>Your Serelo account has been inactive for <strong>{days_inactive} days</strong>.</p>

                <div style="background-color: {'#fef2f2' if is_final else '#fffbeb'}; border-left: 4px solid {'#dc2626' if is_final else '#f59e0b'}; padding: 16px; margin: 20px 0;">
                    <p style="margin: 0; font-weight: bold;">
                        {"🚨 Your account will be PERMANENTLY DELETED on " + deletion_date + " if you don't log in!" if is_final else "Your account will be deleted on " + deletion_date + " if no activity is detected."}
                    </p>
                </div>

                <p>To keep your account active, simply log in:</p>

                <div style="text-align: center; margin: 30px 0;">
                    <a href="{login_url}"
                       style="background-color: #2563eb; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block; font-weight: bold;">
                        Log In Now to Keep Your Account
                    </a>
                </div>

                <p><strong>What happens if my account is deleted?</strong></p>
                <ul>
                    <li>All your content, projects, and data will be permanently deleted</li>
                    <li>This action cannot be undone</li>
                    <li>You'll need to create a new account to use Serelo again</li>
                </ul>

                {'<p style="color: #dc2626; font-weight: bold;">⏰ This is your LAST WARNING. Please log in immediately to prevent deletion.</p>' if is_final else ''}

                <hr style="margin: 30px 0; border: none; border-top: 1px solid #eee;">

                <p style="font-size: 12px; color: #999;">
                    If you no longer wish to use Serelo, you can ignore this email and your account will be automatically deleted.
                </p>

                <p style="font-size: 12px; color: #999;">
                    Best regards,<br>
                    The Serelo Team
                </p>
            </div>
        </body>
        </html>
        """

        text_body = f"""
        {"⚠️ FINAL WARNING - " if is_final else ""}Account Inactivity Notice

        Hello {user_name},

        Your Serelo account has been inactive for {days_inactive} days.

        {"🚨 Your account will be PERMANENTLY DELETED on " + deletion_date + " if you don't log in!" if is_final else "Your account will be deleted on " + deletion_date + " if no activity is detected."}

        To keep your account active, simply log in:
        {login_url}

        What happens if my account is deleted?
        - All your content, projects, and data will be permanently deleted
        - This action cannot be undone
        - You'll need to create a new account to use Serelo again

        {"⏰ This is your LAST WARNING. Please log in immediately to prevent deletion." if is_final else ""}

        If you no longer wish to use Serelo, you can ignore this email and your account will be automatically deleted.

        Best regards,
        The Serelo Team
        """

        return await self._send_email(to_email, subject, text_body, html_body)

    async def send_account_deletion_scheduled_email(
        self,
        to_email: str,
        user_name: str,
        deletion_date: str,
        grace_period_days: int
    ) -> bool:
        """Send email confirming account deletion has been scheduled.

        Args:
            to_email: User's email address
            user_name: User's name for personalization
            deletion_date: Date when account will be permanently deleted (formatted string)
            grace_period_days: Number of days until deletion (typically 30)

        Returns:
            True if email sent successfully
        """
        subject = "Account Deletion Scheduled - You have time to change your mind"
        cancel_url = f"{self.frontend_url}/settings/account"

        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Account Deletion Scheduled</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h1 style="color: #2563eb;">Account Deletion Scheduled</h1>

                <p>Hello {user_name},</p>

                <p>We've received your request to delete your Serelo account.</p>

                <div style="background-color: #eff6ff; border-left: 4px solid #2563eb; padding: 16px; margin: 20px 0;">
                    <p style="margin: 0;">
                        <strong>Deletion Date:</strong> {deletion_date}<br>
                        <strong>Grace Period:</strong> {grace_period_days} days
                    </p>
                </div>

                <p><strong>Changed your mind?</strong></p>
                <p>You have {grace_period_days} days to cancel this deletion request. Simply log in and go to your account settings:</p>

                <div style="text-align: center; margin: 30px 0;">
                    <a href="{cancel_url}"
                       style="background-color: #16a34a; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block; font-weight: bold;">
                        Cancel Deletion Request
                    </a>
                </div>

                <p><strong>What happens when your account is deleted?</strong></p>
                <ul>
                    <li>All your content, projects, and generated posts will be permanently deleted</li>
                    <li>All connected social media accounts will be disconnected</li>
                    <li>Any scheduled posts will be cancelled</li>
                    <li>All data will be permanently removed (cannot be recovered)</li>
                </ul>

                <div style="background-color: #fef2f2; border-left: 4px solid #dc2626; padding: 16px; margin: 20px 0;">
                    <p style="margin: 0; font-size: 14px;">
                        ⚠️ <strong>Important:</strong> After {deletion_date}, this action cannot be undone.
                    </p>
                </div>

                <hr style="margin: 30px 0; border: none; border-top: 1px solid #eee;">

                <p style="font-size: 12px; color: #999;">
                    If you didn't request this deletion, please contact our support team immediately.
                </p>

                <p style="font-size: 12px; color: #999;">
                    Best regards,<br>
                    The Serelo Team
                </p>
            </div>
        </body>
        </html>
        """

        text_body = f"""
        Account Deletion Scheduled

        Hello {user_name},

        We've received your request to delete your Serelo account.

        Deletion Date: {deletion_date}
        Grace Period: {grace_period_days} days

        Changed your mind?
        You have {grace_period_days} days to cancel this deletion request. Simply log in and go to your account settings:
        {cancel_url}

        What happens when your account is deleted?
        - All your content, projects, and generated posts will be permanently deleted
        - All connected social media accounts will be disconnected
        - Any scheduled posts will be cancelled
        - All data will be permanently removed (cannot be recovered)

        ⚠️ Important: After {deletion_date}, this action cannot be undone.

        If you didn't request this deletion, please contact our support team immediately.

        Best regards,
        The Serelo Team
        """

        return await self._send_email(to_email, subject, text_body, html_body)

    async def send_account_deletion_confirmed_email(
        self,
        to_email: str,
        user_name: str
    ) -> bool:
        """Send final confirmation email that account has been permanently deleted.

        Args:
            to_email: User's email address
            user_name: User's name for personalization

        Returns:
            True if email sent successfully
        """
        subject = "Your Serelo account has been deleted"
        feedback_url = f"{self.frontend_url}/feedback"  # Optional feedback form

        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Account Deleted</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h1 style="color: #64748b;">Account Deleted</h1>

                <p>Hello {user_name},</p>

                <p>Your Serelo account has been permanently deleted as requested.</p>

                <div style="background-color: #f8fafc; border-left: 4px solid #64748b; padding: 16px; margin: 20px 0;">
                    <p style="margin: 0;">
                        <strong>What was deleted:</strong>
                    </p>
                    <ul style="margin: 10px 0 0 0; padding-left: 20px;">
                        <li>All projects and generated content</li>
                        <li>All connected social media accounts</li>
                        <li>All scheduled posts</li>
                        <li>All personal data and settings</li>
                    </ul>
                </div>

                <p><strong>We're sorry to see you go!</strong></p>
                <p>If you'd like to share why you left, we'd appreciate your feedback. It helps us improve Serelo for everyone:</p>

                <div style="text-align: center; margin: 30px 0;">
                    <a href="{feedback_url}"
                       style="background-color: #64748b; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block;">
                        Share Feedback (Optional)
                    </a>
                </div>

                <p><strong>Want to come back?</strong></p>
                <p>You're always welcome to create a new account at serelo.co. We'd love to have you back!</p>

                <hr style="margin: 30px 0; border: none; border-top: 1px solid #eee;">

                <p style="font-size: 12px; color: #999;">
                    Thank you for using Serelo. We wish you all the best!
                </p>

                <p style="font-size: 12px; color: #999;">
                    Best regards,<br>
                    The Serelo Team
                </p>
            </div>
        </body>
        </html>
        """

        text_body = f"""
        Account Deleted

        Hello {user_name},

        Your Serelo account has been permanently deleted as requested.

        What was deleted:
        - All projects and generated content
        - All connected social media accounts
        - All scheduled posts
        - All personal data and settings

        We're sorry to see you go!

        If you'd like to share why you left, we'd appreciate your feedback:
        {feedback_url}

        Want to come back?
        You're always welcome to create a new account at serelo.co. We'd love to have you back!

        Thank you for using Serelo. We wish you all the best!

        Best regards,
        The Serelo Team
        """

        return await self._send_email(to_email, subject, text_body, html_body)

    async def send_subscription_renewal_email(
        self,
        to_email: str,
        user_name: str,
        plan_name: str,
        amount: float,
        renewal_date: str,
        currency: str = "ZAR"
    ) -> bool:
        """Send confirmation email after successful subscription renewal.

        Args:
            to_email: User's email address
            user_name: User's name
            plan_name: Name of the plan (Starter, Pro, Business)
            amount: Renewal amount
            renewal_date: Next renewal date
            currency: Currency code (default: ZAR)

        Returns:
            True if email sent successfully
        """
        subject = f"✅ Your {plan_name} subscription has been renewed"
        billing_url = f"{self.frontend_url}/settings/billing"

        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Subscription Renewed</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h1 style="color: #10b981;">Subscription Renewed Successfully</h1>

                <p>Hello {user_name},</p>

                <p>Your <strong>{plan_name}</strong> subscription has been successfully renewed!</p>

                <div style="background-color: #f0f9ff; border-left: 4px solid #2563eb; padding: 16px; margin: 20px 0;">
                    <p style="margin: 0;"><strong>Plan:</strong> {plan_name}</p>
                    <p style="margin: 8px 0 0 0;"><strong>Amount Charged:</strong> {currency} {amount:.2f}</p>
                    <p style="margin: 8px 0 0 0;"><strong>Next Renewal:</strong> {renewal_date}</p>
                </div>

                <p>You can continue enjoying all your {plan_name} features without interruption.</p>

                <div style="text-align: center; margin: 30px 0;">
                    <a href="{billing_url}"
                       style="background-color: #2563eb; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block;">
                        View Billing Details
                    </a>
                </div>

                <hr style="margin: 30px 0; border: none; border-top: 1px solid #eee;">

                <p style="font-size: 12px; color: #999;">
                    Questions? Contact us at support@artemisinnovations.co.za
                </p>

                <p style="font-size: 12px; color: #999;">
                    Best regards,<br>
                    The Serelo Team
                </p>
            </div>
        </body>
        </html>
        """

        text_body = f"""
        Subscription Renewed Successfully

        Hello {user_name},

        Your {plan_name} subscription has been successfully renewed!

        Plan: {plan_name}
        Amount Charged: {currency} {amount:.2f}
        Next Renewal: {renewal_date}

        You can continue enjoying all your {plan_name} features without interruption.

        View your billing details: {billing_url}

        Questions? Contact us at support@artemisinnovations.co.za

        Best regards,
        The Serelo Team
        """

        return await self._send_email(to_email, subject, text_body, html_body)

    async def send_subscription_started_email(
        self,
        to_email: str,
        user_name: str,
        plan_name: str,
        amount: float,
        currency: str = "ZAR"
    ) -> bool:
        """Send confirmation email when user starts a new subscription.

        Args:
            to_email: User's email address
            user_name: User's name
            plan_name: Name of the plan
            amount: Monthly amount
            currency: Currency code

        Returns:
            True if email sent successfully
        """
        subject = f"🎉 Welcome to Serelo {plan_name}!"
        dashboard_url = f"{self.frontend_url}/dashboard"

        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Welcome to Serelo {plan_name}</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h1 style="color: #2563eb;">Welcome to Serelo {plan_name}!</h1>

                <p>Hello {user_name},</p>

                <p>Thank you for subscribing to Serelo <strong>{plan_name}</strong>! Your subscription is now active.</p>

                <div style="background-color: #f0f9ff; border-left: 4px solid #2563eb; padding: 16px; margin: 20px 0;">
                    <p style="margin: 0;"><strong>Plan:</strong> {plan_name}</p>
                    <p style="margin: 8px 0 0 0;"><strong>Monthly Fee:</strong> {currency} {amount:.2f}</p>
                </div>

                <p><strong>What's included:</strong></p>
                <ul>
                    <li>AI-powered content generation</li>
                    <li>Multiple voice tones</li>
                    <li>Source document integration</li>
                    <li>Export to multiple formats</li>
                    <li>Priority support</li>
                </ul>

                <div style="text-align: center; margin: 30px 0;">
                    <a href="{dashboard_url}"
                       style="background-color: #2563eb; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block;">
                        Get Started
                    </a>
                </div>

                <hr style="margin: 30px 0; border: none; border-top: 1px solid #eee;">

                <p style="font-size: 12px; color: #999;">
                    Need help? Check out our <a href="{self.frontend_url}/help">Help Center</a> or contact support@artemisinnovations.co.za
                </p>

                <p style="font-size: 12px; color: #999;">
                    Best regards,<br>
                    The Serelo Team
                </p>
            </div>
        </body>
        </html>
        """

        text_body = f"""
        Welcome to Serelo {plan_name}!

        Hello {user_name},

        Thank you for subscribing to Serelo {plan_name}! Your subscription is now active.

        Plan: {plan_name}
        Monthly Fee: {currency} {amount:.2f}

        What's included:
        - AI-powered content generation
        - Multiple voice tones
        - Source document integration
        - Export to multiple formats
        - Priority support

        Get started: {dashboard_url}

        Need help? Check out our Help Center or contact support@artemisinnovations.co.za

        Best regards,
        The Serelo Team
        """

        return await self._send_email(to_email, subject, text_body, html_body)

    async def send_payment_failure_email(
        self,
        to_email: str,
        user_name: str,
        plan_name: str,
        amount: float,
        retry_date: str,
        currency: str = "ZAR"
    ) -> bool:
        """Send notification when payment fails.

        Args:
            to_email: User's email address
            user_name: User's name
            plan_name: Name of the plan
            amount: Amount that failed
            retry_date: Date when payment will be retried
            currency: Currency code

        Returns:
            True if email sent successfully
        """
        subject = "⚠️ Payment Failed - Action Required"
        billing_url = f"{self.frontend_url}/settings/billing"

        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Payment Failed</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h1 style="color: #dc2626;">Payment Failed</h1>

                <p>Hello {user_name},</p>

                <p>We were unable to process your payment for your Serelo <strong>{plan_name}</strong> subscription.</p>

                <div style="background-color: #fef2f2; border-left: 4px solid #dc2626; padding: 16px; margin: 20px 0;">
                    <p style="margin: 0;"><strong>Amount:</strong> {currency} {amount:.2f}</p>
                    <p style="margin: 8px 0 0 0;"><strong>Plan:</strong> {plan_name}</p>
                    <p style="margin: 8px 0 0 0;"><strong>Next Retry:</strong> {retry_date}</p>
                </div>

                <p><strong>What should I do?</strong></p>
                <ul>
                    <li>Check that your payment method is valid</li>
                    <li>Ensure sufficient funds are available</li>
                    <li>Update your payment information if needed</li>
                </ul>

                <div style="text-align: center; margin: 30px 0;">
                    <a href="{billing_url}"
                       style="background-color: #dc2626; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block;">
                        Update Payment Method
                    </a>
                </div>

                <p style="background-color: #fffbeb; border-left: 4px solid #f59e0b; padding: 12px; font-size: 14px;">
                    <strong>Note:</strong> If payment continues to fail, your subscription may be cancelled and you'll lose access to {plan_name} features.
                </p>

                <hr style="margin: 30px 0; border: none; border-top: 1px solid #eee;">

                <p style="font-size: 12px; color: #999;">
                    Need help? Contact us at billing@artemisinnovations.co.za
                </p>

                <p style="font-size: 12px; color: #999;">
                    Best regards,<br>
                    The Serelo Team
                </p>
            </div>
        </body>
        </html>
        """

        text_body = f"""
        Payment Failed

        Hello {user_name},

        We were unable to process your payment for your Serelo {plan_name} subscription.

        Amount: {currency} {amount:.2f}
        Plan: {plan_name}
        Next Retry: {retry_date}

        What should I do?
        - Check that your payment method is valid
        - Ensure sufficient funds are available
        - Update your payment information if needed

        Update your payment method: {billing_url}

        Note: If payment continues to fail, your subscription may be cancelled and you'll lose access to {plan_name} features.

        Need help? Contact us at billing@artemisinnovations.co.za

        Best regards,
        The Serelo Team
        """

        return await self._send_email(to_email, subject, text_body, html_body)

    async def send_downgrade_cancellation_email(
        self,
        to_email: str,
        user_name: str,
        current_plan: str,
        cancelled_downgrade_to: str,
        billing_cycle_end: datetime
    ) -> bool:
        """Send confirmation email when user cancels a scheduled downgrade.

        Args:
            to_email: Recipient email address
            user_name: User's name
            current_plan: Current plan user is staying on
            cancelled_downgrade_to: The downgrade that was cancelled
            billing_cycle_end: When current billing cycle ends

        Returns:
            True if email sent successfully, False otherwise
        """
        subject = "Downgrade Cancelled - You're Staying on Your Current Plan"

        # Format plan names
        current_plan_display = current_plan.upper()
        cancelled_plan_display = cancelled_downgrade_to.upper()

        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Downgrade Cancelled</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h1 style="color: #2563eb;">Downgrade Cancelled Successfully</h1>

                <p>Hello {user_name},</p>

                <p>Good news! We've cancelled your scheduled downgrade. You'll continue enjoying all the benefits of your <strong>{current_plan_display}</strong> plan.</p>

                <div style="background-color: #eff6ff; border-left: 4px solid #2563eb; padding: 15px; margin: 20px 0;">
                    <h3 style="margin-top: 0; color: #2563eb;">What Changed:</h3>
                    <ul style="margin: 10px 0;">
                        <li>Your scheduled downgrade to <strong>{cancelled_plan_display}</strong> has been cancelled</li>
                        <li>You'll remain on the <strong>{current_plan_display}</strong> plan</li>
                        <li>Your current billing cycle continues as normal</li>
                        <li>Your plan will automatically renew on <strong>{billing_cycle_end.strftime('%B %d, %Y')}</strong></li>
                    </ul>
                </div>

                <h3>Your {current_plan_display} Plan Benefits:</h3>
                <p>You'll continue to have access to all your current features including:</p>
                <ul style="margin: 10px 0; padding-left: 20px;">
                    <li>All connected social media accounts</li>
                    <li>Current post generation limits</li>
                    <li>Advanced AI features</li>
                    <li>Priority support</li>
                </ul>

                <div style="background-color: #f0fdf4; border-left: 4px solid #16a34a; padding: 15px; margin: 20px 0;">
                    <h3 style="margin-top: 0; color: #16a34a;">Next Steps:</h3>
                    <p style="margin-bottom: 10px;">Nothing! Just keep creating amazing content. Your subscription will continue uninterrupted.</p>
                    <a href="{self.frontend_url}/billing" style="display: inline-block; background-color: #2563eb; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; margin-top: 10px;">View Billing Dashboard</a>
                </div>

                <p style="margin-top: 30px; color: #666; font-size: 14px;">
                    If you have any questions or need assistance, please contact our support team.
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
        Downgrade Cancelled Successfully

        Hello {user_name},

        Good news! We've cancelled your scheduled downgrade. You'll continue enjoying all the benefits of your {current_plan_display} plan.

        What Changed:
        - Your scheduled downgrade to {cancelled_plan_display} has been cancelled
        - You'll remain on the {current_plan_display} plan
        - Your current billing cycle continues as normal
        - Your plan will automatically renew on {billing_cycle_end.strftime('%B %d, %Y')}

        Your {current_plan_display} Plan Benefits:
        You'll continue to have access to all your current features including:
        - All connected social media accounts
        - Current post generation limits
        - Advanced AI features
        - Priority support

        Next Steps:
        Nothing! Just keep creating amazing content. Your subscription will continue uninterrupted.

        View your billing dashboard: {self.frontend_url}/billing

        If you have any questions, please contact our support team.

        Best regards,
        The Serelo Team
        """

        return await self._send_email(to_email, subject, text_body, html_body)

    async def send_subscription_reactivation_email(
        self,
        to_email: str,
        user_name: str,
        plan_type: str,
        billing_cycle_end: datetime,
        words_limit: int
    ) -> bool:
        """Send confirmation email when user reactivates a cancelled subscription.

        Args:
            to_email: Recipient email address
            user_name: User's name
            plan_type: Reactivated plan type
            billing_cycle_end: When billing cycle ends
            words_limit: Monthly word limit

        Returns:
            True if email sent successfully, False otherwise
        """
        subject = "Welcome Back! Your Subscription Has Been Reactivated"

        # Format plan name
        plan_display = plan_type.upper()

        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Subscription Reactivated</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h1 style="color: #16a34a;">Welcome Back! 🎉</h1>

                <p>Hello {user_name},</p>

                <p>Great news! Your <strong>{plan_display}</strong> subscription has been successfully reactivated. We're excited to have you back!</p>

                <div style="background-color: #f0fdf4; border-left: 4px solid #16a34a; padding: 15px; margin: 20px 0;">
                    <h3 style="margin-top: 0; color: #16a34a;">Your Subscription Details:</h3>
                    <ul style="margin: 10px 0;">
                        <li><strong>Plan:</strong> {plan_display}</li>
                        <li><strong>Status:</strong> Active</li>
                        <li><strong>Monthly Words:</strong> {words_limit:,} words</li>
                        <li><strong>Next Billing Date:</strong> {billing_cycle_end.strftime('%B %d, %Y')}</li>
                    </ul>
                </div>

                <h3>What This Means:</h3>
                <ul style="margin: 10px 0; padding-left: 20px;">
                    <li>✅ Your subscription will continue automatically</li>
                    <li>✅ All your premium features are restored</li>
                    <li>✅ Your scheduled posts will continue as planned</li>
                    <li>✅ Your connected social accounts remain active</li>
                    <li>✅ You'll be billed on your next renewal date</li>
                </ul>

                <div style="background-color: #eff6ff; border-left: 4px solid #2563eb; padding: 15px; margin: 20px 0;">
                    <h3 style="margin-top: 0; color: #2563eb;">Ready to Create?</h3>
                    <p style="margin-bottom: 15px;">Jump back in and continue creating amazing content for your audience.</p>
                    <a href="{self.frontend_url}/dashboard" style="display: inline-block; background-color: #2563eb; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; margin-top: 10px;">Go to Dashboard</a>
                </div>

                <p style="margin-top: 30px; color: #666; font-size: 14px;">
                    If you have any questions or need assistance, we're here to help!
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
        Welcome Back! Your Subscription Has Been Reactivated

        Hello {user_name},

        Great news! Your {plan_display} subscription has been successfully reactivated. We're excited to have you back!

        Your Subscription Details:
        - Plan: {plan_display}
        - Status: Active
        - Monthly Words: {words_limit:,} words
        - Next Billing Date: {billing_cycle_end.strftime('%B %d, %Y')}

        What This Means:
        ✅ Your subscription will continue automatically
        ✅ All your premium features are restored
        ✅ Your scheduled posts will continue as planned
        ✅ Your connected social accounts remain active
        ✅ You'll be billed on your next renewal date

        Ready to Create?
        Jump back in and continue creating amazing content for your audience.

        Go to Dashboard: {self.frontend_url}/dashboard

        If you have any questions or need assistance, we're here to help!

        Best regards,
        The Serelo Team
        """

        return await self._send_email(to_email, subject, text_body, html_body)

    async def send_fair_use_warning_email(
        self,
        to_email: str,
        user_name: str,
        posts_generated: int,
        median_for_tier: float,
        multiplier: float,
        plan_type: str,
        percentile: int
    ) -> bool:
        """Send fair use warning email when usage is elevated.

        Args:
            to_email: Recipient email address
            user_name: User's name
            posts_generated: Number of posts generated this cycle
            median_for_tier: Median usage for the tier
            multiplier: Usage multiplier vs median
            plan_type: User's plan type
            percentile: Usage percentile (0-100)

        Returns:
            True if email sent successfully, False otherwise
        """
        subject = "Your Serelo Usage is Higher Than Average"

        greeting = f"Hi {user_name}," if user_name else "Hi there,"

        # Determine severity message
        if multiplier >= 3.0:
            severity = "significantly higher"
            action_message = "To ensure fair access for all users, your account may be temporarily throttled. Please contact support to discuss your usage needs."
            action_link = f'<a href="{self.frontend_url}/contact" style="background-color: #dc2626; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block; margin-top: 20px;">Contact Support</a>'
        elif multiplier >= 2.0:
            severity = "considerably higher"
            action_message = "While this is still acceptable, we wanted to bring it to your attention. If you continue at this pace, your account may be flagged for review."
            action_link = f'<a href="{self.frontend_url}/billing" style="background-color: #2563eb; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block; margin-top: 20px;">Review Usage</a>'
        else:
            severity = "higher"
            action_message = "This is just a friendly heads-up. You're within acceptable ranges, but wanted to help you track your usage."
            action_link = f'<a href="{self.frontend_url}/analytics" style="background-color: #2563eb; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block; margin-top: 20px;">View Analytics</a>'

        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Usage Notice</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h1 style="color: #2563eb;">Usage Notice</h1>

                <p>{greeting}</p>
                <p>We noticed your usage on the <strong>{plan_type}</strong> plan is {severity} than typical for your tier this billing cycle.</p>

                <div style="background-color: #f3f4f6; padding: 20px; border-radius: 8px; margin: 20px 0;">
                    <h3 style="margin-top: 0; color: #1f2937;">Your Usage Statistics</h3>
                    <table style="width: 100%; border-collapse: collapse;">
                        <tr>
                            <td style="padding: 8px 0;"><strong>Posts Generated:</strong></td>
                            <td style="text-align: right;">{posts_generated:,}</td>
                        </tr>
                        <tr>
                            <td style="padding: 8px 0;"><strong>Median for Tier:</strong></td>
                            <td style="text-align: right;">{median_for_tier:,.0f}</td>
                        </tr>
                        <tr>
                            <td style="padding: 8px 0;"><strong>Your Multiplier:</strong></td>
                            <td style="text-align: right;">{multiplier:.1f}x</td>
                        </tr>
                        <tr>
                            <td style="padding: 8px 0;"><strong>Usage Percentile:</strong></td>
                            <td style="text-align: right;">{percentile}th</td>
                        </tr>
                    </table>
                </div>

                <p>{action_message}</p>

                <div style="text-align: center; margin: 30px 0;">
                    {action_link}
                </div>

                <h3 style="color: #1f2937;">Fair Use Policy</h3>
                <p>Our unlimited plans are designed for typical business usage. We monitor usage to ensure fair access for all users. If you have legitimate high-volume needs, we're happy to discuss custom solutions.</p>

                <hr style="margin: 30px 0; border: none; border-top: 1px solid #eee;">

                <p style="font-size: 12px; color: #999;">
                    Questions? Contact us at support@artemisinnovations.co.za or visit our <a href="{self.frontend_url}/help">Help Center</a>.
                </p>
            </div>
        </body>
        </html>
        """

        text_body = f"""
        Usage Notice

        {greeting}

        We noticed your usage on the {plan_type} plan is {severity} than typical for your tier this billing cycle.

        Your Usage Statistics:
        - Posts Generated: {posts_generated:,}
        - Median for Tier: {median_for_tier:,.0f}
        - Your Multiplier: {multiplier:.1f}x
        - Usage Percentile: {percentile}th

        {action_message}

        Fair Use Policy:
        Our unlimited plans are designed for typical business usage. We monitor usage to ensure fair access for all users. If you have legitimate high-volume needs, we're happy to discuss custom solutions.

        Questions? Contact us at support@artemisinnovations.co.za

        Best regards,
        The Serelo Team
        """

        return await self._send_email(to_email, subject, text_body, html_body)

    async def send_fair_use_throttle_email(
        self,
        to_email: str,
        user_name: str,
        posts_generated: int,
        median_for_tier: float,
        multiplier: float,
        plan_type: str
    ) -> bool:
        """Send email notification when account is throttled due to excessive usage.

        Args:
            to_email: Recipient email address
            user_name: User's name
            posts_generated: Number of posts generated
            median_for_tier: Median usage for tier
            multiplier: Usage multiplier
            plan_type: User's plan type

        Returns:
            True if email sent successfully
        """
        subject = "Serelo Account Temporarily Restricted - Action Required"

        greeting = f"Hi {user_name}," if user_name else "Hi there,"

        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Account Restriction Notice</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <div style="background-color: #fef2f2; border-left: 4px solid #dc2626; padding: 16px; margin-bottom: 20px;">
                    <h1 style="color: #dc2626; margin-top: 0;">Account Temporarily Restricted</h1>
                </div>

                <p>{greeting}</p>
                <p>Your Serelo account has been temporarily restricted due to usage that significantly exceeds our fair use policy.</p>

                <div style="background-color: #f3f4f6; padding: 20px; border-radius: 8px; margin: 20px 0;">
                    <h3 style="margin-top: 0; color: #1f2937;">Usage Details</h3>
                    <table style="width: 100%; border-collapse: collapse;">
                        <tr>
                            <td style="padding: 8px 0;"><strong>Your Usage:</strong></td>
                            <td style="text-align: right;">{posts_generated:,} posts</td>
                        </tr>
                        <tr>
                            <td style="padding: 8px 0;"><strong>Median for {plan_type}:</strong></td>
                            <td style="text-align: right;">{median_for_tier:,.0f} posts</td>
                        </tr>
                        <tr>
                            <td style="padding: 8px 0;"><strong>Your Multiplier:</strong></td>
                            <td style="text-align: right; color: #dc2626;"><strong>{multiplier:.1f}x</strong></td>
                        </tr>
                    </table>
                </div>

                <h3 style="color: #1f2937;">What This Means</h3>
                <p>Your account is currently operating at reduced capacity to ensure fair access for all users. You may experience slower content generation speeds.</p>

                <h3 style="color: #1f2937;">What You Can Do</h3>
                <ul>
                    <li><strong>Contact Support:</strong> If you have legitimate high-volume needs, we can discuss custom solutions or enterprise plans.</li>
                    <li><strong>Wait for Next Cycle:</strong> Your limits will reset at the start of your next billing cycle.</li>
                    <li><strong>Review Usage:</strong> Check your analytics to understand your usage patterns.</li>
                </ul>

                <div style="text-align: center; margin: 30px 0;">
                    <a href="{self.frontend_url}/contact"
                       style="background-color: #dc2626; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block;">
                        Contact Support
                    </a>
                </div>

                <hr style="margin: 30px 0; border: none; border-top: 1px solid #eee;">

                <p style="font-size: 12px; color: #999;">
                    We're here to help find the right solution for your needs. Email us at support@artemisinnovations.co.za
                </p>
            </div>
        </body>
        </html>
        """

        text_body = f"""
        Account Temporarily Restricted

        {greeting}

        Your Serelo account has been temporarily restricted due to usage that significantly exceeds our fair use policy.

        Usage Details:
        - Your Usage: {posts_generated:,} posts
        - Median for {plan_type}: {median_for_tier:,.0f} posts
        - Your Multiplier: {multiplier:.1f}x

        What This Means:
        Your account is currently operating at reduced capacity to ensure fair access for all users. You may experience slower content generation speeds.

        What You Can Do:
        1. Contact Support: If you have legitimate high-volume needs, we can discuss custom solutions or enterprise plans.
        2. Wait for Next Cycle: Your limits will reset at the start of your next billing cycle.
        3. Review Usage: Check your analytics to understand your usage patterns.

        Contact us at support@artemisinnovations.co.za - we're here to help!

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