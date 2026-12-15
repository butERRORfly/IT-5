from collections.abc import Iterator

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from backend.src.application.exceptions.object_storage import ObjectStorageUnavailable
from backend.src.application.ports.object_storage_repository import ObjectMetadata, ObjectStorageABC


class S3ObjectStorage(ObjectStorageABC):
    def __init__(
            self,
            endpoint_url: str,
            bucket: str,
            access_key_id: str,
            secret_access_key: str,
    ) -> None:
        self._bucket = bucket
        self._client = boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            aws_access_key_id=access_key_id,
            aws_secret_access_key=secret_access_key,
            region_name="us-east-1",
            config=Config(
                signature_version="s3v4",
                s3={"addressing_style": "path"},
                connect_timeout=3,
                read_timeout=10,
            ),
        )

    def check_bucket(self) -> None:
        try:
            self._client.head_bucket(Bucket=self._bucket)
        except (BotoCoreError, ClientError) as exc:
            raise ObjectStorageUnavailable() from exc

    def put(
            self, key: str, content: bytes, content_type: str, *, metadata: dict[str, str] | None = None,
    ) -> None:
        try:
            self._client.put_object(
                Bucket=self._bucket,
                Key=key,
                Body=content,
                ContentType=content_type,
                Metadata=metadata or {},
            )
        except (BotoCoreError, ClientError) as exc:
            raise ObjectStorageUnavailable() from exc

    def delete(self, key: str) -> None:
        try:
            self._client.delete_object(Bucket=self._bucket, Key=key)
        except (BotoCoreError, ClientError) as exc:
            raise ObjectStorageUnavailable() from exc

    def get(self, key: str) -> bytes:
        try:
            response = self._client.get_object(Bucket=self._bucket, Key=key)
            with response["Body"] as body:
                return body.read()
        except (BotoCoreError, ClientError) as exc:
            raise ObjectStorageUnavailable() from exc

    def get_metadata(self, key: str) -> ObjectMetadata | None:
        try:
            response = self._client.head_object(Bucket=self._bucket, Key=key)
        except ClientError as exc:
            if exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode") == 404:
                return None
            raise ObjectStorageUnavailable() from exc
        except BotoCoreError as exc:
            raise ObjectStorageUnavailable() from exc

        return ObjectMetadata(
            content_type=response.get("ContentType", "application/octet-stream"),
            size_bytes=response["ContentLength"],
            attributes=response.get("Metadata", {}),
        )

    def list_keys(self, prefix: str) -> Iterator[str]:
        try:
            pages = self._client.get_paginator("list_objects_v2").paginate(Bucket=self._bucket, Prefix=prefix)
            for page in pages:
                for item in page.get("Contents", []):
                    yield item["Key"]
        except (BotoCoreError, ClientError) as exc:
            raise ObjectStorageUnavailable() from exc
