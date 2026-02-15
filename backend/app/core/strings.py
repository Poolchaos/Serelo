# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Centralized string resources for internationalization."""

AUTH_STRINGS = {
    "REGISTER_SUCCESS": "Account created successfully. Please check your email to verify your account",
    "REGISTRATION_SUCCESS": "Account created successfully. Please check your email to verify your account",
    "REGISTRATION_FAILED": "Registration failed. Please try again",
    "EMAIL_ALREADY_REGISTERED": "An account with this email already exists",
    "INVALID_CREDENTIALS": "Invalid email or password",
    "LOGIN_FAILED": "Invalid email or password",
    "EMAIL_EXISTS": "An account with this email already exists",
    "UNAUTHORIZED": "Authentication required",
    "TOKEN_EXPIRED": "Session expired. Please log in again",
    "TOKEN_INVALID": "Invalid authentication token",
    "REFRESH_TOKEN_REQUIRED": "Refresh token is required",
    "INVALID_REFRESH_TOKEN": "Invalid or expired refresh token",
    "EMAIL_REQUIRED": "Email is required",
    "PASSWORD_REQUIRED": "Password is required",
    "PASSWORD_TOO_SHORT": "Password must be at least 8 characters long",
    "INVALID_EMAIL": "Invalid email format",
    "EMAIL_NOT_VERIFIED": "Please verify your email address before continuing",
    "EMAIL_ALREADY_VERIFIED": "Email address is already verified",
    "VERIFICATION_TOKEN_INVALID": "Invalid or expired verification token",
    "VERIFICATION_SUCCESS": "Email verified successfully",
    "VERIFICATION_EMAIL_SENT": "Verification email sent. Please check your inbox",
    "USER_NOT_FOUND": "User not found",
    "EMAIL_SEND_FAILED": "Failed to send verification email. Please try again",
}

ERROR_STRINGS = {
    "INTERNAL_SERVER_ERROR": "An unexpected error occurred. Please try again later",
    "NOT_FOUND": "Resource not found",
    "VALIDATION_ERROR": "Invalid request data",
    "PROJECT_NOT_FOUND": "Project not found or you don't have access to it",
    "UNAUTHORIZED_ACCESS": "You don't have permission to access this resource",
}

SUCCESS_STRINGS = {
    "OPERATION_SUCCESS": "Operation completed successfully",
    "PROJECT_CREATED": "Project created successfully",
    "PROJECT_UPDATED": "Project updated successfully",
    "PROJECT_DELETED": "Project deleted successfully",
}

PROJECT_STRINGS = {
    "NAME_REQUIRED": "Project name is required",
    "NAME_TOO_LONG": "Project name cannot exceed 200 characters",
    "DESCRIPTION_TOO_LONG": "Project description cannot exceed 1000 characters",
}

SOURCE_STRINGS = {
    "UPLOAD_SUCCESS": "Source file uploaded successfully",
    "FILE_REQUIRED": "File is required",
    "FILE_TOO_LARGE": "File size exceeds maximum allowed (20MB)",
    "INVALID_FILE_TYPE": "Unsupported file type. Allowed types: PDF, DOCX, MD, CSV, TXT",
    "SOURCE_NOT_FOUND": "Source file not found or you don't have access to it",
    "SOURCE_DELETED": "Source file deleted successfully",
    "UPLOAD_FAILED": "File upload failed. Please try again",
    "S3_DELETE_FAILED": "Failed to delete file from storage",
    "PARSING_FAILED_IMAGE_PDF": "Parsing failed. This PDF appears to be image-based and contains no selectable text. Please try a different file.",
    "PARSING_FAILED_CORRUPTED": "Parsing failed. The file appears to be corrupted or unreadable.",
    "PARSING_FAILED_GENERIC": "Parsing failed. Please check the file format and try again.",
}

JOB_STRINGS = {
    "NOT_FOUND": "Job not found or you don't have access to it",
    "STILL_RUNNING": "Job is still in progress",
    "COMPLETED": "Job completed successfully",
    "FAILED": "Job failed to complete",
}
