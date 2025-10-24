# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""S3/MinIO storage client for file management."""
import uuid
from typing import BinaryIO, Optional

from miniopy_async import Minio
from miniopy_async.error import S3Error

from app.core.config import settings


class S3Client:
    """Async S3/MinIO client wrapper."""

    def __init__(self):
        """Initialize MinIO client."""
        # Parse endpoint URL to extract host and port
        endpoint = settings.S3_ENDPOINT.replace("http://", "").replace("https://", "")

        self.client = Minio(
            endpoint=endpoint,
            access_key=settings.S3_ACCESS_KEY,
            secret_key=settings.S3_SECRET_KEY,
            secure=settings.S3_ENDPOINT.startswith("https://"),
        )
        self.bucket_name = settings.S3_BUCKET_NAME

    async def ensure_bucket_exists(self) -> None:
        """Create bucket if it doesn't exist."""
        try:
            exists = await self.client.bucket_exists(self.bucket_name)
            if not exists:
                await self.client.make_bucket(self.bucket_name)
        except S3Error as e:
            raise Exception(f"Failed to create bucket: {str(e)}")

    def generate_s3_key(self, project_id: str, filename: str) -> str:
        """
        Generate a unique S3 key for a file.

        Format: sources/{project_id}/{uuid}-{filename}

        Args:
            project_id: The project ID
            filename: Original filename

        Returns:
            Unique S3 object key
        """
        unique_id = str(uuid.uuid4())
        # Sanitize filename (remove special chars, keep extension)
        safe_filename = "".join(c for c in filename if c.isalnum() or c in ".-_")
        return f"sources/{project_id}/{unique_id}-{safe_filename}"

    async def upload_file(
        self,
        file_data: BinaryIO,
        s3_key: str,
        content_type: str,
        file_size: int
    ) -> str:
        """
        Upload a file to S3/MinIO.

        Args:
            file_data: File binary data
            s3_key: S3 object key
            content_type: MIME type
            file_size: Size in bytes

        Returns:
            The S3 key of uploaded file

        Raises:
            Exception: If upload fails
        """
        try:
            await self.client.put_object(
                bucket_name=self.bucket_name,
                object_name=s3_key,
                data=file_data,
                length=file_size,
                content_type=content_type,
            )
            return s3_key
        except S3Error as e:
            raise Exception(f"Failed to upload file to S3: {str(e)}")

    async def delete_file(self, s3_key: str) -> None:
        """
        Delete a file from S3/MinIO.

        Args:
            s3_key: S3 object key to delete

        Raises:
            Exception: If deletion fails
        """
        try:
            await self.client.remove_object(
                bucket_name=self.bucket_name,
                object_name=s3_key
            )
        except S3Error as e:
            raise Exception(f"Failed to delete file from S3: {str(e)}")

    async def get_file(self, s3_key: str) -> Optional[bytes]:
        """
        Download a file from S3/MinIO.

        Args:
            s3_key: S3 object key

        Returns:
            File content as bytes or None if not found
        """
        try:
            response = await self.client.get_object(
                bucket_name=self.bucket_name,
                object_name=s3_key
            )
            # Read all data from response
            data = await response.read()
            await response.close()
            await response.release_conn()
            return data
        except S3Error:
            return None

    async def file_exists(self, s3_key: str) -> bool:
        """
        Check if a file exists in S3/MinIO.

        Args:
            s3_key: S3 object key

        Returns:
            True if file exists, False otherwise
        """
        try:
            await self.client.stat_object(
                bucket_name=self.bucket_name,
                object_name=s3_key
            )
            return True
        except S3Error:
            return False


# Global S3 client instance
s3_client = S3Client()
