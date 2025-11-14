# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Centralized encryption service for sensitive data.

Provides symmetric encryption using Fernet (AES-128-CBC) for:
- OAuth access/refresh tokens
- WordPress application passwords
- Other sensitive credentials

Key management:
- Uses ENCRYPTION_KEY from environment (.env file)
- Key must be base64-encoded Fernet key
- Generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
"""
import logging
from cryptography.fernet import Fernet

logger = logging.getLogger(__name__)


class EncryptionService:
    """
    Handles encryption and decryption of sensitive data.
    Uses Fernet (symmetric encryption) for secure storage.
    """

    def __init__(self, encryption_key: str):
        """
        Initialize encryption service.

        Args:
            encryption_key: Base64-encoded Fernet key from environment

        Raises:
            ValueError: If key is missing or invalid format
        """
        if not encryption_key:
            raise ValueError("Encryption key is required")

        try:
            self.cipher = Fernet(encryption_key.encode())
        except Exception as e:
            raise ValueError(f"Invalid encryption key format: {e}")

    def encrypt(self, plaintext: str) -> str:
        """
        Encrypt a plaintext string.

        Args:
            plaintext: String to encrypt

        Returns:
            Base64-encoded encrypted string

        Raises:
            Exception: If encryption fails
        """
        try:
            encrypted = self.cipher.encrypt(plaintext.encode())
            return encrypted.decode()
        except Exception as e:
            logger.error(f"Encryption failed: {e}")
            raise

    def decrypt(self, ciphertext: str) -> str:
        """
        Decrypt an encrypted string.

        Args:
            ciphertext: Base64-encoded encrypted string

        Returns:
            Decrypted plaintext string

        Raises:
            Exception: If decryption fails (invalid key or corrupted data)
        """
        try:
            decrypted = self.cipher.decrypt(ciphertext.encode())
            return decrypted.decode()
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            raise


# Singleton instance
_encryption_service: EncryptionService | None = None


def get_encryption_service(encryption_key: str | None = None) -> EncryptionService:
    """
    Get or create encryption service singleton.

    Args:
        encryption_key: Optional encryption key. Required on first call.

    Returns:
        EncryptionService instance

    Raises:
        ValueError: If key not provided and service not initialized
    """
    global _encryption_service

    if _encryption_service is None:
        if not encryption_key:
            raise ValueError("Encryption key required for initialization")
        _encryption_service = EncryptionService(encryption_key)

    return _encryption_service
