"""
MongoDB connection and User repository for authentication.

This module provides a drop-in replacement for the SQLAlchemy-based
UserRepository, connecting to MongoDB Atlas for user persistence.
All other database operations (jobs, extraction data, etc.) continue
to use the existing SQLite/PostgreSQL layer in database.py.

Collections created:
  - users  (unique index on email, index on provider_user_id)
"""
from __future__ import annotations

import os
import sys
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional, List
from uuid import uuid4

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

# Load .env file automatically so MONGODB_URI is available in all contexts/scripts
def _load_env():
    root_env = Path(__file__).resolve().parents[4] / ".env"
    converter_env = Path(__file__).resolve().parents[3] / ".env"
    for env_path in (root_env, converter_env):
        if env_path.exists():
            try:
                for line in env_path.read_text(encoding="utf-8").splitlines():
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if "=" in line:
                        key, val = line.split("=", 1)
                        key = key.strip()
                        val = val.strip().strip("'\"")
                        if key and key not in os.environ:
                            os.environ[key] = val
            except Exception:
                pass

_load_env()

logger = logging.getLogger("converter.auth.mongo")

# ---------------------------------------------------------------------------
# Document-level helpers
# ---------------------------------------------------------------------------

class MongoUser:
    """
    A plain Python object that mirrors the SQLAlchemy UserModel interface
    so that router.py needs zero changes.

    Fields match UserModel exactly:
        id, email, name, hashed_password, auth_provider,
        provider_user_id, profile_image, is_active, is_verified,
        created_at, updated_at
    """
    __slots__ = (
        "id", "email", "name", "hashed_password",
        "auth_provider", "provider_user_id", "profile_image",
        "is_active", "is_verified", "created_at", "updated_at",
    )

    def __init__(
        self,
        *,
        id: Optional[str] = None,
        email: str,
        name: str,
        hashed_password: Optional[str] = None,
        auth_provider: str = "LOCAL",
        provider_user_id: Optional[str] = None,
        profile_image: Optional[str] = None,
        is_active: bool = True,
        is_verified: bool = False,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
    ):
        self.id = id or str(uuid4())
        self.email = email
        self.name = name
        self.hashed_password = hashed_password
        self.auth_provider = auth_provider
        self.provider_user_id = provider_user_id
        self.profile_image = profile_image
        self.is_active = is_active
        self.is_verified = is_verified
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()

    def to_doc(self) -> dict:
        """Convert to a MongoDB document dict."""
        return {
            "_id": self.id,
            "email": self.email,
            "name": self.name,
            "hashed_password": self.hashed_password,
            "auth_provider": self.auth_provider,
            "provider_user_id": self.provider_user_id,
            "profile_image": self.profile_image,
            "is_active": self.is_active,
            "is_verified": self.is_verified,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_doc(cls, doc: dict) -> "MongoUser":
        """Construct a MongoUser from a MongoDB document."""
        return cls(
            id=str(doc["_id"]),
            email=doc["email"],
            name=doc.get("name", ""),
            hashed_password=doc.get("hashed_password"),
            auth_provider=doc.get("auth_provider", "LOCAL"),
            provider_user_id=doc.get("provider_user_id"),
            profile_image=doc.get("profile_image"),
            is_active=doc.get("is_active", True),
            is_verified=doc.get("is_verified", False),
            created_at=doc.get("created_at"),
            updated_at=doc.get("updated_at"),
        )


# ---------------------------------------------------------------------------
# Connection management
# ---------------------------------------------------------------------------

_client: Optional[AsyncIOMotorClient] = None
_db: Optional[AsyncIOMotorDatabase] = None
_mongo_available: Optional[bool] = None


def _mongo_is_required() -> bool:
    return os.environ.get("MONGODB_REQUIRED", "").strip().lower() in {"1", "true", "yes", "on"}


async def get_mongo_db() -> Optional[AsyncIOMotorDatabase]:
    """Return (and lazily create) the Motor database instance, or None if unavailable."""
    global _client, _db, _mongo_available
    if _db is not None:
        return _db
    if _mongo_available is False:
        return None

    uri = os.environ.get("MONGODB_URI")
    db_name = os.environ.get("MONGODB_DATABASE", "access2java")

    if not uri:
        print("\n" + "="*70)
        print(" [MongoDB Connection Notice] MONGODB_URI environment variable is NOT set.")
        if _mongo_is_required():
            print(" Status: MongoDB is required; application startup must fail.")
        else:
            print(" Status: MongoDB is disabled. Using local SQLite fallback for users.")
        print(" To enable MongoDB, set MONGODB_URI in your environment or .env file.")
        print("="*70 + "\n")
        if _mongo_is_required():
            raise RuntimeError("MONGODB_REQUIRED is enabled but MONGODB_URI is not set.")
        logger.warning("MONGODB_URI is not set; MongoDB is disabled and the local SQLite user store is active.")
        _mongo_available = False
        return None

    required = _mongo_is_required()
    masked_uri = uri.split("@")[-1] if "@" in uri else uri
    print("\n" + "="*70)
    print(f" [MongoDB Connection] Attempting connection to MongoDB...")
    print(f" • Host/URI target: ...{masked_uri}")
    print(f" • Database name:   {db_name}")
    print("="*70)
    logger.info("Connecting to MongoDB at URI: ...%s (db: %s)", masked_uri, db_name)

    try:
        start_time = datetime.utcnow()
        _client = AsyncIOMotorClient(uri, serverSelectionTimeoutMS=10000)
        # Verify connectivity
        await _client.admin.command("ping")
        latency_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
        
        print("="*70)
        print(f" [MongoDB Connection SUCCESS]")
        print(f" • Status:        CONNECTED ✓")
        print(f" • Ping Latency:  {latency_ms:.1f} ms")
        print(f" • Database:      {db_name}")
        print("="*70 + "\n")
        logger.info("MongoDB connection established successfully (ping latency: %.1fms)", latency_ms)
        
        _db = _client[db_name]
        await _ensure_indexes(_db)
        _mongo_available = True
        return _db
    except Exception as e:
        err_type = type(e).__name__
        print("="*70)
        print(f" [MongoDB Connection FAILED]")
        print(f" • Status:        NOT CONNECTED ✗")
        print(f" • Error Type:    {err_type}")
        print(f" • Error Details: {e}")
        print(f" • Target URI:    ...{masked_uri}")
        if required:
            print(" • Fallback:      Disabled because MONGODB_REQUIRED is enabled.")
        else:
            print(" • Fallback:      Automatically falling back to local SQLite user store.")
        print(" • Troubleshooting Tips:")
        print("   1. Check if MongoDB server / Atlas cluster is running and reachable.")
        print("   2. Verify credentials and MONGODB_URI format in environment / .env.")
        print("   3. Check IP whitelist / firewall rules (MongoDB Atlas requires whitelisting).")
        print("="*70 + "\n")
        if _client is not None:
            _client.close()
            _client = None
            _db = None
        _mongo_available = False
        if required:
            logger.error("MongoDB is required but its connection check failed [%s: %s].", err_type, e)
            raise RuntimeError(
                "MONGODB_REQUIRED is enabled, but MongoDB connection verification failed."
            ) from e
        logger.warning("MongoDB connection failed [%s: %s]. Falling back to local SQLite user store.", err_type, e)
        return None


async def close_mongo() -> None:
    """Close the MongoDB connection."""
    global _client, _db, _mongo_available
    if _client:
        _client.close()
        _client = None
        _db = None
        _mongo_available = None
        logger.info("MongoDB connection closed.")


async def _ensure_indexes(db: AsyncIOMotorDatabase) -> None:
    """Create required indexes on first connect (idempotent)."""
    from pymongo import ASCENDING, DESCENDING, IndexModel
    from converter.app.mongo_repos import ensure_mongo_app_indexes

    users = db["users"]
    await users.create_indexes([
        IndexModel([("email", ASCENDING)], unique=True, name="ix_users_email"),
        IndexModel([("provider_user_id", ASCENDING)], sparse=True, name="ix_users_provider_id"),
        IndexModel([("auth_provider", ASCENDING)], name="ix_users_auth_provider"),
    ])

    sessions = db["sessions"]
    await sessions.create_indexes([
        IndexModel([("user_id", ASCENDING)], name="ix_sessions_user_id"),
        IndexModel([("expires_at", ASCENDING)], name="ix_sessions_expires_at"),
    ])

    auth_events = db["auth_events"]
    await auth_events.create_indexes([
        IndexModel([("user_id", ASCENDING)], name="ix_auth_events_user_id"),
        IndexModel([("timestamp", DESCENDING)], name="ix_auth_events_timestamp"),
    ])
    await auth_events.update_one(
        {"event_type": "SERVER_STARTUP"},
        {"$set": {"timestamp": datetime.utcnow(), "metadata": {"status": "connected"}}},
        upsert=True
    )

    login_logout = db["login_logout_logs"]
    await login_logout.create_indexes([
        IndexModel([("user_id", ASCENDING)], name="ix_login_logout_user_id"),
        IndexModel([("timestamp", DESCENDING)], name="ix_login_logout_timestamp"),
        IndexModel([("action", ASCENDING)], name="ix_login_logout_action"),
    ])

    migration_runs = db["migration_runs"]
    await migration_runs.create_indexes([
        IndexModel([("user_id", ASCENDING)], name="ix_migration_runs_user_id"),
        IndexModel([("timestamp", DESCENDING)], name="ix_migration_runs_timestamp"),
        IndexModel([("status", ASCENDING)], name="ix_migration_runs_status"),
    ])

    await ensure_mongo_app_indexes(db)
    logger.debug("MongoDB indexes ensured on 'users', 'sessions', 'auth_events', and application collections.")


# ---------------------------------------------------------------------------
# Repositories
# ---------------------------------------------------------------------------

class MongoUserRepository:
    """
    Drop-in replacement for UserRepository (SQLAlchemy) that stores users
    in MongoDB.
    """

    def __init__(self, db: AsyncIOMotorDatabase):
        self._col = db["users"]

    # ── create ──────────────────────────────────────────────────────────────

    async def create(self, user: MongoUser) -> MongoUser:
        doc = user.to_doc()
        await self._col.insert_one(doc)
        logger.debug("Created MongoDB user: %s", user.email)
        return user

    # ── read ────────────────────────────────────────────────────────────────

    async def get(self, user_id: str) -> Optional[MongoUser]:
        doc = await self._col.find_one({"_id": user_id})
        return MongoUser.from_doc(doc) if doc else None

    async def get_by_email(self, email: str) -> Optional[MongoUser]:
        doc = await self._col.find_one({"email": email})
        return MongoUser.from_doc(doc) if doc else None

    async def get_by_provider(self, provider: str, provider_user_id: str) -> Optional[MongoUser]:
        doc = await self._col.find_one({
            "auth_provider": provider,
            "provider_user_id": provider_user_id,
        })
        return MongoUser.from_doc(doc) if doc else None

    # ── update ──────────────────────────────────────────────────────────────

    async def update(self, user: MongoUser) -> MongoUser:
        user.updated_at = datetime.utcnow()
        await self._col.replace_one({"_id": user.id}, user.to_doc())
        logger.debug("Updated MongoDB user: %s", user.email)
        return user

    # ── delete ──────────────────────────────────────────────────────────────

    async def delete(self, user_id: str) -> bool:
        result = await self._col.delete_one({"_id": user_id})
        return result.deleted_count > 0


class SQLiteUserRepoAdapter:
    """
    Fallback repository for when MongoDB is unavailable (e.g. IP whitelist / network restriction).
    Uses the local SQLite database.
    """

    async def create(self, user: MongoUser) -> MongoUser:
        from converter.app.database import get_session, UserModel
        async with get_session() as session:
            db_user = UserModel(
                id=user.id,
                email=user.email,
                name=user.name,
                hashed_password=user.hashed_password,
                auth_provider=user.auth_provider,
                provider_user_id=user.provider_user_id,
                profile_image=user.profile_image,
                is_active=user.is_active,
                is_verified=user.is_verified,
            )
            session.add(db_user)
            await session.commit()
            return user

    async def get(self, user_id: str) -> Optional[MongoUser]:
        from converter.app.database import get_session, UserModel
        from sqlalchemy import select
        async with get_session() as session:
            res = await session.execute(select(UserModel).where(UserModel.id == user_id))
            u = res.scalar_one_or_none()
            if not u:
                return None
            return MongoUser(
                id=u.id,
                email=u.email,
                name=u.name,
                hashed_password=u.hashed_password,
                auth_provider=u.auth_provider,
                provider_user_id=u.provider_user_id,
                profile_image=u.profile_image,
                is_active=u.is_active,
                is_verified=u.is_verified,
                created_at=u.created_at,
                updated_at=u.updated_at,
            )

    async def get_by_email(self, email: str) -> Optional[MongoUser]:
        from converter.app.database import get_session, UserModel
        from sqlalchemy import select
        async with get_session() as session:
            res = await session.execute(select(UserModel).where(UserModel.email == email))
            u = res.scalar_one_or_none()
            if not u:
                return None
            return MongoUser(
                id=u.id,
                email=u.email,
                name=u.name,
                hashed_password=u.hashed_password,
                auth_provider=u.auth_provider,
                provider_user_id=u.provider_user_id,
                profile_image=u.profile_image,
                is_active=u.is_active,
                is_verified=u.is_verified,
                created_at=u.created_at,
                updated_at=u.updated_at,
            )

    async def get_by_provider(self, provider: str, provider_user_id: str) -> Optional[MongoUser]:
        from converter.app.database import get_session, UserModel
        from sqlalchemy import select
        async with get_session() as session:
            res = await session.execute(
                select(UserModel).where(
                    UserModel.auth_provider == provider,
                    UserModel.provider_user_id == provider_user_id,
                )
            )
            u = res.scalar_one_or_none()
            if not u:
                return None
            return MongoUser(
                id=u.id,
                email=u.email,
                name=u.name,
                hashed_password=u.hashed_password,
                auth_provider=u.auth_provider,
                provider_user_id=u.provider_user_id,
                profile_image=u.profile_image,
                is_active=u.is_active,
                is_verified=u.is_verified,
                created_at=u.created_at,
                updated_at=u.updated_at,
            )

    async def update(self, user: MongoUser) -> MongoUser:
        from converter.app.database import get_session, UserModel
        from sqlalchemy import select
        async with get_session() as session:
            res = await session.execute(select(UserModel).where(UserModel.id == user.id))
            u = res.scalar_one_or_none()
            if u:
                u.email = user.email
                u.name = user.name
                u.hashed_password = user.hashed_password
                u.auth_provider = user.auth_provider
                u.provider_user_id = user.provider_user_id
                u.profile_image = user.profile_image
                u.is_active = user.is_active
                u.is_verified = user.is_verified
                u.updated_at = datetime.utcnow()
                await session.commit()
            return user

    async def delete(self, user_id: str) -> bool:
        from converter.app.database import get_session, UserModel
        from sqlalchemy import delete
        async with get_session() as session:
            res = await session.execute(delete(UserModel).where(UserModel.id == user_id))
            await session.commit()
            return res.rowcount > 0


# ---------------------------------------------------------------------------
# FastAPI dependency
# ---------------------------------------------------------------------------

async def get_mongo_user_repo():
    """
    FastAPI dependency yielding MongoUserRepository if MongoDB is reachable,
    otherwise falling back to SQLiteUserRepoAdapter seamlessly.
    """
    db = await get_mongo_db()
    if db is not None:
        return MongoUserRepository(db)
    return SQLiteUserRepoAdapter()


async def get_mongo_app_repos():
    """Returns a dict of all MongoDB application repositories if MongoDB is reachable."""
    db = await get_mongo_db()
    if db is None:
        return None
    from converter.app.mongo_repos import (
        MongoJobRepository,
        MongoExtractionRepository,
        MongoIRRepository,
        MongoDependencyGraphRepository,
        MongoSupportabilityRepository,
        MongoBuildLogRepository,
        MongoLLMCacheRepository,
        MongoExternalDependencyRepository,
    )
    return {
        "job_repo": MongoJobRepository(db),
        "extraction_repo": MongoExtractionRepository(db),
        "ir_repo": MongoIRRepository(db),
        "dependency_graph_repo": MongoDependencyGraphRepository(db),
        "supportability_repo": MongoSupportabilityRepository(db),
        "build_log_repo": MongoBuildLogRepository(db),
        "llm_cache_repo": MongoLLMCacheRepository(db),
        "external_dep_repo": MongoExternalDependencyRepository(db),
    }


# ---------------------------------------------------------------------------
# Sessions & Audit Events
# ---------------------------------------------------------------------------

class MongoSession:
    def __init__(
        self,
        *,
        session_id: Optional[str] = None,
        user_id: str,
        user_agent: Optional[str] = None,
        ip_address: Optional[str] = None,
        expires_at: datetime,
        is_active: bool = True,
        created_at: Optional[datetime] = None,
        last_activity: Optional[datetime] = None,
    ):
        self.session_id = session_id or str(uuid4())
        self.user_id = user_id
        self.user_agent = user_agent
        self.ip_address = ip_address
        self.expires_at = expires_at
        self.is_active = is_active
        self.created_at = created_at or datetime.utcnow()
        self.last_activity = last_activity or datetime.utcnow()

    def to_doc(self) -> dict:
        return {
            "_id": self.session_id,
            "session_id": self.session_id,
            "user_id": self.user_id,
            "user_agent": self.user_agent,
            "ip_address": self.ip_address,
            "expires_at": self.expires_at,
            "is_active": self.is_active,
            "created_at": self.created_at,
            "last_activity": self.last_activity,
        }

    @classmethod
    def from_doc(cls, doc: dict) -> "MongoSession":
        return cls(
            session_id=str(doc["_id"]),
            user_id=doc["user_id"],
            user_agent=doc.get("user_agent"),
            ip_address=doc.get("ip_address"),
            expires_at=doc["expires_at"],
            is_active=doc.get("is_active", True),
            created_at=doc.get("created_at"),
            last_activity=doc.get("last_activity"),
        )


class MongoAuthEvent:
    def __init__(
        self,
        *,
        event_id: Optional[str] = None,
        user_id: Optional[str] = None,
        event_type: str,
        timestamp: Optional[datetime] = None,
        metadata: Optional[dict] = None,
    ):
        self.event_id = event_id or str(uuid4())
        self.user_id = user_id
        self.event_type = event_type
        self.timestamp = timestamp or datetime.utcnow()
        self.metadata = metadata or {}

    def to_doc(self) -> dict:
        return {
            "_id": self.event_id,
            "event_id": self.event_id,
            "user_id": self.user_id,
            "event_type": self.event_type,
            "timestamp": self.timestamp,
            "metadata": self.metadata,
        }

    @classmethod
    def from_doc(cls, doc: dict) -> "MongoAuthEvent":
        return cls(
            event_id=str(doc["_id"]),
            user_id=doc.get("user_id"),
            event_type=doc["event_type"],
            timestamp=doc.get("timestamp"),
            metadata=doc.get("metadata", {}),
        )


class MongoLoginLogoutLog:
    def __init__(
        self,
        *,
        log_id: Optional[str] = None,
        user_id: str,
        email: str,
        action: str,  # "LOGIN" or "LOGOUT"
        timestamp: Optional[datetime] = None,
        user_agent: Optional[str] = None,
        ip_address: Optional[str] = None,
    ):
        self.log_id = log_id or str(uuid4())
        self.user_id = user_id
        self.email = email
        self.action = action.upper()
        self.timestamp = timestamp or datetime.utcnow()
        self.user_agent = user_agent
        self.ip_address = ip_address

    def to_doc(self) -> dict:
        return {
            "_id": self.log_id,
            "user_id": self.user_id,
            "email": self.email,
            "action": self.action,
            "timestamp": self.timestamp,
            "user_agent": self.user_agent,
            "ip_address": self.ip_address,
        }

    @classmethod
    def from_doc(cls, doc: dict) -> "MongoLoginLogoutLog":
        return cls(
            log_id=str(doc["_id"]),
            user_id=doc["user_id"],
            email=doc.get("email", ""),
            action=doc["action"],
            timestamp=doc.get("timestamp"),
            user_agent=doc.get("user_agent"),
            ip_address=doc.get("ip_address"),
        )


class MongoSessionRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self._col = db["sessions"]
        self._audit_col = db["auth_events"]
        self._login_logout_col = db["login_logout_logs"]

    async def create_session(self, session: MongoSession) -> MongoSession:
        await self._col.insert_one(session.to_doc())
        return session

    async def get_session(self, session_id: str) -> Optional[MongoSession]:
        doc = await self._col.find_one({"_id": session_id, "is_active": True})
        if not doc:
            return None
        session = MongoSession.from_doc(doc)
        if session.expires_at < datetime.utcnow():
            await self.revoke_session(session_id)
            return None
        return session

    async def revoke_session(self, session_id: str) -> bool:
        res = await self._col.update_one(
            {"_id": session_id},
            {"$set": {"is_active": False}}
        )
        return res.modified_count > 0

    async def log_event(self, event: MongoAuthEvent) -> None:
        await self._audit_col.insert_one(event.to_doc())

    async def log_login_logout(self, log_entry: MongoLoginLogoutLog) -> None:
        await self._login_logout_col.insert_one(log_entry.to_doc())


async def get_mongo_session_repo():
    db = await get_mongo_db()
    if db is not None:
        return MongoSessionRepository(db)
    return None


# ---------------------------------------------------------------------------
# Migration Runs & Count Tracking
# ---------------------------------------------------------------------------

class MongoMigrationRun:
    def __init__(
        self,
        *,
        run_id: Optional[str] = None,
        job_id: str,
        user_id: Optional[str] = None,
        project_name: str,
        status: str,  # COMPLETED / FAILED
        tables_count: int = 0,
        queries_count: int = 0,
        duration_seconds: float = 0.0,
        timestamp: Optional[datetime] = None,
    ):
        self.run_id = run_id or str(uuid4())
        self.job_id = job_id
        self.user_id = user_id
        self.project_name = project_name
        self.status = status.upper()
        self.tables_count = tables_count
        self.queries_count = queries_count
        self.duration_seconds = duration_seconds
        self.timestamp = timestamp or datetime.utcnow()

    def to_doc(self) -> dict:
        return {
            "_id": self.run_id,
            "job_id": self.job_id,
            "user_id": self.user_id,
            "project_name": self.project_name,
            "status": self.status,
            "tables_count": self.tables_count,
            "queries_count": self.queries_count,
            "duration_seconds": self.duration_seconds,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_doc(cls, doc: dict) -> "MongoMigrationRun":
        return cls(
            run_id=str(doc["_id"]),
            job_id=doc["job_id"],
            user_id=doc.get("user_id"),
            project_name=doc.get("project_name", "ConvertedApplication"),
            status=doc.get("status", "COMPLETED"),
            tables_count=doc.get("tables_count", 0),
            queries_count=doc.get("queries_count", 0),
            duration_seconds=doc.get("duration_seconds", 0.0),
            timestamp=doc.get("timestamp"),
        )


class MongoMigrationRunRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self._col = db["migration_runs"]

    async def record_run(self, run: MongoMigrationRun) -> None:
        await self._col.insert_one(run.to_doc())

    async def get_migration_count(self) -> int:
        return await self._col.count_documents({})

    async def list_runs(self, limit: int = 50) -> List[MongoMigrationRun]:
        cursor = self._col.find().sort("timestamp", DESCENDING).limit(limit)
        return [MongoMigrationRun.from_doc(doc) async for doc in cursor]


async def get_mongo_migration_run_repo():
    db = await get_mongo_db()
    if db is not None:
        return MongoMigrationRunRepository(db)
    return None


async def check_connection_cli() -> int:
    """CLI diagnostic helper to check MongoDB connection status."""
    print("\n" + "█"*70)
    print(" 🔍 MongoDB Connection Diagnostic Tool")
    print("█"*70)
    uri = os.environ.get("MONGODB_URI")
    db_name = os.environ.get("MONGODB_DATABASE", "access2java")
    print(f"Environment MONGODB_URI: {'[Configured]' if uri else '[NOT SET]'}")
    print(f"Target Database Name:    {db_name}")
    
    db = await get_mongo_db()
    if db is not None:
        print("\nResult: ✅ MongoDB is CONNECTED and operational!")
        try:
            collections = await db.list_collection_names()
            print(f"Active collections in '{db_name}': {collections}")
        except Exception as ce:
            print(f"Could not list collections: {ce}")
        return 0
    else:
        print("\nResult: ❌ MongoDB is NOT CONNECTED (running on SQLite fallback).")
        return 1


if __name__ == "__main__":
    import asyncio
    sys.exit(asyncio.run(check_connection_cli()))


