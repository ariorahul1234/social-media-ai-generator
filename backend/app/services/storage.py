"""Private object storage abstraction.

* ``LocalStorage`` keeps files in a private directory on the API/worker host
  (never served statically — media is only returned through authorized API
  endpoints).
* ``S3Storage`` works with AWS S3, Supabase Storage (S3 protocol), Cloudflare
  R2, MinIO and other S3-compatible services. The bucket must be private.

Keys are always generated server-side: ``users/{owner_id}/videos/{video_id}/...``
"""

from __future__ import annotations

import shutil
from functools import lru_cache
from pathlib import Path
from typing import Protocol

from app.core.config import get_settings


class StorageError(Exception):
    pass


class Storage(Protocol):
    def put_file(self, key: str, src: Path, content_type: str) -> None: ...
    def download_to(self, key: str, dest: Path) -> Path: ...
    def read_bytes(self, key: str) -> bytes: ...
    def exists(self, key: str) -> bool: ...
    def delete_prefix(self, prefix: str) -> None: ...


class LocalStorage:
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        path = (self.root / key).resolve()
        if self.root != path and self.root not in path.parents:
            raise StorageError("Invalid storage key.")
        return path

    def put_file(self, key: str, src: Path, content_type: str) -> None:  # noqa: ARG002
        dest = self._path(key)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)

    def download_to(self, key: str, dest: Path) -> Path:
        src = self._path(key)
        if not src.is_file():
            raise StorageError("Stored object is missing.")
        shutil.copyfile(src, dest)
        return dest

    def read_bytes(self, key: str) -> bytes:
        src = self._path(key)
        if not src.is_file():
            raise StorageError("Stored object is missing.")
        return src.read_bytes()

    def exists(self, key: str) -> bool:
        return self._path(key).is_file()

    def delete_prefix(self, prefix: str) -> None:
        target = self._path(prefix.rstrip("/"))
        if target == self.root:
            raise StorageError("Refusing to delete the storage root.")
        if target.is_dir():
            shutil.rmtree(target, ignore_errors=True)
        elif target.is_file():
            target.unlink(missing_ok=True)


class S3Storage:
    def __init__(self) -> None:
        import boto3  # imported lazily so local dev does not need AWS config

        s = get_settings()
        self.bucket = s.s3_bucket
        self.client = boto3.client(
            "s3",
            endpoint_url=s.s3_endpoint_url or None,
            region_name=s.s3_region or None,
            aws_access_key_id=s.s3_access_key_id or None,
            aws_secret_access_key=s.s3_secret_access_key or None,
        )

    def put_file(self, key: str, src: Path, content_type: str) -> None:
        self.client.upload_file(str(src), self.bucket, key, ExtraArgs={"ContentType": content_type})

    def download_to(self, key: str, dest: Path) -> Path:
        try:
            self.client.download_file(self.bucket, key, str(dest))
        except Exception as exc:  # botocore raises several types
            raise StorageError("Stored object is missing or unreachable.") from exc
        return dest

    def read_bytes(self, key: str) -> bytes:
        try:
            obj = self.client.get_object(Bucket=self.bucket, Key=key)
            return obj["Body"].read()
        except Exception as exc:
            raise StorageError("Stored object is missing or unreachable.") from exc

    def exists(self, key: str) -> bool:
        try:
            self.client.head_object(Bucket=self.bucket, Key=key)
            return True
        except Exception:
            return False

    def delete_prefix(self, prefix: str) -> None:
        prefix = prefix.rstrip("/") + "/"
        paginator = self.client.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=self.bucket, Prefix=prefix):
            keys = [{"Key": o["Key"]} for o in page.get("Contents", [])]
            if keys:
                self.client.delete_objects(Bucket=self.bucket, Delete={"Objects": keys})


@lru_cache
def get_storage() -> Storage:
    s = get_settings()
    if s.storage_backend == "s3":
        return S3Storage()
    return LocalStorage(s.storage_dir)


def video_prefix(owner_id: str, video_id: str) -> str:
    return f"users/{owner_id}/videos/{video_id}"
