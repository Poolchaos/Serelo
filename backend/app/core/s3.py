# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""S3/MinIO storage client for file management."""
import uuid
from datetime import timedelta
from typing import BinaryIO, Optional

import aiohttp
from miniopy_async import Minio as AsyncMinio
from miniopy_async.error import S3Error
from minio import Minio as SyncMinio  # Sync client for presigned URLs

from app.core.config import settings


class S3Client:
    """Async S3/MinIO client wrapper."""

    def __init__(self):
        """Initialize MinIO client."""
        # Parse endpoint URL to extract host and port
        endpoint = settings.S3_ENDPOINT.replace("http://", "").replace("https://", "")

        # Async client for actual S3 operations (uses internal Docker network)
        self.client = AsyncMinio(
            endpoint=endpoint,
            access_key=settings.S3_ACCESS_KEY,
            secret_key=settings.S3_SECRET_KEY,
            secure=settings.S3_ENDPOINT.startswith("https://"),
        )
        self.bucket_name = settings.S3_BUCKET_NAME

        # Sync client using public endpoint for presigned URLs only
        # Region must be specified to avoid network calls for region discovery
        # No network calls are made - just generates signed URL strings
        public_endpoint = settings.S3_PUBLIC_ENDPOINT.replace("http://", "").replace("https://", "")
        self.presign_client = SyncMinio(
            endpoint=public_endpoint,
            access_key=settings.S3_ACCESS_KEY,
            secret_key=settings.S3_SECRET_KEY,
            secure=settings.S3_PUBLIC_ENDPOINT.startswith("https://"),
            region="us-east-1",  # MinIO default region - prevents network discovery
        )

    async def ensure_bucket_exists(self) -> None:
        """Create bucket if it doesn't exist, with private access policy."""
        import json
        try:
            exists = await self.client.bucket_exists(self.bucket_name)
            if not exists:
                await self.client.make_bucket(self.bucket_name)
                # RT-29: Set private bucket policy to deny anonymous access
                private_policy = json.dumps({
                    "Version": "2012-10-17",
                    "Statement": [{
                        "Sid": "DenyPublicAccess",
                        "Effect": "Deny",
                        "Principal": "*",
                        "Action": ["s3:GetObject"],
                        "Resource": [f"arn:aws:s3:::{self.bucket_name}/*"]
                    }]
                })
                await self.client.set_bucket_policy(self.bucket_name, private_policy)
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
            async with aiohttp.ClientSession() as session:
                response = await self.client.get_object(
                    bucket_name=self.bucket_name,
                    object_name=s3_key,
                    session=session
                )
                # The response from miniopy_async is an aiohttp response
                # Read the response content
                data = await response.read()
                return data
        except S3Error:
            return None
        except Exception as e:
            # Log error but return None for file not found scenarios
            print(f"Error downloading file {s3_key}: {str(e)}")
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

    async def get_presigned_url(
        self,
        s3_key: str,
        filename: str,
        expires: timedelta = timedelta(hours=1)
    ) -> str:
        """
        Generate a presigned URL for downloading a file.

        Args:
            s3_key: S3 object key
            filename: Original filename (used by frontend for download attribute)
            expires: URL expiration time (default 1 hour)

        Returns:
            Presigned URL string (using public endpoint for browser access)
        """
        # Use sync presign_client with public endpoint (localhost:9000)
        # This generates a signed URL without making network calls
        url = self.presign_client.presigned_get_object(
            bucket_name=self.bucket_name,
            object_name=s3_key,
            expires=expires,
        )
        return url


# Global S3 client instance
s3_client = S3Client()
