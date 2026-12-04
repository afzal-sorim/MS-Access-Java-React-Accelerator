import pytest

from converter.app.api.auth import mongo_db


def _reset_mongo_state(monkeypatch):
    monkeypatch.setattr(mongo_db, "_client", None)
    monkeypatch.setattr(mongo_db, "_db", None)
    monkeypatch.setattr(mongo_db, "_mongo_available", None)


@pytest.mark.asyncio
async def test_required_mongo_fails_startup_when_uri_is_missing(monkeypatch):
    _reset_mongo_state(monkeypatch)
    monkeypatch.setenv("MONGODB_REQUIRED", "true")
    monkeypatch.delenv("MONGODB_URI", raising=False)

    with pytest.raises(RuntimeError, match="MONGODB_REQUIRED is enabled"):
        await mongo_db.get_mongo_db()


@pytest.mark.asyncio
async def test_required_mongo_does_not_fall_back_after_connection_failure(monkeypatch):
    _reset_mongo_state(monkeypatch)
    monkeypatch.setenv("MONGODB_REQUIRED", "true")
    monkeypatch.setenv("MONGODB_URI", "mongodb://mongo.example/access2java")
    clients = []

    class FailedMongoClient:
        def __init__(self, *args, **kwargs):
            self.admin = self
            self.closed = False
            clients.append(self)

        async def command(self, name):
            raise RuntimeError("TLS handshake failed")

        def close(self):
            self.closed = True

    monkeypatch.setattr(mongo_db, "AsyncIOMotorClient", FailedMongoClient)

    with pytest.raises(RuntimeError, match="MONGODB_REQUIRED is enabled"):
        await mongo_db.get_mongo_db()

    assert clients[0].closed
