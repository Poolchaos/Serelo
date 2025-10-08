"""Centralized string resources for internationalization."""

AUTH_STRINGS = {
    "REGISTER_SUCCESS": "Account created successfully",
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
