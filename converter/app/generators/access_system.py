"""Replacements for Access-runtime-only query features (no LLM, no guessing).

Access queries can depend on things that do not exist outside Access:

* ``MSysObjects`` — the Jet system catalog. APPEND queries that copy object
  names into an application table become a *catalog refresh* service and
  DELETE queries that LEFT JOIN against it become a *catalog cleanup* service.
  Both read PostgreSQL ``pg_catalog`` for the migrated schema and also know
  every Access form/report/query name from the IR, so the stored object
  names stay the original Access names.
* ``GetCurrentUserName()`` / ``CurrentUser()`` / ``Environ("USERNAME")`` —
  replaced by the Spring Security principal (``CurrentUserService``).

Every pattern is parsed from the query SQL; unrecognised shapes are returned
as ``None`` so they stay in the manual-review list instead of being invented.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from ..naming import to_camel, to_pascal, to_snake

CURRENT_USER_FUNCS = ("GetCurrentUserName", "CurrentUser", "fOSUserName", "GetUserName")
_CU_RE = re.compile(
    r"FROM\s+\[?(\w+)\]?\s+WHERE.*?\[?(\w+)\]?\)*\s*=\s*(?:"
    + "|".join(CURRENT_USER_FUNCS) + r")\s*\(\s*\)", re.I | re.S)
_APPEND_RE = re.compile(
    r"INSERT\s+INTO\s+\[?(\w+)\]?\s*\(([^)]*)\)\s*SELECT\s+(.*?)\s+FROM\s+MSysObjects\b(.*)", re.I | re.S)
_DELETE_RE = re.compile(
    r"DELETE\b.*?FROM\s+\[?(\w+)\]?\s+LEFT\s+JOIN\s+MSysObjects\s+ON\s+\[?\w+\]?\.\[?(\w+)\]?\s*=\s*MSysObjects\.\[?Name\]?(.*)",
    re.I | re.S)
_CONST_RE = re.compile(r"""^\s*["']([^"']*)["']\s*(?:AS\s+\[?\w+\]?)?\s*$""", re.I)
_TYPE_RE = re.compile(r"MSysObjects\.\[?Type\]?\)?\s*=\s*(-?\d+)", re.I)
_EQ_CONST_RE = re.compile(r"""=\s*["']([^"']+)["']""")

# Access object type codes (MSysObjects.Type).
ACCESS_TABLE, ACCESS_QUERY, ACCESS_FORM, ACCESS_REPORT, ACCESS_MACRO, ACCESS_MODULE = 1, 5, -32768, -32764, -32766, -32761


@dataclass
class CatalogSync:
    query: str
    table: str                       # Access table name
    name_col: Optional[str] = None   # Access column receiving MSysObjects.Name
    type_col: Optional[str] = None
    id_col: Optional[str] = None
    constants: dict[str, str] = field(default_factory=dict)
    types: list[int] = field(default_factory=list)


@dataclass
class CatalogCleanup:
    query: str
    table: str
    name_col: str
    constant: Optional[str] = None


@dataclass
class CurrentUserLookup:
    query: str
    table: str
    login_col: str


def parse_catalog_sync(q) -> Optional[CatalogSync]:
    m = _APPEND_RE.search(q.sql or "")
    if not m:
        return None
    cols = [c.strip(" []") for c in m.group(2).split(",")]
    exprs = [e.strip() for e in re.split(r",(?![^(]*\))", m.group(3))]
    if len(cols) != len(exprs):
        return None
    sync = CatalogSync(q.name, m.group(1))
    for col, expr in zip(cols, exprs):
        cm = _CONST_RE.match(expr)
        fm = re.match(r"MSysObjects\.\[?(\w+)\]?", expr, re.I)
        if cm:
            sync.constants[col] = cm.group(1)
        elif fm and fm.group(1).lower() == "name":
            sync.name_col = col
        elif fm and fm.group(1).lower() == "type":
            sync.type_col = col
        elif fm and fm.group(1).lower() == "id":
            sync.id_col = col
        else:
            return None
    if not sync.name_col:
        return None
    sync.types = [int(t) for t in _TYPE_RE.findall(m.group(4))] or [ACCESS_TABLE, ACCESS_QUERY]
    return sync


def parse_catalog_cleanup(q) -> Optional[CatalogCleanup]:
    m = _DELETE_RE.search(q.sql or "")
    if not m:
        return None
    const = _EQ_CONST_RE.search(m.group(3))
    return CatalogCleanup(q.name, m.group(1), m.group(2), const.group(1) if const else None)


def parse_current_user(q) -> Optional[CurrentUserLookup]:
    m = _CU_RE.search(q.sql or "")
    if not m:
        return None
    return CurrentUserLookup(q.name, m.group(1), m.group(2))


def handled_queries(app_ir) -> dict[str, str]:
    """query name -> replacement description (used by reports / stubs)."""
    out: dict[str, str] = {}
    for q in app_ir.queries:
        if parse_catalog_sync(q):
            out[q.name] = "SystemCatalogService.refresh (pg_catalog) — POST /api/admin/system-catalog/refresh"
        elif parse_catalog_cleanup(q):
            out[q.name] = "SystemCatalogService.cleanup (pg_catalog) — POST /api/admin/system-catalog/cleanup"
        elif parse_current_user(q):
            out[q.name] = "CurrentUserService (Spring Security principal) — GET /api/current-user"
    return out


class AccessSystemGenerator:
    """Emits Java for catalog refresh/cleanup, current user and security."""

    def __init__(self, app_ir, spring):
        self.app = app_ir
        self.spring = spring
        self.pkg = spring.base_package
        self.syncs = [s for s in map(parse_catalog_sync, app_ir.queries) if s]
        self.cleanups = [c for c in map(parse_catalog_cleanup, app_ir.queries) if c]
        self.users = [u for u in map(parse_current_user, app_ir.queries) if u]

    # ---------------------------------------------------------------- helpers
    def _col(self, table: str, col: str) -> str:
        return f'"{to_snake(col)}"'

    def _table(self, name: str):
        return next((t for t in self.app.tables if t.name.lower() == name.lower()), None)

    def _admin_col(self, table) -> Optional[str]:
        for c in table.columns:
            if c.access_type in ("Yes/No", "Boolean") and re.search(r"admin", c.name, re.I):
                return c.name
        return None

    def _name_map_sql(self) -> str:
        """VALUES list: physical relation name -> (Access name, Access type)."""
        rows = []
        for t in self.app.tables:
            if (getattr(t.role, "value", t.role) or "") in ("SYSTEM", "INTERNAL"):
                continue
            rows.append((self.spring.physical_table(t.name), t.name, ACCESS_TABLE))
        for q in self.app.queries:
            # Queries are application objects (view or service); always valid.
            rows.append((None, q.name, ACCESS_QUERY))
        for f in self.app.forms:
            rows.append((None, f.name, ACCESS_FORM))
        for r in self.app.reports:
            rows.append((None, r.name, ACCESS_REPORT))
        esc = lambda v: "NULL" if v is None else "'" + str(v).replace("'", "''") + "'"
        return ",\n            ".join(f"({esc(p)}, {esc(n)}, {t})" for p, n, t in rows) or "(NULL, NULL, 0)"

    def _catalog_cte(self) -> str:
        schema = self.spring.db_schema_name or "public"
        return f"""WITH known(physical, access_name, access_type) AS (VALUES
            {self._name_map_sql()}
        ), catalog AS (
            SELECT COALESCE(k.access_name, c.relname) AS name,
                   COALESCE(k.access_type, CASE WHEN c.relkind IN ('v','m') THEN {ACCESS_QUERY} ELSE {ACCESS_TABLE} END) AS type,
                   c.oid::bigint AS id
              FROM pg_catalog.pg_class c
              JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
              LEFT JOIN known k ON k.physical = c.relname
             WHERE n.nspname = '{schema}' AND c.relkind IN ('r','p','v','m')
               AND c.relname <> 'flyway_schema_history'
               AND c.relname NOT LIKE '!_%' ESCAPE '!' AND c.relname NOT LIKE '~%'
            UNION
            SELECT k.access_name, k.access_type, NULL::bigint FROM known k WHERE k.physical IS NULL
        )"""

    # ---------------------------------------------------------------- catalog
    def _sync_sql(self, s: CatalogSync) -> str:
        t = self.spring.qualified_table(s.table)
        cols, vals = [self._col(s.table, s.name_col)], ["cat.name"]
        if s.type_col:
            cols.append(self._col(s.table, s.type_col)); vals.append("cat.type")
        if s.id_col:
            cols.append(self._col(s.table, s.id_col)); vals.append("cat.id")
        match = [f'x.{self._col(s.table, s.name_col)} = cat.name']
        for c, v in s.constants.items():
            cols.append(self._col(s.table, c)); vals.append(f"'{v}'")
            match.append(f"x.{self._col(s.table, c)} = '{v}'")
        types = ", ".join(str(x) for x in s.types)
        return (f"{self._catalog_cte()}\n        INSERT INTO {t} ({', '.join(cols)})\n"
                f"        SELECT {', '.join(vals)} FROM catalog cat\n"
                f"         WHERE cat.type IN ({types})\n"
                f"           AND NOT EXISTS (SELECT 1 FROM {t} x WHERE {' AND '.join(match)})")

    def _cleanup_sql(self, c: CatalogCleanup) -> str:
        t = self.spring.qualified_table(c.table)
        sync = next((s for s in self.syncs if s.table.lower() == c.table.lower()), None)
        where = [f"NOT EXISTS (SELECT 1 FROM catalog cat WHERE cat.name = x.{self._col(c.table, c.name_col)})"]
        if c.constant is not None:
            const_col = next((k for k, v in (sync.constants if sync else {}).items() if v == c.constant), None)
            if const_col:
                where.append(f"x.{self._col(c.table, const_col)} = '{c.constant}'")
        if sync and sync.type_col:
            # Only rows of types the catalog can prove are removed; other rows are kept.
            where.append(f"x.{self._col(c.table, sync.type_col)} IN ({', '.join(str(v) for v in sync.types)})")
        return f"{self._catalog_cte()}\n        DELETE FROM {t} x WHERE " + "\n           AND ".join(where)

    def catalog_service(self) -> str:
        methods = []
        for s in self.syncs:
            methods.append(f"""
    /** Replaces Access query {s.query} (INSERT ... FROM MSysObjects). Idempotent. */
    @Transactional
    public int {to_camel(s.query)}() {{
        return jdbc.update(\"\"\"
        {self._sync_sql(s)}
        \"\"\");
    }}""")
        for c in self.cleanups:
            methods.append(f"""
    /** Replaces Access query {c.query} (DELETE ... LEFT JOIN MSysObjects). Transactional. */
    @Transactional
    public int {to_camel(c.query)}() {{
        return jdbc.update(\"\"\"
        {self._cleanup_sql(c)}
        \"\"\");
    }}""")
        refresh = " + ".join(f"{to_camel(s.query)}()" for s in self.syncs) or "0"
        cleanup = " + ".join(f"{to_camel(c.query)}()" for c in self.cleanups) or "0"
        return f"""package {self.pkg}.service;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/**
 * Target replacement for Access queries that read MSysObjects.
 * The catalog = relations of the migrated PostgreSQL schema (pg_catalog),
 * mapped back to the original Access names, plus the Access forms/reports
 * recorded in the migration IR. No runtime dependency on Access.
 */
@Service
public class SystemCatalogService {{

    private final JdbcTemplate jdbc;

    public SystemCatalogService(JdbcTemplate jdbc) {{
        this.jdbc = jdbc;
    }}
{''.join(methods)}

    @Transactional
    public int refresh() {{
        return {refresh};
    }}

    @Transactional
    public int cleanup() {{
        return {cleanup};
    }}
}}
"""

    def catalog_controller(self) -> str:
        return f"""package {self.pkg}.controller;

import {self.pkg}.service.SystemCatalogService;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

/** Admin-only (see SecurityConfig: /api/admin/** requires ROLE_ADMIN). */
@RestController
@RequestMapping("/api/admin/system-catalog")
public class SystemCatalogController {{

    private final SystemCatalogService service;

    public SystemCatalogController(SystemCatalogService service) {{
        this.service = service;
    }}

    @PostMapping("/refresh")
    public Map<String, Integer> refresh() {{
        return Map.of("inserted", service.refresh());
    }}

    @PostMapping("/cleanup")
    public Map<String, Integer> cleanup() {{
        return Map.of("deleted", service.cleanup());
    }}
}}
"""

    # ---------------------------------------------------------------- user
    def current_user_service(self) -> str:
        u = self.users[0] if self.users else None
        if u:
            sql = (f"SELECT * FROM {self.spring.qualified_table(u.table)} "
                   f"WHERE {self._col(u.table, u.login_col)} = ?").replace('"', '\\"')
            lookup = f'jdbc.queryForList("{sql}", login)'
            body = f"""        List<Map<String, Object>> rows = {lookup};
        return rows.isEmpty() ? Optional.empty() : Optional.of(rows.get(0));"""
            doc = f"Replaces Access query {u.query}: {u.table}.{u.login_col} = GetCurrentUserName()."
        else:
            body = "        return Optional.empty();"
            doc = "No Access query referenced the current user; returns the login only."
        return f"""package {self.pkg}.service;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Map;
import java.util.Optional;

/** {doc} */
@Service
public class CurrentUserService {{

    private final JdbcTemplate jdbc;

    public CurrentUserService(JdbcTemplate jdbc) {{
        this.jdbc = jdbc;
    }}

    /** Login of the authenticated principal (replaces the VBA user-name function). */
    public Optional<String> currentLogin() {{
        Authentication a = SecurityContextHolder.getContext().getAuthentication();
        if (a == null || !a.isAuthenticated() || "anonymousUser".equals(a.getName())) {{
            return Optional.empty();
        }}
        return Optional.of(a.getName());
    }}

    public Optional<Map<String, Object>> findByLogin(String login) {{
{body}
    }}

    public Optional<Map<String, Object>> currentUser() {{
        return currentLogin().flatMap(this::findByLogin);
    }}
}}
"""

    def current_user_controller(self) -> str:
        return f"""package {self.pkg}.controller;

import {self.pkg}.service.CurrentUserService;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.bind.annotation.*;

import java.util.LinkedHashMap;
import java.util.Map;

@RestController
@RequestMapping("/api/current-user")
public class CurrentUserController {{

    private final CurrentUserService service;

    public CurrentUserController(CurrentUserService service) {{
        this.service = service;
    }}

    /** 401 when anonymous, 404 when the login has no employee row. */
    @GetMapping
    public ResponseEntity<Map<String, Object>> get() {{
        var login = service.currentLogin();
        if (login.isEmpty()) {{
            return ResponseEntity.status(401).build();
        }}
        var row = service.findByLogin(login.get());
        if (row.isEmpty()) {{
            return ResponseEntity.notFound().build();
        }}
        Authentication a = SecurityContextHolder.getContext().getAuthentication();
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("login", login.get());
        body.put("roles", a.getAuthorities().stream().map(GrantedAuthority::getAuthority).toList());
        body.put("record", row.get());
        return ResponseEntity.ok(body);
    }}
}}
"""

    def security_config(self) -> str:
        u = self.users[0] if self.users else None
        admin_sql = "null"
        if u:
            t = self._table(u.table)
            adm = self._admin_col(t) if t else None
            if adm:
                sql = (f"SELECT COUNT(*) FROM {self.spring.qualified_table(u.table)} "
                       f"WHERE {self._col(u.table, u.login_col)} = ? AND {self._col(u.table, adm)} = TRUE")
                admin_sql = '"' + sql.replace('"', '\\"') + '"'
        return f"""package {self.pkg}.config;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.config.Customizer;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.AnonymousAuthenticationFilter;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Set;
import java.util.stream.Collectors;

/**
 * MANUAL COMPLETION ITEM: the Access source has no verifiable authentication
 * (it trusted the Windows login via a VBA function). This configuration is a
 * development-safe replacement: when app.security.dev-header-auth=true the
 * login is taken from the X-User-Login header (behind a trusted proxy /
 * local dev only). Replace with OIDC/JWT before production.
 * ROLE_ADMIN = login listed in app.security.admin-logins or flagged admin
 * in the employee table. /api/admin/** and all writes require a login.
 */
@Configuration
public class SecurityConfig {{

    private static final String ADMIN_SQL = {admin_sql};

    @Bean
    SecurityFilterChain filterChain(HttpSecurity http, JdbcTemplate jdbc,
            @Value("${{app.security.dev-header-auth:false}}") boolean devHeader,
            @Value("${{app.security.admin-logins:}}") String adminLogins) throws Exception {{
        Set<String> admins = Arrays.stream(adminLogins.split(","))
            .map(String::trim).filter(s -> !s.isEmpty()).collect(Collectors.toSet());
        http.csrf(c -> c.disable())
            .cors(Customizer.withDefaults())
            .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            .authorizeHttpRequests(a -> a
                .requestMatchers("/api/admin/**").hasRole("ADMIN")
                .requestMatchers("/api/current-user").permitAll()
                .requestMatchers(HttpMethod.GET, "/api/**").permitAll()
                .requestMatchers("/api/**").authenticated()
                .anyRequest().permitAll());
        if (devHeader) {{
            http.addFilterBefore(new HeaderLoginFilter(jdbc, admins), AnonymousAuthenticationFilter.class);
        }}
        return http.build();
    }}

    static final class HeaderLoginFilter extends OncePerRequestFilter {{
        private final JdbcTemplate jdbc;
        private final Set<String> admins;

        HeaderLoginFilter(JdbcTemplate jdbc, Set<String> admins) {{
            this.jdbc = jdbc;
            this.admins = admins;
        }}

        @Override
        protected void doFilterInternal(HttpServletRequest req, HttpServletResponse res, FilterChain chain)
                throws ServletException, IOException {{
            String login = req.getHeader("X-User-Login");
            if (login != null && !login.isBlank()) {{
                login = login.trim();
                List<SimpleGrantedAuthority> roles = new ArrayList<>();
                roles.add(new SimpleGrantedAuthority("ROLE_USER"));
                boolean admin = admins.contains(login);
                if (!admin && ADMIN_SQL != null) {{
                    try {{
                        Integer n = jdbc.queryForObject(ADMIN_SQL, Integer.class, login);
                        admin = n != null && n > 0;
                    }} catch (RuntimeException ignored) {{
                        admin = false;
                    }}
                }}
                if (admin) {{
                    roles.add(new SimpleGrantedAuthority("ROLE_ADMIN"));
                }}
                SecurityContextHolder.getContext().setAuthentication(
                    new UsernamePasswordAuthenticationToken(login, null, roles));
            }}
            chain.doFilter(req, res);
        }}
    }}
}}
"""

    def generate(self) -> dict[str, str]:
        """Relative (to the java package root) path -> source."""
        files = {
            "config/SecurityConfig.java": self.security_config(),
            "service/CurrentUserService.java": self.current_user_service(),
            "controller/CurrentUserController.java": self.current_user_controller(),
        }
        if self.syncs or self.cleanups:
            files["service/SystemCatalogService.java"] = self.catalog_service()
            files["controller/SystemCatalogController.java"] = self.catalog_controller()
        return files
