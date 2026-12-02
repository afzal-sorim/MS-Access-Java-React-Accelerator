"""Storage abstraction for uploads and generated job artifacts.

* ``LocalStorage`` - local disk (development, single VM).
* ``S3Storage``    - AWS S3, MinIO, or Google Cloud Storage through its
  S3-compatible XML API (set ``A2J_S3_ENDPOINT_URL=https://storage.googleapis.com``
  with HMAC keys). Requires ``boto3``.

The pipeline still works in a local scratch directory (generators and build
tools need a real filesystem); finished job outputs are synced to the
configured durable store, and a retention policy removes old files from both.

Env:
    A2J_STORAGE_BACKEND   local | s3                      (default local)
    A2J_S3_BUCKET, A2J_S3_PREFIX, A2J_S3_ENDPOINT_URL, A2J_S3_REGION
    A2J_RETENTION_HOURS   delete job files older than N hours (0 = keep forever)
"""
from __future__ import annotations

import asyncio
import logging
import os
import shutil
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

logger = logging.getLogger("converter.storage")


@dataclass
class ObjectInfo:
    key: str
    size: int
    modified: float  # epoch seconds


class Storage(ABC):
    #: True when data survives a process/container restart (e.g. S3).
    durable: bool = False

    @abstractmethod
    def put_bytes(self, key: str, data: bytes) -> None: ...

    @abstractmethod
    def get_bytes(self, key: str) -> bytes: ...

    @abstractmethod
    def exists(self, key: str) -> bool: ...

    @abstractmethod
    def delete(self, key: str) -> None: ...

    @abstractmethod
    def list(self, prefix: str = "") -> list[ObjectInfo]: ...

    @abstractmethod
    def describe(self) -> dict: ...

    # -------- helpers built on the primitives
    def put_file(self, key: str, path: Path) -> None:
        self.put_bytes(key, Path(path).read_bytes())

    def delete_prefix(self, prefix: str) -> int:
        items = self.list(prefix)
        for item in items:
            self.delete(item.key)
        return len(items)

    def upload_dir(self, local_dir: Path, prefix: str) -> int:
        local_dir = Path(local_dir)
        count = 0
        for f in local_dir.rglob("*"):
            if f.is_file() and "node_modules" not in f.parts:
                self.put_file(f"{prefix.rstrip('/')}/{f.relative_to(local_dir).as_posix()}", f)
                count += 1
        logger.info("Uploaded %d file(s) from %s to %s", count, local_dir, prefix)
        return count

    def download_dir(self, prefix: str, local_dir: Path) -> int:
        prefix = prefix.rstrip("/") + "/"
        items = self.list(prefix)
        for item in items:
            target = Path(local_dir) / item.key[len(prefix):]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(self.get_bytes(item.key))
        return len(items)

    def delete_older_than(self, prefix: str, max_age_seconds: float) -> int:
        cutoff = time.time() - max_age_seconds
        old = [i for i in self.list(prefix) if i.modified < cutoff]
        for item in old:
            self.delete(item.key)
        return len(old)


def _safe_key(key: str) -> str:
    key = key.replace("\\", "/").lstrip("/")
    if any(part == ".." for part in key.split("/")):
        raise ValueError(f"Invalid storage key: {key!r}")
    return key


class LocalStorage(Storage):
    durable = False

    def __init__(self, root: Path):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        return self.root / _safe_key(key)

    def put_bytes(self, key: str, data: bytes) -> None:
        p = self._path(key)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)

    def get_bytes(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def exists(self, key: str) -> bool:
        return self._path(key).is_file()

    def delete(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)

    def list(self, prefix: str = "") -> list[ObjectInfo]:
        base = self._path(prefix) if prefix else self.root
        if base.is_file():
            files: Iterable[Path] = [base]
        elif base.is_dir():
            files = (f for f in base.rglob("*") if f.is_file())
        else:  # partial-name prefix, e.g. "outputs/ab"
            want = _safe_key(prefix)
            files = (f for f in self.root.rglob("*")
                     if f.is_file() and f.relative_to(self.root).as_posix().startswith(want))
        out = []
        for f in files:
            st = f.stat()
            out.append(ObjectInfo(f.relative_to(self.root).as_posix(), st.st_size, st.st_mtime))
        return out

    def describe(self) -> dict:
        return {"backend": "local", "root": str(self.root), "durable": self.durable}


class S3Storage(Storage):
    durable = True

    def __init__(self, bucket: str, prefix: str = "", endpoint_url: Optional[str] = None,
                 region: Optional[str] = None, client=None):
        if not bucket:
            raise ValueError("A2J_S3_BUCKET is required for the s3 storage backend")
        self.bucket = bucket
        self.prefix = prefix.strip("/")
        self.endpoint_url = endpoint_url
        if client is None:
            import boto3  # optional dependency

            client = boto3.client("s3", endpoint_url=endpoint_url or None, region_name=region or None)
        self.client = client

    def _key(self, key: str) -> str:
        key = _safe_key(key)
        return f"{self.prefix}/{key}" if self.prefix else key

    def _strip(self, full: str) -> str:
        return full[len(self.prefix) + 1:] if self.prefix else full

    def put_bytes(self, key: str, data: bytes) -> None:
        self.client.put_object(Bucket=self.bucket, Key=self._key(key), Body=data)

    def get_bytes(self, key: str) -> bytes:
        return self.client.get_object(Bucket=self.bucket, Key=self._key(key))["Body"].read()

    def exists(self, key: str) -> bool:
        try:
            self.client.head_object(Bucket=self.bucket, Key=self._key(key))
            return True
        except Exception:
            return False

    def delete(self, key: str) -> None:
        self.client.delete_object(Bucket=self.bucket, Key=self._key(key))

    def list(self, prefix: str = "") -> list[ObjectInfo]:
        out: list[ObjectInfo] = []
        paginator = self.client.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=self.bucket, Prefix=self._key(prefix) if prefix else self.prefix):
            for obj in page.get("Contents", []) or []:
                out.append(ObjectInfo(self._strip(obj["Key"]), obj["Size"], obj["LastModified"].timestamp()))
        return out

    def describe(self) -> dict:
        return {"backend": "s3", "bucket": self.bucket, "prefix": self.prefix,
                "endpoint": self.endpoint_url, "durable": self.durable}


# ------------------------------------------------------------------ factory

_storage: Optional[Storage] = None


def get_storage() -> Storage:
    global _storage
    if _storage is None:
        from converter.app import settings

        if settings.STORAGE_BACKEND == "s3":
            _storage = S3Storage(
                bucket=os.environ.get("A2J_S3_BUCKET", ""),
                prefix=os.environ.get("A2J_S3_PREFIX", "access2java"),
                endpoint_url=os.environ.get("A2J_S3_ENDPOINT_URL"),
                region=os.environ.get("A2J_S3_REGION"),
            )
        else:
            _storage = LocalStorage(settings.DATA_DIR / "storage")
        logger.info("Storage backend: %s", _storage.describe())
    return _storage


def set_storage(storage: Optional[Storage]) -> None:
    global _storage
    _storage = storage


# ------------------------------------------------------------------ retention

def _is_active(job_id: str) -> bool:
    try:
        from converter.app.jobs.queue import get_job_queue

        job = get_job_queue().get(job_id)
        return bool(job and not job.status.terminal)
    except Exception:
        return False


def _job_id_from_name(name: str) -> str:
    # outputs/<id>, outputs/<id>.zip, outputs/<id>_removed, uploads/<id>_x.accdb,
    # uploads/local-<id>, uploads/vba-<id>, uploads/merge-<id>
    for p in ("local-", "vba-", "merge-"):
        if name.startswith(p):
            name = name[len(p):]
    return name.split("_", 1)[0].split(".", 1)[0]


def cleanup_local_dir(directory: Path, max_age_seconds: float) -> int:
    """Remove top-level entries in *directory* not modified within the window."""
    if not directory.is_dir():
        return 0
    cutoff = time.time() - max_age_seconds
    removed = 0
    for entry in directory.iterdir():
        try:
            if entry.stat().st_mtime >= cutoff or _is_active(_job_id_from_name(entry.name)):
                continue
            if entry.is_dir():
                shutil.rmtree(entry, ignore_errors=True)
            else:
                entry.unlink(missing_ok=True)
            removed += 1
        except OSError as e:
            logger.debug("cleanup skip %s: %s", entry, e)
    return removed


def run_cleanup(retention_hours: Optional[int] = None) -> dict:
    from converter.app import settings

    hours = settings.RETENTION_HOURS if retention_hours is None else retention_hours
    upload_hours = settings.UPLOAD_RETENTION_HOURS if retention_hours is None else retention_hours
    result: dict = {}
    if upload_hours > 0:
        result["uploads"] = cleanup_local_dir(settings.UPLOAD_DIR, upload_hours * 3600)
    if hours <= 0:
        if not result:
            return {"skipped": True}
        if any(v for v in result.values()):
            logger.info("Upload retention cleanup (%dh): %s", upload_hours, result)
        return result
    max_age = hours * 3600
    result["outputs"] = cleanup_local_dir(settings.OUTPUT_DIR, max_age)
    if "uploads" not in result:
        result["uploads"] = cleanup_local_dir(settings.UPLOAD_DIR, max_age)
    storage = get_storage()
    if storage.durable:
        result["remote"] = storage.delete_older_than("outputs/", max_age)
    if any(v for v in result.values()):
        logger.info("Retention cleanup (%dh): %s", hours, result)
    return result


def start_cleanup_task() -> Optional[asyncio.Task]:
    from converter.app import settings

    if settings.RETENTION_HOURS <= 0 and settings.UPLOAD_RETENTION_HOURS <= 0:
        return None

    async def _loop():
        while True:
            try:
                await asyncio.to_thread(run_cleanup)
            except Exception:
                logger.exception("Retention cleanup failed")
            await asyncio.sleep(max(1, settings.CLEANUP_INTERVAL_MINUTES) * 60)

    return asyncio.create_task(_loop(), name="storage-cleanup")
