"""Local and S3-backed storage for generated job artifacts."""
from __future__ import annotations

import asyncio
import logging
import os
import shutil
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Any

from converter.app import settings

logger = logging.getLogger("converter.storage")


@dataclass(frozen=True)
class StorageEntry:
    key: str
    size: int
    last_modified: datetime | None = None


def _key_parts(key: str, *, allow_empty: bool = False) -> tuple[str, ...]:
    raw = key.replace("\\", "/")
    if raw.startswith("/") or (len(raw) > 1 and raw[1] == ":"):
        raise ValueError(f"Invalid storage key: {key!r}")
    normalized = raw.strip("/")
    if not normalized and allow_empty:
        return ()
    path = PurePosixPath(normalized)
    if not normalized or path.is_absolute() or any(part in (".", "..") for part in raw.split("/")):
        raise ValueError(f"Invalid storage key: {key!r}")
    return path.parts


class LocalStorage:
    """Filesystem-backed object storage rooted at a dedicated data directory."""

    durable = False

    def __init__(self, root: str | Path | None = None):
        self.root = Path(root or settings.DATA_DIR / "storage").resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str, *, allow_empty: bool = False) -> Path:
        path = self.root.joinpath(*_key_parts(key, allow_empty=allow_empty))
        resolved = path.resolve()
        if resolved != self.root and self.root not in resolved.parents:
            raise ValueError(f"Storage key escapes root: {key!r}")
        return path

    def put_bytes(self, key: str, content: bytes) -> None:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)

    def get_bytes(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def list(self, prefix: str = "") -> list[StorageEntry]:
        directory = self._path(prefix, allow_empty=True)
        if not directory.exists():
            return []
        paths = [directory] if directory.is_file() else directory.rglob("*")
        entries = []
        for path in paths:
            if path.is_file() and not path.is_symlink():
                stat = path.stat()
                entries.append(StorageEntry(
                    key=path.relative_to(self.root).as_posix(),
                    size=stat.st_size,
                    last_modified=datetime.fromtimestamp(stat.st_mtime),
                ))
        return sorted(entries, key=lambda entry: entry.key)

    def delete_prefix(self, prefix: str) -> int:
        path = self._path(prefix)
        if path.is_symlink():
            path.unlink()
            return 1
        if path.is_file():
            path.unlink()
            return 1
        if not path.is_dir():
            return 0
        count = sum(1 for child in path.rglob("*") if child.is_file() and not child.is_symlink())
        shutil.rmtree(path)
        return count

    def upload_dir(self, local_dir: str | Path, prefix: str) -> int:
        source = Path(local_dir)
        base = _key_parts(prefix)
        count = 0
        for path in source.rglob("*"):
            if path.is_file() and not path.is_symlink():
                key = "/".join((*base, *path.relative_to(source).parts))
                self.put_bytes(key, path.read_bytes())
                count += 1
        return count

    def describe(self) -> dict[str, Any]:
        return {"backend": "local", "durable": False, "root": str(self.root)}


class S3Storage:
    """S3-compatible durable storage, initialized only when explicitly selected."""

    durable = True

    def __init__(self):
        self.bucket = os.environ.get("A2J_S3_BUCKET", "").strip()
        if not self.bucket:
            raise ValueError("A2J_S3_BUCKET is required when A2J_STORAGE_BACKEND=s3")
        try:
            import boto3
        except ImportError as exc:
            raise RuntimeError(
                "S3 storage requires boto3; install it with 'pip install boto3'"
            ) from exc

        region = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION")
        endpoint = os.environ.get("A2J_S3_ENDPOINT", "").strip() or None
        self.client = boto3.client("s3", region_name=region, endpoint_url=endpoint)

    def put_bytes(self, key: str, content: bytes) -> None:
        self.client.put_object(Bucket=self.bucket, Key="/".join(_key_parts(key)), Body=content)

    def get_bytes(self, key: str) -> bytes:
        response = self.client.get_object(Bucket=self.bucket, Key="/".join(_key_parts(key)))
        return response["Body"].read()

    def list(self, prefix: str = "") -> list[StorageEntry]:
        parts = _key_parts(prefix, allow_empty=True)
        normalized = "/".join(parts)
        paginator = self.client.get_paginator("list_objects_v2")
        entries = []
        for page in paginator.paginate(Bucket=self.bucket, Prefix=normalized):
            for item in page.get("Contents", []):
                if normalized and item["Key"] != normalized and not item["Key"].startswith(f"{normalized}/"):
                    continue
                entries.append(StorageEntry(
                    key=item["Key"],
                    size=item["Size"],
                    last_modified=item.get("LastModified"),
                ))
        return entries

    def delete_prefix(self, prefix: str) -> int:
        parts = _key_parts(prefix)
        normalized = "/".join(parts)
        paginator = self.client.get_paginator("list_objects_v2")
        keys = []
        for page in paginator.paginate(Bucket=self.bucket, Prefix=normalized):
            keys.extend(
                item["Key"]
                for item in page.get("Contents", [])
                if item["Key"] == normalized or item["Key"].startswith(f"{normalized}/")
            )
        for offset in range(0, len(keys), 1000):
            batch = keys[offset:offset + 1000]
            self.client.delete_objects(
                Bucket=self.bucket,
                Delete={"Objects": [{"Key": key} for key in batch], "Quiet": True},
            )
        return len(keys)

    def upload_dir(self, local_dir: str | Path, prefix: str) -> int:
        source = Path(local_dir)
        base = _key_parts(prefix)
        count = 0
        for path in source.rglob("*"):
            if path.is_file() and not path.is_symlink():
                key = "/".join((*base, *path.relative_to(source).parts))
                self.client.upload_file(str(path), self.bucket, key)
                count += 1
        return count

    def describe(self) -> dict[str, Any]:
        return {"backend": "s3", "durable": True, "bucket": self.bucket}


_storage: LocalStorage | S3Storage | None = None


def get_storage() -> LocalStorage | S3Storage:
    global _storage
    if _storage is None:
        if settings.STORAGE_BACKEND == "local":
            _storage = LocalStorage()
        elif settings.STORAGE_BACKEND == "s3":
            _storage = S3Storage()
        else:
            raise ValueError(f"Unsupported A2J_STORAGE_BACKEND: {settings.STORAGE_BACKEND!r}")
    return _storage


def cleanup_local_dir(directory: str | Path, max_age_seconds: int) -> int:
    """Remove old direct children of a data directory; return the number removed."""
    root = Path(directory)
    if max_age_seconds <= 0 or not root.is_dir():
        return 0
    cutoff = time.time() - max_age_seconds
    removed = 0
    for path in root.iterdir():
        try:
            if path.lstat().st_mtime >= cutoff:
                continue
            if path.is_symlink() or path.is_file():
                path.unlink()
            elif path.is_dir():
                shutil.rmtree(path)
            else:
                continue
            removed += 1
        except OSError:
            logger.exception("Could not remove expired storage entry %s", path)
    return removed


def run_cleanup() -> dict[str, int]:
    """Apply configured retention periods to uploads and generated outputs."""
    uploads = cleanup_local_dir(
        settings.UPLOAD_DIR,
        settings.UPLOAD_RETENTION_HOURS * 3600,
    )
    outputs = cleanup_local_dir(settings.OUTPUT_DIR, settings.RETENTION_HOURS * 3600)
    if uploads or outputs:
        logger.info("Storage cleanup removed %d uploads and %d output entries", uploads, outputs)
    return {"uploads": uploads, "outputs": outputs}


def start_cleanup_task() -> asyncio.Task[None]:
    """Start periodic local artifact cleanup as an asyncio task."""
    async def cleanup_loop() -> None:
        while True:
            try:
                await asyncio.to_thread(run_cleanup)
            except Exception:
                logger.exception("Storage cleanup failed")
            await asyncio.sleep(max(1, settings.CLEANUP_INTERVAL_MINUTES) * 60)

    return asyncio.create_task(cleanup_loop(), name="storage-cleanup")
