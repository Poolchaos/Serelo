# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Tests for encryption service."""
import pytest
from app.core.encryption import EncryptionService, get_encryption_service
from cryptography.fernet import Fernet


class TestEncryptionService:
    """Test encryption and decryption of sensitive data."""

    def test_encrypt_decrypt(self):
        """Test basic encryption and decryption."""
        # Generate a test key
        key = Fernet.generate_key().decode()
        service = EncryptionService(key)

        plaintext = "MySecretPassword123!"
        encrypted = service.encrypt(plaintext)
        decrypted = service.decrypt(encrypted)

        assert decrypted == plaintext
        assert encrypted != plaintext
        assert encrypted.startswith("gAAAAA")  # Fernet token format

    def test_encrypt_wordpress_password(self):
        """Test encrypting a WordPress application password."""
        key = Fernet.generate_key().decode()
        service = EncryptionService(key)

        # Example WordPress application password format
        wp_password = "abcd 1234 EFGH 5678 ijkl 9012"
        encrypted = service.encrypt(wp_password)
        decrypted = service.decrypt(encrypted)

        assert decrypted == wp_password

    def test_invalid_key_raises_error(self):
        """Test that invalid key raises ValueError."""
        with pytest.raises(ValueError, match="Invalid encryption key"):
            EncryptionService("not-a-valid-key")

    def test_missing_key_raises_error(self):
        """Test that missing key raises ValueError."""
        with pytest.raises(ValueError, match="Encryption key is required"):
            EncryptionService("")

    def test_decrypt_invalid_ciphertext(self):
        """Test that decrypting invalid ciphertext raises error."""
        key = Fernet.generate_key().decode()
        service = EncryptionService(key)

        with pytest.raises(Exception):
            service.decrypt("invalid-ciphertext")

    def test_decrypt_with_wrong_key(self):
        """Test that decrypting with wrong key fails."""
        key1 = Fernet.generate_key().decode()
        key2 = Fernet.generate_key().decode()

        service1 = EncryptionService(key1)
        service2 = EncryptionService(key2)

        encrypted = service1.encrypt("secret")

        with pytest.raises(Exception):
            service2.decrypt(encrypted)

    def test_get_encryption_service_singleton(self):
        """Test that get_encryption_service returns singleton."""
        key = Fernet.generate_key().decode()

        service1 = get_encryption_service(key)
        service2 = get_encryption_service()  # Should return same instance

        assert service1 is service2

    def test_empty_string_encryption(self):
        """Test encrypting empty string."""
        key = Fernet.generate_key().decode()
        service = EncryptionService(key)

        encrypted = service.encrypt("")
        decrypted = service.decrypt(encrypted)

        assert decrypted == ""

    def test_unicode_encryption(self):
        """Test encrypting unicode characters."""
        key = Fernet.generate_key().decode()
        service = EncryptionService(key)

        plaintext = "🔐 Sëcrét Pàsswørd 密码"
        encrypted = service.encrypt(plaintext)
        decrypted = service.decrypt(encrypted)

        assert decrypted == plaintext
