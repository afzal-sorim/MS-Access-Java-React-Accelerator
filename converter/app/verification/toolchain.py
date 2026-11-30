"""Build-toolchain discovery and diagnostics for generated Java projects.

Nothing here is application specific: the Java level a project needs is read from
its own ``pom.xml``, JDKs are discovered from the environment / well-known
install locations, and Maven connectivity problems are explained from the real
configuration (settings.xml proxies, DNS, local repository) instead of a bare
"build failed".  No TLS checks are ever disabled.
"""
from __future__ import annotations

import os
import re
import socket
import urllib.parse
from pathlib import Path
from typing import Any, Optional

_JAVA_PROPS = ("maven.compiler.release", "java.version", "maven.compiler.source", "maven.compiler.target")


def _major(version: str) -> Optional[int]:
    """'17.0.9' -> 17, '1.8.0_392' -> 8, '25' -> 25."""
    m = re.match(r"\s*(?:1\.)?(\d+)", version or "")
    return int(m.group(1)) if m else None


def required_java(pom: Path) -> Optional[int]:
    """Java level a Maven project asks for (properties first, then compiler-plugin release/source)."""
    try:
        text = pom.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    for prop in _JAVA_PROPS:
        m = re.search(rf"<{re.escape(prop)}>\s*([^<\s]+)\s*</{re.escape(prop)}>", text)
        if m and not m.group(1).startswith("${"):
            return _major(m.group(1))
    m = re.search(r"<(?:release|source)>\s*(\d[^<\s]*)\s*</(?:release|source)>", text)
    return _major(m.group(1)) if m else None


def jdk_major(home: Path) -> Optional[int]:
    """Major version of a JDK home, from its ``release`` file (no process is started)."""
    try:
        for line in (home / "release").read_text(errors="replace").splitlines():
            if line.startswith("JAVA_VERSION="):
                return _major(line.split("=", 1)[1].strip().strip('"'))
    except OSError:
        pass
    return None


def _java_exe(home: Path) -> Path:
    return home / "bin" / ("java.exe" if os.name == "nt" else "java")


def discover_jdks() -> list[dict[str, Any]]:
    """Every JDK reachable from env vars, PATH, VERIFY_TOOLS_DIR and common install folders."""
    homes: list[Path] = []

    def add(p: Optional[Path]) -> None:
        if p and p.is_dir() and p not in homes and _java_exe(p).is_file():
            homes.append(p)

    for var in ("VERIFY_JAVA_HOME", "JAVA_HOME"):
        if os.environ.get(var):
            add(Path(os.environ[var]))
    for d in os.environ.get("PATH", "").split(os.pathsep):
        if d and (Path(d) / ("java.exe" if os.name == "nt" else "java")).is_file():
            add(Path(d).parent)
    roots = [Path(p) for p in filter(None, os.environ.get("VERIFY_TOOLS_DIR", "").split(os.pathsep))]
    home = Path.home()
    roots += [home / "devtools", home / ".jdks", home / ".sdkman" / "candidates" / "java", Path("/usr/lib/jvm")]
    for env in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        base = os.environ.get(env)
        if base:
            roots += [Path(base) / sub for sub in ("Java", "Eclipse Adoptium", "Microsoft", "Amazon Corretto",
                                                   "Zulu", "BellSoft", "Programs/Eclipse Adoptium")]
    for r in roots:
        add(r)
        if r.is_dir():
            for child in sorted(r.iterdir()):
                add(child)
    found = []
    for h in homes:
        major = jdk_major(h)
        if major:
            found.append({"home": str(h), "java": str(_java_exe(h)), "major": major})
    return sorted(found, key=lambda j: j["major"])


def find_maven() -> Optional[str]:
    """Locate an `mvn` launcher outside PATH (MAVEN_HOME/M2_HOME, VERIFY_TOOLS_DIR, common folders)."""
    exe_names = ("mvn.cmd", "mvn.bat", "mvn") if os.name == "nt" else ("mvn",)
    homes: list[Path] = []
    for var in ("VERIFY_MAVEN_HOME", "MAVEN_HOME", "M2_HOME"):
        if os.environ.get(var):
            homes.append(Path(os.environ[var]))
    roots = [Path(p) for p in filter(None, os.environ.get("VERIFY_TOOLS_DIR", "").split(os.pathsep))]
    roots += [Path.home() / "devtools", Path.home() / ".m2" / "wrapper" / "dists", Path("/opt"), Path("/usr/share")]
    for env in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        if os.environ.get(env):
            roots.append(Path(os.environ[env]))
    for r in roots:
        homes.append(r)
        try:
            if r.is_dir():
                homes += [c for c in sorted(r.iterdir()) if c.is_dir() and "maven" in c.name.lower()]
        except OSError:
            continue
    for h in homes:
        for name in exe_names:
            cand = h / "bin" / name
            if cand.is_file():
                return str(cand)
    return None


def select_jdk(required: Optional[int], jdks: list[dict[str, Any]]) -> Optional[dict[str, Any]]:
    """Smallest installed JDK that satisfies the requirement (any JDK when nothing is required)."""
    if not jdks:
        return None
    if not required:
        return jdks[-1]
    ok = [j for j in jdks if j["major"] >= required]
    return ok[0] if ok else None


def java_assessment(pom: Optional[Path]) -> dict[str, Any]:
    """{required, installed:[majors], selected:{home,java,major}|None, blocker}"""
    req = required_java(pom) if pom and pom.exists() else None
    jdks = discover_jdks()
    sel = select_jdk(req, jdks)
    blocker = ""
    if not jdks:
        blocker = "no JDK found (set VERIFY_JAVA_HOME / JAVA_HOME or VERIFY_TOOLS_DIR)"
    elif sel is None:
        blocker = (f"the project requires Java {req} but only Java "
                   f"{', '.join(str(j['major']) for j in jdks)} is installed")
    return {"required": req, "installed": [j["major"] for j in jdks], "selected": sel, "blocker": blocker}


def process_env(java_home: Optional[str], extra_bin: Optional[str] = None) -> dict[str, str]:
    """Environment for a build/run subprocess that uses exactly the chosen JDK."""
    env = dict(os.environ)
    paths = []
    if java_home:
        env["JAVA_HOME"] = java_home
        paths.append(str(Path(java_home) / "bin"))
    if extra_bin:
        paths.append(extra_bin)
    env["PATH"] = os.pathsep.join(paths + [env.get("PATH", "")])
    return env


# ---------------------------------------------------------------- Maven diagnostics
def _settings_proxies(settings: Path) -> list[dict[str, str]]:
    try:
        text = settings.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    out = []
    for block in re.findall(r"<proxy>(.*?)</proxy>", text, re.S):
        d = {k: (re.search(rf"<{k}>\s*([^<]*?)\s*</{k}>", block) or [None, ""])[1]
             for k in ("active", "protocol", "host", "port")}
        if d.get("active", "true").lower() != "false" and d.get("host"):
            out.append(d)
    return out


def maven_diagnostics(repo_host: str = "repo.maven.apache.org") -> dict[str, Any]:
    """Facts that explain a failed dependency download.  Read-only; never changes configuration."""
    home = Path.home() / ".m2"
    proxies = _settings_proxies(home / "settings.xml")
    env_proxy = {k: os.environ[k] for k in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy") if os.environ.get(k)}
    dns = ""
    try:
        socket.gethostbyname(repo_host)
        dns = "resolves"
    except OSError as exc:
        dns = f"does not resolve locally ({exc})"
    repo = home / "repository"
    cached = sum(1 for _ in repo.glob("*/*")) if repo.is_dir() else 0
    reach = ""
    if proxies:
        p = proxies[0]
        try:
            with socket.create_connection((p["host"], int(p.get("port") or 80)), timeout=5):
                reach = f"proxy {p['host']}:{p.get('port')} accepts connections"
        except OSError as exc:
            reach = f"proxy {p['host']}:{p.get('port')} is not reachable ({exc})"
    return {"settings_xml": (home / "settings.xml").exists(), "settings_proxies": proxies,
            "env_proxy": env_proxy, "dns_" + repo_host: dns, "proxy_reachable": reach,
            "local_repository_entries": cached}


def explain_maven_failure(output: str, diag: dict[str, Any]) -> str:
    """One readable sentence for the most common build failures; the raw tail is appended by the caller."""
    low = output.lower()
    if "no such host" in low or "unknownhostexception" in low or "could not transfer artifact" in low:
        proxy = ("a proxy is configured in settings.xml (" + diag.get("proxy_reachable", "") + ")"
                 if diag.get("settings_proxies") else "no proxy is configured in ~/.m2/settings.xml")
        return f"dependency download failed (repository host unreachable; {proxy}; DNS {diag.get('dns_repo.maven.apache.org')})"
    if "release version" in low and "not supported" in low or "invalid target release" in low:
        return "the installed JDK is older than the Java level the project requires"
    if "pkix" in low or "sslhandshake" in low:
        return "TLS trust failure while downloading dependencies (a corporate CA must be imported into the JDK trust store; TLS checks are not disabled)"
    if "compilation failure" in low or "cannot find symbol" in low:
        return "the generated Java sources do not compile"
    return ""
