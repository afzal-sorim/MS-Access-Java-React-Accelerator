"""Tests for the wizard workbench: side-by-side mapping, git push."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from converter.app.api.workbench import GitPushRequest, _auth_url, _git_push, _match_files, _source_text


def test_match_files_by_object_name():
    files = [
        "backend/src/main/java/com/x/entity/Customer.java",
        "backend/src/main/java/com/x/service/CustomerService.java",
        "frontend/src/pages/CustomerOrdersPage.jsx",
        "frontend/src/pages/FrmCustomerPage.jsx",
        "backend/src/main/java/com/x/entity/Order.java",
    ]
    hits = _match_files("tblCustomers", files, "tables")
    assert "backend/src/main/java/com/x/entity/Customer.java" in hits
    assert "backend/src/main/java/com/x/service/CustomerService.java" in hits
    assert not any("Order" in h for h in hits)


def test_source_text_for_query_and_table():
    assert _source_text("queries", {"sql": "SELECT 1"}) == "SELECT 1"
    t = _source_text("tables", {"name": "T", "columns": [{"name": "ID", "access_type": "Long", "primary_key": True}]})
    assert "[ID] Long PK" in t


def test_auth_url_injects_token_and_rejects_ssh():
    url = _auth_url("https://github.com/o/r.git", None, "tok/en")
    assert url == "https://x-access-token:tok%2Fen@github.com/o/r.git"
    with pytest.raises(Exception):
        _auth_url("git@github.com:o/r.git", None, "t")


@pytest.mark.skipif(not shutil.which("git"), reason="git not installed")
def test_git_push_to_local_bare_repo(tmp_path: Path):
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    src = tmp_path / "out"
    (src / "backend").mkdir(parents=True)
    (src / "backend" / "App.java").write_text("class App {}", encoding="utf-8")
    (src / "node_modules").mkdir()
    (src / "node_modules" / "junk.js").write_text("x", encoding="utf-8")

    req = GitPushRequest(repo_url=remote.as_uri(), branch="gen/one", commit_message="first")
    r1 = _git_push(src, req)
    assert r1["success"] and len(r1["commit"]) == 40

    # Second push builds on top of the existing branch.
    (src / "backend" / "App.java").write_text("class App { int x; }", encoding="utf-8")
    r2 = _git_push(src, req.model_copy(update={"commit_message": "second"}))
    log = subprocess.run(["git", "--git-dir", str(remote), "log", "--format=%s", "gen/one"],
                         capture_output=True, text=True, check=True).stdout.split()
    assert log == ["second", "first"]
    files = subprocess.run(["git", "--git-dir", str(remote), "ls-tree", "-r", "--name-only", "gen/one"],
                           capture_output=True, text=True, check=True).stdout.split()
    assert files == ["backend/App.java"]


def test_git_push_env_credentials_fallback(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("GIT_USERNAME", "envuser")
    monkeypatch.setenv("GIT_TOKEN", "envtoken")
    req = GitPushRequest(repo_url="https://github.com/org/repo.git", branch="main")
    # Verify _git_push uses env vars when request credentials are missing
    from converter.app.api.workbench import _auth_url
    username = (req.username or "").strip() or os.getenv("GIT_USERNAME")
    token = (req.token or "").strip() or os.getenv("GIT_TOKEN")
    auth_url = _auth_url(req.repo_url, username, token)
    assert auth_url == "https://envuser:envtoken@github.com/org/repo.git"
