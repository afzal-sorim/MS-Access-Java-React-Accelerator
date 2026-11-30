"""HTTP execution adapter: runs the discovered REST routes against a *running* backend.

Nothing here simulates a response.  A backend is available only when

* ``VERIFY_BACKEND_URL`` points at a reachable server (external mode), or
* a JDK + Maven are installed, the generated Spring project builds, and the
  jar answers HTTP while connected to the isolated test database (managed mode).

Otherwise ``resolve_backend`` returns a blocker string and every backend test
is reported BLOCKED with that reason.

Scenarios are derived from the discovered route (HTTP verb + path shape) and
the target table metadata of the controller's entity - never from names:

    GET  collection   2xx and a JSON list
    GET  item         an existing record (found or created through the API)
                      is returned and carries its identifier
    POST              2xx, and the record is readable back through the API
                      with the submitted values (or the collection grew by one)
    POST (validation) a body missing a required column is rejected with a 4xx
    PUT               2xx and the changed value is read back
    DELETE            2xx/204 and the record is no longer readable

If the expected behaviour cannot be established (no read endpoint to confirm
persistence, entity unknown, ...) the result is NEEDS_REVIEW, never PASS.
"""
from __future__ import annotations

import base64
import json
import os
import re
import socket
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, time as dtime
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable, Optional

from ..naming import to_camel
from .models import BLOCKED, FAIL, NEEDS_REVIEW, PASS
from .util import norm

NOT_APPLICABLE = "N/A"         # same internal marker as dbexec (dropped from the plan)
_LIST_KEYS = ("content", "items", "data", "results", "records", "rows")


class ApiBlocked(Exception):
    """The scenario cannot run (missing data/route/dependency) - never a PASS or FAIL."""


@dataclass
class Response:
    status: int
    body: Any = None
    text: str = ""
    error: str = ""

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300


class HttpBackend:
    def __init__(self, base_url: str, *, timeout: float = 20.0, mode: str = "external",
                 process: Optional[subprocess.Popen] = None, api_prefix: Optional[str] = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.mode = mode
        self.process = process
        self.api_prefix = os.environ.get("VERIFY_BACKEND_API_PREFIX", "/api") if api_prefix is None else api_prefix

    def url(self, path: str) -> str:
        return self.base_url + self.api_prefix + (path if path.startswith("/") else "/" + path)

    def request(self, verb: str, path: str, body: Any = None) -> Response:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(self.url(path), data=data, method=verb)
        req.add_header("Accept", "application/json")
        if data is not None:
            req.add_header("Content-Type", "application/json")
        token = os.environ.get("VERIFY_BACKEND_TOKEN")
        if token:
            req.add_header("Authorization", f"Bearer {token}")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return self._wrap(r.status, r.read())
        except urllib.error.HTTPError as e:
            return self._wrap(e.code, e.read())
        except (urllib.error.URLError, socket.timeout, ConnectionError, OSError) as e:
            return Response(0, error=f"{type(e).__name__}: {e}")

    @staticmethod
    def _wrap(status: int, raw: bytes) -> Response:
        text = raw.decode("utf-8", errors="replace")
        try:
            body = json.loads(text) if text.strip() else None
        except ValueError:
            body = None
        return Response(status, body, text)

    def close(self) -> None:
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=20)
            except subprocess.TimeoutExpired:
                self.process.kill()


@dataclass
class BackendHandle:
    http: Optional[HttpBackend] = None
    mode: str = "none"
    blocker: str = ""
    detail: dict = field(default_factory=dict)

    def close(self) -> None:
        if self.http is not None:
            self.http.close()


def _reachable(base: str, timeout: float = 5.0) -> tuple[bool, str]:
    """Any HTTP answer (even 404) proves a server is listening."""
    try:
        urllib.request.urlopen(urllib.request.Request(base.rstrip("/") + "/", method="GET"), timeout=timeout)
        return True, ""
    except urllib.error.HTTPError:
        return True, ""
    except Exception as e:  # noqa: BLE001
        return False, f"{type(e).__name__}: {e}"


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def resolve_backend(job: Path, toolchain: dict[str, Any], connection: Optional[dict] = None,
                    connection_problem: str = "") -> BackendHandle:
    """Find or start a backend.  Never raises; returns a blocker instead."""
    project = job / "backend"
    url = (os.environ.get("VERIFY_BACKEND_URL") or "").strip()
    if url:
        ok, why = _reachable(url)
        if not ok:
            return BackendHandle(blocker=f"VERIFY_BACKEND_URL={url} is not reachable ({why})",
                                 detail={"mode": "external", "url": url, "reachable": False})
        return BackendHandle(HttpBackend(url, mode="external"), "external",
                             detail={"mode": "external", "url": url, "reachable": True})
    if not project.exists():
        return BackendHandle(blocker="no backend project was generated for this job")
    missing = []
    if not toolchain.get("java"):
        missing.append("a JDK (java)")
    if not toolchain.get("maven"):
        missing.append("Maven (mvn)")
    if missing or not (project / "pom.xml").exists():
        why = ("generated Spring backend cannot be built or started: missing " + " and ".join(missing)
               if missing else "managed start supports Maven projects (pom.xml) only")
        return BackendHandle(blocker=why + "; alternatively set VERIFY_BACKEND_URL to a running backend",
                             detail={"mode": "none", "missing": missing})
    if toolchain.get("java_blocker"):
        return BackendHandle(blocker="generated Spring backend cannot be built: " + toolchain["java_blocker"],
                             detail={"mode": "none", "java_required": toolchain.get("java_required"),
                                     "java_installed": toolchain.get("java_installed")})
    if not connection:
        return BackendHandle(blocker=("cannot point the generated backend at the isolated test database: "
                                      + (connection_problem or "no TCP connection information")),
                             detail={"mode": "managed"})
    return _start_managed(project, connection, toolchain)


def _start_managed(project: Path, conn: dict, toolchain: Optional[dict] = None) -> BackendHandle:
    from .toolchain import explain_maven_failure, maven_diagnostics
    toolchain = toolchain or {}
    detail: dict[str, Any] = {"mode": "managed", "java_version": toolchain.get("java_version"),
                              "java_required": toolchain.get("java_required")}
    env = tool_env(toolchain)
    mvn = toolchain.get("maven") or toolchain_cmd("mvn")
    from .quarantine import clone_project, quarantine
    (project / "target").mkdir(exist_ok=True)
    log_file = project / "target" / "verify-build.log"

    def _mvn(cwd: Path):
        return subprocess.run([mvn, "-B", "-DskipTests", "package"], cwd=cwd, env=env,
                              capture_output=True, text=True, timeout=1500, shell=os.name == "nt")

    build = _mvn(project)
    full = build.stdout + build.stderr
    work = project
    quarantined: list[dict] = []
    if build.returncode != 0 and "COMPILATION ERROR" in full:
        # build a copy with non-compilable methods stubbed out; the original sources stay untouched
        work = clone_project(project, project / "target" / "verify-workdir")
        latest = full
        for _ in range(8):
            done, unresolved = quarantine(work, latest)
            quarantined += done
            if not done:
                detail["quarantine_unresolved"] = unresolved[:10]
                break
            build = _mvn(work)
            latest = build.stdout + build.stderr
            full += "\n=== rebuild after quarantine ===\n" + latest
            if build.returncode == 0 or "COMPILATION ERROR" not in latest:
                break
    detail["build_exit"] = build.returncode
    if quarantined:
        detail["quarantined_methods"] = quarantined
        detail["quarantined_count"] = len(quarantined)
    log_file.write_text(full, encoding="utf-8", errors="replace")
    detail["build_log"] = str(log_file)
    if build.returncode != 0:
        diag = maven_diagnostics()
        detail["maven_diagnostics"] = diag
        errs = [ln for ln in full.splitlines() if "[ERROR]" in ln][:4] or full.strip().splitlines()[-4:]
        why = explain_maven_failure(full, diag)
        return BackendHandle(blocker=("generated backend failed to build: " + (why + " - " if why else "")
                                      + " | ".join(errs))[:700], detail=detail)
    jars = [p for p in (work / "target").glob("*.jar") if not p.name.endswith(".original")]
    if not jars:
        return BackendHandle(blocker="build produced no runnable jar", detail=detail)
    port = _free_port()
    jdbc = f"jdbc:postgresql://{conn['host']}:{conn['port']}/{conn['dbname']}"
    log_path = project / "target" / "verify-backend.log"
    logf = open(log_path, "wb")
    proc = subprocess.Popen(
        [toolchain.get("java") or toolchain_cmd("java"), "-jar", str(jars[0]), f"--server.port={port}", f"--spring.datasource.url={jdbc}",
         f"--spring.datasource.username={conn['user']}", f"--spring.datasource.password={conn.get('password', '')}"],
        cwd=project, stdout=logf, stderr=subprocess.STDOUT, env=env)
    base = f"http://127.0.0.1:{port}"
    deadline = time.time() + 180
    while time.time() < deadline:
        if proc.poll() is not None:
            break
        if _reachable(base, 2.0)[0]:
            detail.update(url=base, log=str(log_path))
            return BackendHandle(HttpBackend(base, mode="managed", process=proc), "managed", detail=detail)
        time.sleep(2)
    proc.kill()
    logf.close()
    tail = log_path.read_text(errors="replace").strip().splitlines()[-6:]
    return BackendHandle(blocker="generated backend did not start: " + " | ".join(tail)[:600], detail=detail)


def tool_env(toolchain: Optional[dict] = None) -> dict[str, str]:
    """Environment for build/run subprocesses: JAVA_HOME derived from the discovered JDK, and the
    corporate proxy (HTTPS_PROXY / HTTP_PROXY) forwarded to Maven's JVM when MAVEN_OPTS is not set."""
    from urllib.parse import urlparse
    from .inventory import find_tool
    env = dict(os.environ)
    java = (toolchain or {}).get("java") or find_tool("java")
    chosen_home = (toolchain or {}).get("java_home")
    if chosen_home:                       # the JDK picked to satisfy the project's pom wins over a stale JAVA_HOME
        env["JAVA_HOME"] = chosen_home
    elif java and not env.get("JAVA_HOME"):
        env["JAVA_HOME"] = str(Path(java).resolve().parent.parent)
    if java:
        env["PATH"] = str(Path(java).parent) + os.pathsep + env.get("PATH", "")
    proxy = env.get("HTTPS_PROXY") or env.get("https_proxy") or env.get("HTTP_PROXY") or env.get("http_proxy")
    if proxy and not env.get("MAVEN_OPTS"):
        u = urlparse(proxy if "//" in proxy else "http://" + proxy)
        if u.hostname and u.port:
            env["MAVEN_OPTS"] = " ".join(f"-D{k}.proxyHost={u.hostname} -D{k}.proxyPort={u.port}" for k in ("http", "https"))
    return env


def toolchain_cmd(name: str) -> str:
    import shutil
    from .inventory import find_tool
    return find_tool(name) or name


# ---------------------------------------------------------------------------
# scenario runner
# ---------------------------------------------------------------------------

def _jsonable(v: Any) -> Any:
    if isinstance(v, Decimal):
        return int(v) if v == v.to_integral_value() else float(v)
    if isinstance(v, (datetime, date, dtime)):
        return v.isoformat()
    if isinstance(v, uuid.UUID):
        return str(v)
    if isinstance(v, (bytes, bytearray)):
        return base64.b64encode(bytes(v)).decode()
    return v


def index_routes(routes: list[dict]) -> dict[str, dict[str, str]]:
    """{norm(table): {collection,item,create,update,delete -> path}} from discovered routes."""
    idx: dict[str, dict[str, str]] = {}
    for r in routes:
        t = norm(r.get("table"))
        if not t:
            continue
        verb, path = r["verb"], r["path"]
        slot = idx.setdefault(t, {})
        item = "{}" in path
        key = {("GET", False): "collection", ("GET", True): "item", ("POST", False): "create",
               ("PUT", True): "update", ("DELETE", True): "delete"}.get((verb, item))
        if key and key not in slot and path.count("{}") <= 1:
            slot[key] = path
    return idx


class RouteRunner:
    """Executes one discovered route scenario and returns (status, expected, actual, error)."""

    def __init__(self, http: HttpBackend, executor, routes: dict[str, dict[str, str]]) -> None:
        self.http, self.ex, self.routes = http, executor, routes
        self.created: list[tuple[str, Any]] = []        # (table, id) for cleanup

    # -- plumbing ------------------------------------------------------------
    def _call(self, verb: str, path: str, body: Any = None) -> Response:
        r = self.http.request(verb, path, body)
        line = f"{verb} {self.http.url(path)}" + (f" body={json.dumps(body)[:300]}" if body is not None else "")
        line += f" -> {r.status or 'NO RESPONSE'}" + (f" {r.error}" if r.error else f" {r.text[:200]!r}")
        self.ex.ev.append(line)
        self.ex.log.append(line)
        return r

    @staticmethod
    def _items(r: Response) -> Optional[list]:
        if isinstance(r.body, list):
            return r.body
        if isinstance(r.body, dict):
            for k in _LIST_KEYS:
                if isinstance(r.body.get(k), list):
                    return r.body[k]
        return None

    def _tm(self, table: str):
        from .inventory import find_target_table
        return find_target_table(self.ex.meta, table)

    def _id_of(self, rec: Any, table: str) -> Any:
        if not isinstance(rec, dict):
            return None
        tm = self._tm(table)
        names = list(tm.pk) if tm and tm.pk else []
        wanted = [norm(n) for n in names] + ["id"]
        for k, v in rec.items():
            if norm(k) in wanted and v is not None:
                return v
        return None

    @staticmethod
    def _fill(path: str, ident: Any) -> str:
        if path.count("{}") != 1:
            raise ApiBlocked("nested resource path needs more than one identifier")
        return path.replace("{}", urllib.parse.quote(str(ident), safe=""))

    def body_for(self, table: str, omit: str = "") -> dict[str, Any]:
        """A valid request body for *table*, built from target column metadata only."""
        tm = self._tm(table)
        if tm is None:
            raise ApiBlocked(f"no target table metadata for '{table}'")
        fk: dict[str, Any] = {}
        for con in tm.constraints:
            if con.kind == "fk":
                for c, rc in zip(con.columns, con.ref_columns):
                    fk[c] = (con.ref_table, rc)
        body: dict[str, Any] = {}
        for col in tm.columns:
            if norm(col.name) == norm(omit) and omit:
                continue
            if col.generated:
                continue
            if col.name in fk:
                ref_table, ref_col = fk[col.name]
                if col.nullable:
                    continue
                pid, prec = self._ensure_record(ref_table)
                v = next((x for k, x in (prec or {}).items() if norm(k) == norm(ref_col)), pid)
                body[to_camel(col.name)] = _jsonable(v)
                continue
            try:
                body[to_camel(col.name)] = _jsonable(self.ex.value(col))
            except Exception:  # noqa: BLE001  (unsupported type: omit if optional)
                if not (col.nullable or col.default is not None):
                    raise ApiBlocked(f"cannot generate a value for required column {tm.name}.{col.name} "
                                     f"({col.native_type})")
        return body

    def _ensure_record(self, table: str) -> tuple[Any, dict]:
        """An existing record of *table* (listed, else created) as (id, record)."""
        slot = self.routes.get(norm(table), {})
        if "collection" in slot:
            items = self._items(self._call("GET", slot["collection"]))
            for rec in items or []:
                ident = self._id_of(rec, table)
                if ident is not None:
                    return ident, rec
        if "create" not in slot:
            raise ApiBlocked(f"no record of '{table}' exists and the API exposes no create endpoint to make one")
        r = self._call("POST", slot["create"], self.body_for(table))
        if not r.ok or not isinstance(r.body, dict):
            raise ApiBlocked(f"could not create a '{table}' record through the API (HTTP {r.status}): {r.text[:160]}")
        ident = self._id_of(r.body, table)
        if ident is None:
            raise ApiBlocked(f"created '{table}' record has no recognisable identifier in the response")
        self.created.append((table, ident))
        return ident, r.body

    # -- scenarios -----------------------------------------------------------
    def run(self, p: dict) -> tuple[str, str, str, Optional[str]]:
        verb, path, table, omit = p["verb"], p["path"], p.get("table") or "", p.get("omit") or ""
        try:
            if verb == "GET" and "{}" not in path:
                return self._get_collection(path)
            if verb == "GET":
                return self._get_item(path, table)
            if verb == "POST":
                return self._post_invalid(path, table, omit) if omit else self._post(path, table)
            if verb == "PUT":
                return self._put(path, table)
            if verb == "DELETE":
                return self._delete(path, table)
        except ApiBlocked as b:
            return BLOCKED, f"{verb} {path} behaves as specified", "", str(b)
        return NEEDS_REVIEW, f"{verb} {path} behaves as specified", "", \
            f"no reliable expected behaviour can be derived for HTTP {verb}"

    def _get_collection(self, path: str):
        exp = f"GET {path} returns 2xx and a JSON list"
        r = self._call("GET", path)
        items = self._items(r)
        if r.ok and items is not None:
            return PASS, exp, f"HTTP {r.status}, list of {len(items)} record(s)", None
        return FAIL, exp, f"HTTP {r.status or 'no response'}" + ("" if not r.ok else ", body is not a list"), \
            (r.error or r.text[:200] or None)

    def _get_item(self, path: str, table: str):
        exp = f"GET {path} returns 2xx and the requested record"
        if not table:
            return NEEDS_REVIEW, exp, "", "the entity behind this endpoint is unknown"
        ident, rec = self._ensure_record(table)
        r = self._call("GET", self._fill(path, ident))
        if not r.ok:
            return FAIL, exp, f"HTTP {r.status or 'no response'}", r.error or r.text[:200] or None
        got = self._id_of(r.body, table)
        if got is not None and str(got) == str(ident):
            return PASS, exp, f"HTTP {r.status}, record with id {ident}", None
        return FAIL, exp, f"HTTP {r.status}, returned record id {got!r} != requested {ident!r}", None

    def _post(self, path: str, table: str):
        exp = "POST returns 2xx and the new record is readable through the API with the submitted values"
        if not table:
            return NEEDS_REVIEW, exp, "", "the entity behind this endpoint is unknown"
        slot = self.routes.get(norm(table), {})
        before = None
        if "collection" in slot:
            lst = self._items(self._call("GET", slot["collection"]))
            before = None if lst is None else len(lst)
        body = self.body_for(table)
        r = self._call("POST", path, body)
        if not r.ok:
            return FAIL, exp, f"HTTP {r.status or 'no response'}", r.error or r.text[:200] or None
        ident = self._id_of(r.body, table)
        if ident is not None:
            self.created.append((table, ident))
        if ident is not None and "item" in slot:
            g = self._call("GET", self._fill(slot["item"], ident))
            if not g.ok:
                return FAIL, exp, f"HTTP {r.status}; read-back GET returned {g.status}", None
            diffs = [k for k, v in body.items() if isinstance(v, (str, int, bool)) and isinstance(g.body, dict)
                     and k in g.body and g.body[k] is not None and str(g.body[k]) != str(v)]
            if diffs:
                return FAIL, exp, f"stored values differ from submitted for: {', '.join(diffs)}", None
            return PASS, exp, f"HTTP {r.status}; record {ident} read back with submitted values", None
        if before is not None and "collection" in slot:
            after = self._items(self._call("GET", slot["collection"]))
            if after is not None and len(after) == before + 1:
                return PASS, exp, f"HTTP {r.status}; collection grew {before} -> {len(after)}", None
            return FAIL, exp, (f"HTTP {r.status}; collection did not grow by one "
                               f"(before={before}, after={None if after is None else len(after)})"), None
        return NEEDS_REVIEW, exp, f"HTTP {r.status}", "persistence cannot be confirmed: the API exposes no read endpoint"

    def _post_invalid(self, path: str, table: str, omit: str):
        exp = f"POST without required '{omit}' is rejected with a client error (4xx)"
        body = self.body_for(table, omit=omit)
        r = self._call("POST", path, body)
        if 400 <= r.status < 500:
            return PASS, exp, f"HTTP {r.status}", None
        if r.ok:
            ident = self._id_of(r.body, table)
            if ident is not None:
                self.created.append((table, ident))
            return FAIL, exp, f"HTTP {r.status}: record accepted although '{omit}' is required", None
        return FAIL, exp, f"HTTP {r.status or 'no response'} (server error instead of validation error)", \
            r.error or r.text[:200] or None

    def _put(self, path: str, table: str):
        exp = "PUT returns 2xx and the changed value is read back"
        if not table:
            return NEEDS_REVIEW, exp, "", "the entity behind this endpoint is unknown"
        ident, rec = self._ensure_record(table)
        tm = self._tm(table)
        keys = {norm(c) for c in (tm.pk if tm else [])}
        target = None
        for col in (tm.columns if tm else []):
            if norm(col.name) in keys or col.generated or col.type_class not in ("string", "int"):
                continue
            if to_camel(col.name) in rec and col.name not in {c for con in tm.constraints if con.kind == "fk"
                                                               for c in con.columns}:
                target = col
                break
        if target is None:
            return NOT_APPLICABLE, exp, "", "entity has no plain string/integer column to change"
        key = to_camel(target.name)
        old = rec.get(key)
        if target.type_class == "int":
            new = (int(old) + 1) if isinstance(old, (int, float)) else 1
        else:
            new = ("chg" + str(old or ""))[: min(target.max_length or 10, 10)]
            if new == str(old):
                new = "zz"[: target.max_length or 2]
        r = self._call("PUT", self._fill(path, ident), {**rec, key: new})
        if not r.ok:
            return FAIL, exp, f"HTTP {r.status or 'no response'}", r.error or r.text[:200] or None
        item = self.routes.get(norm(table), {}).get("item")
        got = r.body.get(key) if isinstance(r.body, dict) and key in r.body else None
        if item:
            g = self._call("GET", self._fill(item, ident))
            got = g.body.get(key) if g.ok and isinstance(g.body, dict) else None
        elif got is None:
            return NEEDS_REVIEW, exp, f"HTTP {r.status}", "update cannot be confirmed: no read endpoint"
        if str(got) == str(new):
            return PASS, exp, f"HTTP {r.status}; {key} read back as {new!r}", None
        return FAIL, exp, f"HTTP {r.status}; {key} is {got!r}, expected {new!r}", None

    def _delete(self, path: str, table: str):
        exp = "DELETE returns 2xx/204 and the record is no longer readable"
        if not table:
            return NEEDS_REVIEW, exp, "", "the entity behind this endpoint is unknown"
        ident, _ = self._ensure_record(table)
        r = self._call("DELETE", self._fill(path, ident))
        if not r.ok:
            return FAIL, exp, f"HTTP {r.status or 'no response'}", r.error or r.text[:200] or None
        self.created = [(t, i) for t, i in self.created if not (t == table and str(i) == str(ident))]
        slot = self.routes.get(norm(table), {})
        if "item" in slot:
            g = self._call("GET", self._fill(slot["item"], ident))
            if g.status in (404, 410) or (g.ok and g.body in (None, "")):
                return PASS, exp, f"HTTP {r.status}; read-back GET returned {g.status}", None
            return FAIL, exp, f"HTTP {r.status}; record still readable (GET {g.status})", None
        if "collection" in slot:
            lst = self._items(self._call("GET", slot["collection"])) or []
            if all(str(self._id_of(x, table)) != str(ident) for x in lst):
                return PASS, exp, f"HTTP {r.status}; id {ident} absent from the collection", None
            return FAIL, exp, f"HTTP {r.status}; id {ident} still in the collection", None
        return NEEDS_REVIEW, exp, f"HTTP {r.status}", "deletion cannot be confirmed: no read endpoint"

    def cleanup(self) -> list[str]:
        """Remove records this run created (best effort); returns evidence lines."""
        notes = []
        for table, ident in reversed(self.created):
            path = self.routes.get(norm(table), {}).get("delete")
            if not path:
                notes.append(f"left record {table}#{ident}: no delete endpoint")
                continue
            try:
                r = self.http.request("DELETE", self._fill(path, ident))
                notes.append(f"cleanup DELETE {table}#{ident} -> {r.status}")
            except Exception as e:  # noqa: BLE001
                notes.append(f"cleanup of {table}#{ident} failed: {e}")
        self.created = []
        return notes
