"""User data model."""
from datetime import datetime
from typing import Optional, Any

from pydantic import BaseModel, EmailStr, Field, GetCoreSchemaHandler
from pydantic_core import core_schema
from bson import ObjectId


class PyObjectId(ObjectId):
    """Custom ObjectId type for Pydantic v2."""

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source_type: Any, handler: GetCoreSchemaHandler
    ) -> core_schema.CoreSchema:
        return core_schema.with_info_plain_validator_function(cls.validate)

    @classmethod
    def validate(cls, v, _info):
        if isinstance(v, ObjectId):
            return v
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid ObjectId")
        return ObjectId(v)

    @classmethod
    def __get_pydantic_json_schema__(cls, core_schema, handler):
        return {"type": "string"}


class User(BaseModel):
    """User model representing a user account in the system."""

    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    email: EmailStr
    hashed_password: str
    first_name: str = ""
    last_name: str = ""
    plan: str = "free"  # "free" | "starter" | "pro"
    is_verified: bool = False  # Email verification status
    verification_token: Optional[str] = None  # Single-use verification token
    verification_token_expires: Optional[datetime] = None  # Token expiry
    password_reset_token: Optional[str] = None  # Single-use password reset token
    password_reset_token_expires: Optional[datetime] = None  # Token expiry (1 hour)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}
        json_schema_extra = {
            "example": {
                "email": "user@example.com",
                "first_name": "John",
                "last_name": "Doe",
                "plan": "free",
                "is_verified": False,
                "created_at": "2025-10-08T12:00:00",
                "updated_at": "2025-10-08T12:00:00"
            }
        }


class UserInDB(User):
    """User model as stored in database (includes hashed_password)."""
    pass


class UserResponse(BaseModel):
    """User response model (excludes sensitive data)."""

    id: str
    email: EmailStr
    first_name: str
    last_name: str
    plan: str
    is_verified: bool
    created_at: datetime

    class Config:
        json_schema_extra = {
            "example": {
                "id": "507f1f77bcf86cd799439011",
                "email": "user@example.com",
                "first_name": "John",
                "last_name": "Doe",
                "plan": "free",
                "is_verified": True,
                "created_at": "2025-10-08T12:00:00"
            }
        }
