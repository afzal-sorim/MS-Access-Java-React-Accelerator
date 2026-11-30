"""Toolchain selection and Maven diagnostics (no application-specific data)."""
from __future__ import annotations

from pathlib import Path

from app.verification import toolchain as tc


def _pom(tmp: Path, body: str) -> Path:
    p = tmp / "pom.xml"
    p.write_text(f"<project><properties>{body}</properties></project>", encoding="utf-8")
    return p


def _fake_jdk(root: Path, name: str, version: str) -> Path:
    home = root / name
    (home / "bin").mkdir(parents=True)
    (home / "bin" / ("java.exe" if tc.os.name == "nt" else "java")).write_text("")
    (home / "release").write_text(f'JAVA_VERSION="{version}"\n')
    return home


def test_required_java_is_read_from_the_pom(tmp_path):
    assert tc.required_java(_pom(tmp_path, "<java.version>21</java.version>")) == 21
    assert tc.required_java(_pom(tmp_path, "<maven.compiler.release>17</maven.compiler.release>")) == 17
    assert tc.required_java(_pom(tmp_path, "<java.version>1.8</java.version>")) == 8
    assert tc.required_java(tmp_path / "missing.xml") is None


def test_smallest_sufficient_jdk_is_selected():
    jdks = [{"major": 11}, {"major": 17}, {"major": 25}]
    assert tc.select_jdk(21, jdks)["major"] == 25
    assert tc.select_jdk(17, jdks)["major"] == 17
    assert tc.select_jdk(None, jdks)["major"] == 25
    assert tc.select_jdk(26, jdks) is None
    assert tc.select_jdk(17, []) is None


def test_older_jdk_gives_an_explicit_blocker(tmp_path, monkeypatch):
    home = _fake_jdk(tmp_path, "jdk17", "17.0.9")
    monkeypatch.setenv("VERIFY_JAVA_HOME", str(home))
    monkeypatch.setenv("VERIFY_TOOLS_DIR", str(tmp_path))
    monkeypatch.setattr(tc, "discover_jdks", lambda: [{"home": str(home), "java": "x", "major": 17}])
    ja = tc.java_assessment(_pom(tmp_path, "<java.version>25</java.version>"))
    assert ja["selected"] is None and "requires Java 25" in ja["blocker"] and "17" in ja["blocker"]


def test_jdk_major_from_release_file(tmp_path):
    assert tc.jdk_major(_fake_jdk(tmp_path, "a", "25.0.5")) == 25
    assert tc.jdk_major(tmp_path / "none") is None


def test_settings_proxy_parsing_ignores_inactive_entries(tmp_path):
    s = tmp_path / "settings.xml"
    s.write_text("<settings><proxies>"
                 "<proxy><active>false</active><host>old</host><port>1</port></proxy>"
                 "<proxy><active>true</active><host>p.example</host><port>83</port></proxy>"
                 "</proxies></settings>")
    assert [p["host"] for p in tc._settings_proxies(s)] == ["p.example"]


def test_download_failure_is_explained_without_disabling_tls():
    out = "Could not transfer artifact x from/to central: No such host is known (repo.maven.apache.org)"
    msg = tc.explain_maven_failure(out, {"settings_proxies": [], "dns_repo.maven.apache.org": "does not resolve"})
    assert "dependency download failed" in msg and "no proxy is configured" in msg
    assert "TLS" in tc.explain_maven_failure("PKIX path building failed", {})
    assert tc.explain_maven_failure("BUILD SUCCESS", {}) == ""
