"""Cross-layer contract validator (PHASE 20).

Validates that the React frontend, api.js, Spring controllers/entities,
and PostgreSQL schema all agree on identifiers and endpoints.

For every table-bound form:

    React page imports get{Pascal} from api.js
       ↕
    api.js exports get{Pascal} / get{Pascal}ById / etc.
       ↕
    Spring @GetMapping("/api/{kebab}")
       ↕
    PostgreSQL table "{snake}"

A missing link is a CONVERSION_VALIDATION_ERROR.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ContractViolation:
    severity: str          # ERROR | WARNING
    layer: str              # REACT | API_CLIENT | SPRING | POSTGRES
    object: str             # form / table / query name
    detail: str


@dataclass
class ContractReport:
    violations: list[ContractViolation] = field(default_factory=list)
    # Evidence counters used by the BL/FL coverage engine. Every value is a
    # measured count (never an estimate).
    stats: dict[str, int] = field(default_factory=dict)

    @property
    def has_errors(self) -> bool:
        return any(v.severity == "ERROR" for v in self.violations)

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": not self.has_errors,
            "errorCount": sum(1 for v in self.violations if v.severity == "ERROR"),
            "warningCount": sum(1 for v in self.violations if v.severity == "WARNING"),
            "stats": dict(self.stats),
            "violations": [
                {"severity": v.severity, "layer": v.layer,
                 "object": v.object, "detail": v.detail}
                for v in self.violations
            ],
        }


def _norm(path: str) -> str:
    """Normalize a generated-file path so checks work on any OS."""
    return path.replace("\\", "/")


def _strip_api_prefix(endpoint: str) -> str:
    """Spring mounts controllers under /api while api.js builds URLs from
    API_BASE (which already ends in /api); normalize both to the same form."""
    prefix = "/api"
    while endpoint.startswith(prefix):
        endpoint = endpoint[len(prefix):]
    return endpoint or "/"


def _norm_route(path: str) -> str:
    """Collapse path variables so /x/{id} and /x/${id} compare equal."""
    path = re.sub(r'\$\{[^}]*\}|\{[^}]*\}', '{}', path)
    path = re.sub(r'/+', '/', path).rstrip('/')
    return path or "/"


def _match_templated_route(verb: str, url: str, routes) -> tuple[str, str] | None:
    """Match a literal client URL (e.g. /reports/sales) to a Spring route with
    path variables (e.g. /reports/{}). Same verb, same segment count, and every
    literal segment must be equal. Returns the matched route key or None."""
    segs = url.strip("/").split("/")
    for (v, pattern) in routes:
        if v != verb or "{}" not in pattern:
            continue
        psegs = pattern.strip("/").split("/")
        if len(psegs) == len(segs) and all(p == "{}" or p == s for p, s in zip(psegs, segs)):
            return (v, pattern)
    return None


_JAVA_FIELD = re.compile(r'^\s*(?:private|protected|public)\s+([\w<>\[\], ?]+?)\s+(\w+)\s*(?:=[^;]*)?;', re.M)


def _java_fields(src: str) -> dict[str, str]:
    return {m.group(2): m.group(1).strip() for m in _JAVA_FIELD.finditer(src)
            if " static " not in m.group(0)}


def _java_base(t: str) -> str:
    """Normalize primitive/boxed Java types for compatibility comparison."""
    t = t.strip()
    boxed = {"int": "Integer", "long": "Long", "double": "Double", "float": "Float",
             "boolean": "Boolean", "short": "Short", "byte": "Byte", "char": "Character"}
    return boxed.get(t, t)

class ContractValidator:
    """Validates cross-layer naming/endpoint consistency."""

    def __init__(self, app_ir):
        self.app = app_ir
        self.report = ContractReport()

    def validate(self, generated_files: dict[str, str]) -> ContractReport:
        """Run all validations against the generated file set."""
        self._validate_api_imports(generated_files)
        self._validate_spring_endpoints(generated_files)
        self._validate_postgres_tables(generated_files)
        self._validate_http_contract(generated_files)
        return self.report

    @classmethod
    def validate_directory(cls, project_dir, app_ir=None) -> ContractReport:
        """Validate an already-generated project on disk (backend/ + frontend/).

        Used by the BL/FL metrics engine and the CLI; needs no IR, so it works
        for any generated application.
        """
        from pathlib import Path
        root = Path(project_dir)
        files: dict[str, str] = {}
        for sub, exts in (("backend", (".java",)), ("frontend/src", (".js", ".jsx")),
                          ("database", (".sql",))):
            base = root / sub
            if not base.exists():
                continue
            for p in base.rglob("*"):
                if p.is_file() and p.suffix in exts and "node_modules" not in p.parts:
                    try:
                        files[str(p.relative_to(root))] = p.read_text(encoding="utf-8", errors="ignore")
                    except OSError:
                        continue
        validator = cls(app_ir)
        return validator.validate(files)

    # ------------------------------------------------------------------

    @staticmethod
    def _spring_routes(files: dict[str, str]) -> dict[tuple[str, str], dict[str, Any]]:
        """Return {(VERB, normalized_path): {controller, dto}} from controllers."""
        routes: dict[tuple[str, str], dict[str, Any]] = {}
        for path, content in files.items():
            if not _norm(path).endswith("Controller.java"):
                continue
            m = re.search(r'@RequestMapping\(\s*(?:value\s*=\s*)?"([^"]*)"', content)
            prefix = m.group(1) if m else ""
            for mm in re.finditer(
                r'@(Get|Post|Put|Delete|Patch)Mapping(?:\(\s*(?:value\s*=\s*)?"([^"]*)"\s*\))?'
                r'\s*(?:@\w+(?:\([^)]*\))?\s*)*public\s+[^\(]+?\(([^)]*)\)',
                content,
            ):
                verb = mm.group(1).upper()
                sub = mm.group(2) or ""
                full = _norm_route(_strip_api_prefix(prefix + sub))
                body = re.search(r'@RequestBody\s+(?:@Valid\s+)?(\w+)', mm.group(3) or "")
                routes[(verb, full)] = {
                    "controller": _norm(path).split("/")[-1],
                    "dto": body.group(1) if body else None,
                }
        return routes

    def _validate_http_contract(self, files: dict[str, str]) -> None:
        """Verify each frontend service call against a real Spring route
        (HTTP method AND path), page->service wiring, DTO payload fields and
        mock-data dependencies."""
        routes = self._spring_routes(files)
        stats = self.report.stats
        stats.update({"backend_routes": len(routes), "client_calls": 0,
                      "client_calls_verified": 0, "client_calls_unverifiable": 0,
                      "unused_backend_routes": 0, "mock_dependencies": 0,
                      "pages_total": 0, "pages_with_service": 0,
                      "payload_fields_checked": 0, "payload_field_mismatches": 0})
        if not routes:
            return

        used: set[tuple[str, str]] = set()
        service_exports: dict[str, set[str]] = {}
        for path, content in files.items():
            npath = _norm(path)
            if "services/" not in npath or not npath.endswith(".js") or "__tests__" in npath:
                continue
            name = npath.split("/")[-1][:-3]
            service_exports[name] = set(re.findall(
                r'export\s+(?:async\s+)?function\s+(\w+)', content))
            if re.search(r"from\s+['\"]\./mockData['\"]", content) and \
                    "VITE_USE_MOCK_DATA" not in content:
                stats["mock_dependencies"] += 1
                self.report.violations.append(ContractViolation(
                    "ERROR", "API_CLIENT", name,
                    "service falls back to mockData without an explicit dev flag"))
            consts = dict(re.findall(r"const\s+(\w+)\s*=\s*['\"]([^'\"]+)['\"]", content))
            for cm in re.finditer(
                    r'apiClient\.(get|post|put|delete|patch)\(\s*(`[^`]*`|[\'"][^\'"]*[\'"]|\w+)', content):
                stats["client_calls"] += 1
                verb = cm.group(1).upper()
                raw = cm.group(2)
                if raw[0] in "`'\"":
                    raw = raw[1:-1]
                elif raw in consts:
                    raw = consts[raw]
                else:
                    stats["client_calls_unverifiable"] += 1
                    continue
                raw = re.sub(r'\$\{(\w+)\}', lambda mo: consts.get(mo.group(1), "{}")
                             if mo.group(1) in consts else "{}", raw)
                url = _norm_route(_strip_api_prefix(raw))
                matched = (verb, url) if (verb, url) in routes else \
                    _match_templated_route(verb, url, routes)
                if matched is not None:
                    used.add(matched)
                    stats["client_calls_verified"] += 1
                else:
                    other = [v for (v, p) in routes if p == url]
                    detail = (f"{verb} {url} not exposed by any controller"
                              + (f" (path exists for {', '.join(sorted(other))})" if other else ""))
                    self.report.violations.append(ContractViolation(
                        "ERROR", "API_CLIENT", name, detail))
        stats["unused_backend_routes"] = len([r for r in routes if r not in used])

        # Pages: wiring + mock usage
        for path, content in files.items():
            npath = _norm(path)
            if "pages/" not in npath or not npath.endswith(".jsx"):
                continue
            stats["pages_total"] += 1
            imps = re.findall(
                r'import\s+\{([^}]*)\}\s+from\s+[\'"]\.\./services/(\w+)[\'"]', content)
            if imps:
                stats["pages_with_service"] += 1
            if re.search(r"from\s+['\"].*mockData['\"]", content):
                stats["mock_dependencies"] += 1
                self.report.violations.append(ContractViolation(
                    "ERROR", "REACT", npath.split("/")[-1], "page imports mockData directly"))
            for names, svc in imps:
                if svc not in service_exports:
                    continue
                for n in [x.strip().split(" as ")[0] for x in names.split(",") if x.strip()]:
                    if n not in service_exports[svc]:
                        self.report.violations.append(ContractViolation(
                            "ERROR", "REACT", npath.split("/")[-1],
                            f"imports {n}() but {svc}.js does not export it"))

        # Payload fields: every request DTO field must exist on its entity.
        classes = {}
        for path, content in files.items():
            if _norm(path).endswith(".java"):
                classes[_norm(path).split("/")[-1][:-5]] = content
        for info in routes.values():
            dto = info["dto"]
            if not dto or dto not in classes:
                continue
            entity = dto[:-3] if dto.endswith("DTO") else dto
            if entity not in classes:
                continue
            dto_fields = _java_fields(classes[dto])
            ent_fields = _java_fields(classes[entity])
            for fname, ftype in dto_fields.items():
                stats["payload_fields_checked"] += 1
                if fname not in ent_fields:
                    # A DTO foreign-key id legitimately maps to an entity
                    # association object. Accept it only when a service
                    # really reads it (dto.getX()), i.e. there is mapping
                    # evidence; otherwise the field is silently dropped.
                    getter = "dto.get" + fname[:1].upper() + fname[1:] + "("
                    if any(getter in src for cn, src in classes.items() if cn.endswith("Service")):
                        continue
                    stats["payload_field_mismatches"] += 1
                    self.report.violations.append(ContractViolation(
                        "WARNING", "SPRING", dto, f"field '{fname}' not on entity {entity}"))
                elif _java_base(ent_fields[fname]) != _java_base(ftype):
                    stats["payload_field_mismatches"] += 1
                    self.report.violations.append(ContractViolation(
                        "WARNING", "SPRING", dto,
                        f"field '{fname}' type {ftype} != entity {ent_fields[fname]}"))

    # ------------------------------------------------------------------

    def _validate_api_imports(self, files: dict[str, str]) -> None:
        """Check React pages import functions that exist in api.js."""
        api_content = ""
        for path, content in files.items():
            if "api.js" in _norm(path) and "services/" in _norm(path):
                api_content = content
                break

        if not api_content:
            return

        # Collect exported function names from api.js
        exported: set[str] = set()
        for m in re.finditer(r'export\s+(?:async\s+)?function\s+(\w+)', api_content):
            exported.add(m.group(1))

        # Check each React page imports
        for path, content in files.items():
            norm = _norm(path)
            if "pages/" not in norm or not norm.endswith(".jsx"):
                continue
            for m in re.finditer(r'import\s+\{[^}]*\}\s+from\s+["\'].*api["\']', content):
                # Extract individual named imports
                names = re.findall(r'\b(\w+)\b', m.group(0).split('from')[0])
                names = [n for n in names if n not in ('import', 'from', 'async')]
                for name in names:
                    if name.startswith('get') or name.startswith('create') or name.startswith('update') or name.startswith('delete'):
                        if name not in exported:
                            self.report.violations.append(ContractViolation(
                                severity="ERROR",
                                layer="REACT",
                                object=_norm(path).split("/")[-1],
                                detail=f"imports {name}() but api.js does not export it",
                            ))

    def _validate_spring_endpoints(self, files: dict[str, str]) -> None:
        """Check Spring controllers expose @RequestMapping paths React needs."""
        endpoints: set[str] = set()
        for path, content in files.items():
            if _norm(path).endswith("Controller.java"):
                for m in re.finditer(r'@RequestMapping\("(/[^"]+)"\)', content):
                    endpoints.add(_strip_api_prefix(m.group(1)))

        if not endpoints:
            return

        # Collect API_BASE + endpoint references from api.js
        api_content = ""
        for path, content in files.items():
            if "api.js" in _norm(path) and "services/" in _norm(path):
                api_content = content
                break
        if not api_content:
            return

        api_endpoints: set[str] = set()
        # Match fetch(`${API_BASE}/path`) patterns
        for m in re.finditer(r'\$\{API_BASE\}(/[\w\-]+)', api_content):
            api_endpoints.add(_strip_api_prefix(m.group(1)))

        for ep in api_endpoints:
            if ep not in endpoints:
                self.report.violations.append(ContractViolation(
                    severity="ERROR",
                    layer="API_CLIENT",
                    object=ep,
                    detail=f"api.js calls {ep} but no Spring controller exposes it",
                ))

    def _validate_postgres_tables(self, files: dict[str, str]) -> None:
        """Check schema.sql defines tables for every JPA entity."""
        schema_content = ""
        for path, content in files.items():
            if path.endswith("schema.sql"):
                schema_content = content
                break
        if not schema_content:
            return
        if self.app is None:
            return

        db_tables: set[str] = set()
        for m in re.finditer(r'CREATE\s+TABLE\s+IF\s+NOT\s+EXISTS\s+"?([^"\s(]+)"?', schema_content, re.IGNORECASE):
            db_tables.add(m.group(1).lower())

        for table in self.app.tables:
            from ..naming import to_snake
            expected = to_snake(table.name)
            if expected.lower() not in db_tables:
                self.report.violations.append(ContractViolation(
                    severity="ERROR",
                    layer="POSTGRES",
                    object=table.name,
                    detail=f"table '{expected}' not found in schema.sql",
                ))
