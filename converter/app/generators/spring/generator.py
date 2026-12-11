"""Spring Boot backend generator - JPA entities, repositories, services, controllers.

Spec section 43: Use standard Spring layered architecture.
Controller → Service → Repository → Entity/DTO
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional


class SpringBootGenerator:
    """Generates Spring Boot backend from ApplicationIR."""

    def __init__(
        self,
        app_ir,
        *,
        base_package: str = "com.generated.app",
        app_name: Optional[str] = None,
        report_strategy: str = "pdf",
        db_schema_name: Optional[str] = None,
        db_region: Optional[str] = None,
    ):
        import re as _re
        self.app = app_ir
        self.base_package = base_package
        self.app_name = app_name or app_ir.application_name
        self.package_path = base_package.replace(".", "/")
        self.report_strategy = report_strategy

        def _clean(v):
            if not v or not str(v).strip():
                return None
            return _re.sub(r"[^a-z0-9_]+", "_", str(v).strip().lower()).strip("_") or None

        self.db_schema_name = _clean(db_schema_name)
        self.db_region = _clean(db_region)
        self.warnings: list[str] = []
        self._pk_map: dict[str, str] = {}
        self._fk_map: dict[str, list[dict]] = {}
        # Populated by _generate_reports(); drives the optional PDF dependency.
        self.report_definitions: list = []
        self._needs_pdf_dependency = False
        # Per-action macro conversion rows (filled by generate()).
        self.macro_actions: list[dict] = []

        # Analyze keys
        self._analyze_keys()

    def generate(self, output_dir: str | Path) -> dict[str, str]:
        """Generate all Spring Boot files and return a map of path -> content."""
        output_dir = Path(output_dir)
        files: dict[str, str] = {}

        # Generate directory structure
        src_main = output_dir / "src" / "main" / "java" / self.package_path
        src_test = output_dir / "src" / "test" / "java" / self.package_path
        resources = output_dir / "src" / "main" / "resources"

        # Generate entities
        for table in self.app.tables:
            if table.role in ("SYSTEM", "INTERNAL"):
                continue
            entity_name = self._to_pascal(table.name)
            entity_content = self._generate_entity(table)
            files[str(src_main / "entity" / f"{entity_name}.java")] = entity_content
            if self._composite_pk.get(table.name):
                files[str(src_main / "entity" / f"{entity_name}Id.java")] = self._generate_id_class(table)
                files[str(src_test / "entity" / f"{entity_name}IdTest.java")] = self._generate_id_class_test(table)

        # Generate repositories
        for table in self.app.tables:
            if table.role in ("SYSTEM", "INTERNAL"):
                continue
            entity_name = self._to_pascal(table.name)
            repo_content = self._generate_repository(table)
            files[str(src_main / "repository" / f"{entity_name}Repository.java")] = repo_content

        # Generate services
        for table in self.app.tables:
            if table.role in ("SYSTEM", "INTERNAL"):
                continue
            entity_name = self._to_pascal(table.name)
            service_content = self._generate_service(table)
            files[str(src_main / "service" / f"{entity_name}Service.java")] = service_content

        # Generate controllers
        # LOOKUP tables get the same full CRUD controller as any other table:
        # the React layer generates create/update/delete calls for them, and
        # Access lookup tables are editable in the source application. A
        # read-only controller left those calls pointing at routes that did
        # not exist (HTTP 405/404).
        for table in self.app.tables:
            if table.role in ("SYSTEM", "INTERNAL"):
                continue
            entity_name = self._to_pascal(table.name)
            ctrl_content = self._generate_controller(table)
            files[str(src_main / "controller" / f"{entity_name}Controller.java")] = ctrl_content

        # Generate DTOs
        for table in self.app.tables:
            if table.role in ("SYSTEM",):
                continue
            entity_name = self._to_pascal(table.name)
            dto_content = self._generate_dto(table)
            files[str(src_main / "dto" / f"{entity_name}DTO.java")] = dto_content

        # Access-runtime replacements: MSysObjects queries -> pg_catalog
        # services, GetCurrentUserName() -> Spring Security principal.
        from ..access_system import AccessSystemGenerator, handled_queries
        self.handled_queries = handled_queries(self.app)
        for rel, content in AccessSystemGenerator(self.app, self).generate().items():
            files[str(src_main / rel)] = content
        files[str(resources / "db" / "migration" / "README.md")] = (
            "Flyway is the ONLY runtime migration mechanism (spring.flyway.*).\n"
            "V1 creates the schema/tables exactly as mapped by the JPA entities; V2 creates views.\n"
            "database/schema-reconciled.sql is an LLM analysis artifact for review only.\n")
        files[str(src_test / "SchemaMigrationIT.java")] = self._generate_migration_it()

        # Generate query stubs for unconverted Access queries (spec section 18)
        query_stubs = self._generate_query_stubs()
        if query_stubs:
            files[str(src_main / "service" / "QueryStubs.java")] = query_stubs

        # Semantic conversion layer (plan §8-13): Access compatibility
        # runtime, VBA module services, executable decomposed queries.
        for name, content in self._generate_semantic_layer().items():
            files[str(src_main / name)] = content

        # Macros -> executable MacroService / MacroController (conditions are
        # translated, actions become typed directives; untranslatable items
        # stay explicit manual_review directives and are reported below).
        from ..macro_service import generate_macro_files
        macro_files, self.macro_actions = generate_macro_files(self.app, self.base_package)
        for rel, content in macro_files.items():
            files[str(src_main / rel)] = content
        for row in self.macro_actions:
            if row["status"] != "implemented":
                self.warnings.append(
                    f"MANUAL_REVIEW macro {row['macro']}#{row['index']} {row['action']}: {row['reason']}")

        # Generate main application class (spec section 43 / Fix 7)
        files[str(src_main / "Application.java")] = self._generate_application_class()

        # Generate web / CORS configuration (Fix 8)
        files[str(src_main / "config" / "WebConfig.java")] = self._generate_cors_config()
        files[str(src_main / "exception" / "GlobalExceptionHandler.java")] = \
            self._generate_exception_handler()
        # Generate reports (spec section 20) before the pom, which may need
        # the PDF dependency.
        for name, content in self._generate_reports().items():
            files[str(src_main / "report" / name)] = content

        # Generate configuration
        files[str(resources / "application.yml")] = self._generate_application_yml()

        # Generate pom.xml
        files[str(output_dir / "pom.xml")] = self._generate_pom()

        # Modernization artifacts derived from the analysed Access file:
        # VBA AST confidence, SQL translation, Jasper reports, Flyway /
        # Liquibase + data validation, manual-review report, JUnit tests.
        try:
            from ..modernization import ModernizationGenerator
            mg = ModernizationGenerator(self.app, self, base_package=self.base_package)
            extras = mg.generate()
            for rel, content in extras.items():
                files[str(output_dir / rel)] = content
            # Translated SELECT queries are live (view + REST endpoint): no stub.
            self.handled_queries.update({q: "AccessQueryController" for q, _sql in mg.view_queries})
            stubs_path = str(src_main / "service" / "QueryStubs.java")
            stubs = self._generate_query_stubs()
            if stubs:
                files[stubs_path] = stubs
            else:
                files.pop(stubs_path, None)
        except Exception as exc:  # never fail the main generation
            self.warnings.append(f"Modernization artifacts skipped: {type(exc).__name__}: {exc}")

        return files

    def _generate_reports(self) -> dict[str, str]:
        """Generate the report package from the IR's reports."""
        from ...reporting.model import build_report_definitions
        from ...reporting.spring_reports import SpringReportGenerator
        self.report_definitions = build_report_definitions(self.app)
        if not self.report_definitions:
            return {}

        generator = SpringReportGenerator(
            self.report_definitions,
            base_package=self.base_package,
            report_strategy=self.report_strategy,
        )
        self._needs_pdf_dependency = generator.needs_pdf_dependency

        for definition in generator.skipped:
            reason = "; ".join(definition.blockers) or "no report SQL could be produced"
            self.warnings.append(f"report {definition.name} not generated: {reason}")

        return generator.generate()

    # ------------------------------------------------------------- semantic layer

    def _generate_semantic_layer(self) -> dict[str, str]:
        """Access runtime package + VBA services + executable queries.

        Plan §8-13. Everything derives from the IR: module names drive
        service naming, query SQL drives decomposition. Objects whose
        strategy blocks generation stay in QueryStubs with reasons.
        """
        from ...generators.java_compat import RuntimeUsage, emit_runtime_files
        from ...generators.vba_service import convert_module
        from ...query_engine import build_query_plans, \
            generate_query_service_java, generate_query_controller_java
        from ...strategy import ConversionStrategyResolver

        files: dict[str, str] = {}
        resolver = ConversionStrategyResolver(self.app)

        # 1) VBA modules -> services
        usage = RuntimeUsage()
        module_results = []
        state_map: dict[str, dict] = {}
        for module in self.app.vba_modules:
            if not module.procedures:
                self.warnings.append(
                    f"VBA module {module.name} has no parsed procedures; "
                    f"left for manual review")
                continue
            decision = resolver.resolve_module(module)
            if decision.blocked:
                self.warnings.append(
                    f"VBA module {module.name}: {decision.strategy.value} "
                    f"({', '.join(decision.reasons)})")
                continue
            result = convert_module(module, usage)
            usage.conversion = True
            usage.error_handling = True
            module_results.append(result)
            state_map[module.name] = result.procedure_states
            files[str(Path("service") / f"{result.class_name}.java")] = \
                result.java_source
            for note in result.notes:
                self.warnings.append(f"VBA {module.name}.{note}")

        # 2) queries -> decomposition plans (skip functions with markers)
        blocked = set()
        for result in module_results:
            blocked.update(result.manual_review_procedures)
        plans, deferred = build_query_plans(self.app, state_map, blocked)
        self.query_plans = plans
        self.deferred_queries = deferred

        # 3) query services + controller
        for plan in plans:
            java_src = generate_query_service_java(plan, self.base_package)
            files[str(Path("service") / f"{plan.service_class}.java")] = java_src
        if plans:
            files[str(Path("controller") / "QueryServicesController.java")] = \
                generate_query_controller_java(plans, self.base_package)

        # 4) compatibility runtime (only classes actually needed)
        for result in module_results:
            pass  # usage flags were filled during conversion
        runtime = emit_runtime_files(self.base_package, usage)
        for name, content in runtime.items():
            files[str(Path("access") / name)] = content
        return files

    def write(self, output_dir: str | Path) -> None:
        """Generate and write all files to disk."""
        output_dir = Path(output_dir)
        files = self.generate(output_dir)

        for path, content in files.items():
            file_path = Path(path)
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(content, encoding="utf-8")

    # ---------------------------------------------------------------- helpers

    def _analyze_keys(self) -> None:
        """Analyze primary and foreign keys.

        Single-column keys go to ``_pk_map``; multi-column Access keys go to
        ``_composite_pk`` and become an ``@IdClass`` (never a single id).
        """
        self._composite_pk: dict[str, list[str]] = {}
        # Find primary keys
        for table in self.app.tables:
            for idx in table.indexes:
                if idx.primary and idx.columns:
                    if len(idx.columns) > 1:
                        self._composite_pk[table.name] = list(idx.columns)
                    else:
                        self._pk_map[table.name] = idx.columns[0]
                    break

        # Build FK map
        for rel in self.app.relationships:
            child = rel.child_table
            if child not in self._fk_map:
                self._fk_map[child] = []
            for i, col in enumerate(rel.child_columns):
                self._fk_map[child].append({
                    "column": col,
                    "parent_table": rel.parent_table,
                    "parent_column": rel.parent_columns[i] if i < len(rel.parent_columns) else rel.parent_columns[0],
                })

    def physical_table(self, name: str) -> str:
        """Physical table name — the ONE naming rule shared by JPA and migrations."""
        table_name = self._to_snake(name)
        if self.db_region and not table_name.endswith(f"_{self.db_region}"):
            table_name = f"{table_name}_{self.db_region}"
        return table_name

    def qualified_table(self, name: str) -> str:
        t = f'"{self.physical_table(name)}"'
        return f'"{self.db_schema_name}".{t}' if self.db_schema_name else t

    def composite_key(self, table) -> list:
        """Column objects of a composite primary key (empty if not composite)."""
        names = self._composite_pk.get(table.name) or []
        by = {c.name: c for c in table.columns}
        return [by[n] for n in names if n in by]

    def _generate_id_class(self, table) -> str:
        entity = self._to_pascal(table.name)
        cols = self.composite_key(table)
        fields = "\n".join(f"    private {self._map_java_type(c.access_type)} {self._to_camel(c.name)};" for c in cols)
        params = ", ".join(f"{self._map_java_type(c.access_type)} {self._to_camel(c.name)}" for c in cols)
        assigns = "\n".join(f"        this.{self._to_camel(c.name)} = {self._to_camel(c.name)};" for c in cols)
        acc = "\n".join(
            f"    public {self._map_java_type(c.access_type)} get{self._to_pascal(self._to_camel(c.name))}() {{ return {self._to_camel(c.name)}; }}\n"
            f"    public void set{self._to_pascal(self._to_camel(c.name))}({self._map_java_type(c.access_type)} v) {{ this.{self._to_camel(c.name)} = v; }}"
            for c in cols)
        eq = " && ".join(f"Objects.equals({self._to_camel(c.name)}, o.{self._to_camel(c.name)})" for c in cols)
        hs = ", ".join(self._to_camel(c.name) for c in cols)
        return f"""package {self.base_package}.entity;

import java.io.Serializable;
import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.Objects;

/** Composite primary key of Access table {table.name} ({', '.join(c.name for c in cols)}). */
public class {entity}Id implements Serializable {{
{fields}

    public {entity}Id() {{}}

    public {entity}Id({params}) {{
{assigns}
    }}

{acc}

    @Override
    public boolean equals(Object other) {{
        if (this == other) return true;
        if (!(other instanceof {entity}Id o)) return false;
        return {eq};
    }}

    @Override
    public int hashCode() {{
        return Objects.hash({hs});
    }}

    @Override
    public String toString() {{
        return "{entity}Id[" + {' + "," + '.join(hs.split(', '))} + "]";
    }}
}}
"""

    def _generate_entity(self, table) -> str:
        """Generate JPA entity class."""
        entity_name = self._to_pascal(table.name)
        table_name = self.physical_table(table.name)
        table_annotation = (
            f'@Table(name = "{table_name}", schema = "{self.db_schema_name}")'
            if self.db_schema_name else f'@Table(name = "{table_name}")'
        )
        pk_col = self._pk_map.get(table.name)
        comp = set(self._composite_pk.get(table.name) or [])

        lines = [
            f"package {self.base_package}.entity;",
            "",
            "import jakarta.persistence.*;",
            "import java.math.BigDecimal;",
            "import java.time.LocalDateTime;",
            "",
            f"/** JPA entity for {table.name}. */",
            f"@Entity",
            table_annotation,
        ]
        if comp:
            lines.append(f"@IdClass({entity_name}Id.class)")
        lines.append(f"public class {entity_name} {{")

        # If no primary key was defined, synthesize a surrogate key
        if pk_col is None and not comp:
            lines.append("    @Id")
            lines.append("    @GeneratedValue(strategy = GenerationType.IDENTITY)")
            lines.append('    @Column(name = "generated_id")')
            lines.append("    private Long generatedId;")
            lines.append("")
            self.warnings.append(
                f"Table {table.name} has no primary key — synthetic 'generated_id' added"
            )

        # Fields
        for col in table.columns:
            field_name = self._to_camel(col.name)
            java_type = self._map_java_type(col.access_type)

            # Annotations
            anns = []

            if col.name == pk_col or col.name in comp:
                anns.append("@Id")
                if col.auto_number and col.name == pk_col:
                    anns.append(f'@GeneratedValue(strategy = GenerationType.IDENTITY)')

            col_name = self._to_snake(col.name)
            if col_name != field_name:
                anns.append(f'@Column(name = "{col_name}")')
            else:
                anns.append("@Column")

            if not col.allow_null:
                anns[-1] = anns[-1].replace(")", ", nullable = false)")

            if col.unique:
                anns[-1] = anns[-1].replace(")", ", unique = true)")

            # Check for FK relationship (key columns of an @IdClass stay scalar)
            fks = [] if col.name in comp else self._fk_map.get(table.name, [])
            for fk in fks:
                if fk["column"] == col.name:
                    parent_entity = self._to_pascal(fk["parent_table"])
                    anns = [f"@ManyToOne", f"@JoinColumn(name = \"{col_name}\")"]
                    java_type = parent_entity
                    field_name = self._to_camel(col.name)
                    break

            for ann in anns:
                lines.append(f"    {ann}")
            lines.append(f"    private {java_type} {field_name};")
            lines.append("")

        # Constructors
        lines.append(f"    public {entity_name}() {{}}")
        lines.append("")

        # Getters and Setters (include synthetic PK if added)
        if pk_col is None and not comp:
            lines.append("    public Long getGeneratedId() { return generatedId; }")
            lines.append("    public void setGeneratedId(Long generatedId) { this.generatedId = generatedId; }")
            lines.append("")

        for col in table.columns:
            field_name = self._to_camel(col.name)
            java_type = self._map_java_type(col.access_type)

            # Check for FK
            fks = [] if col.name in comp else self._fk_map.get(table.name, [])
            actual_field = field_name
            actual_type = java_type
            for fk in fks:
                if fk["column"] == col.name:
                    actual_field = self._to_camel(fk["parent_table"])
                    actual_type = self._to_pascal(fk["parent_table"])
                    break

            lines.append(f"    public {actual_type} get{self._to_pascal(actual_field)}() {{ return {actual_field}; }}")
            lines.append(f"    public void set{self._to_pascal(actual_field)}({actual_type} {actual_field}) {{ this.{actual_field} = {actual_field}; }}")
            lines.append("")

        lines.append("}")
        return "\n".join(lines)

    def _generate_repository(self, table) -> str:
        """Generate Spring Data JPA repository."""
        entity_name = self._to_pascal(table.name)
        pk_type = self._get_pk_type(table)
        id_import = (f"import {self.base_package}.entity.{entity_name}Id;\n"
                     if self._composite_pk.get(table.name) else "")

        return f"""package {self.base_package}.repository;

import {self.base_package}.entity.{entity_name};
{id_import}import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for {entity_name} entities.
 */
@Repository
public interface {entity_name}Repository extends JpaRepository<{entity_name}, {pk_type}> {{
    // Custom query methods can be added here
}}
"""

    def _dto_mapping(self, table) -> tuple[list[str], list[str], list[str]]:
        """Build real DTO->entity mapping code from table metadata.

        Returns (create_lines, update_lines, extra_imports_and_fields).
        Primary keys that the database generates are never copied from the
        client. Foreign-key columns are resolved to the parent entity through
        the parent repository; a missing parent raises HTTP 400 instead of
        silently storing null.
        """
        pk_col = self._pk_map.get(table.name)
        comp = set(self._composite_pk.get(table.name) or [])
        generated = {t.name for t in self.app.tables if t.role not in ("SYSTEM", "INTERNAL")}
        fks = {fk["column"]: fk for fk in self._fk_map.get(table.name, []) if fk["column"] not in comp}
        parents: dict[str, str] = {}      # parent entity -> repo field name
        body: list[str] = []
        for col in table.columns:
            pascal = self._to_pascal(self._to_camel(col.name))
            is_pk = col.name == pk_col or col.name in comp
            fk = fks.get(col.name)
            if fk and fk["parent_table"] in generated:
                parent = self._to_pascal(fk["parent_table"])
                repo = f"{self._to_camel(fk['parent_table'])}Repository"
                parents[parent] = repo
                setter = self._to_pascal(self._to_camel(fk["parent_table"]))
                getter = f"dto.get{pascal}()"
                body.append(
                    f"        if ({getter} != null) {{\n"
                    f"            entity.set{setter}({repo}.findById({getter}).orElseThrow(() ->\n"
                    f"                new ResponseStatusException(HttpStatus.BAD_REQUEST,\n"
                    f"                    \"{parent} not found: \" + {getter})));\n"
                    f"        }} else {{\n"
                    f"            entity.set{setter}(null);\n"
                    f"        }}")
                continue
            if is_pk and col.auto_number:
                continue                  # database-generated key
            if is_pk:
                body.append(f"        __PK__entity.set{pascal}(dto.get{pascal}());")
            else:
                body.append(f"        entity.set{pascal}(dto.get{pascal}());")
        create = [b.replace("__PK__", "") for b in body]
        update = [b for b in body if not b.startswith("        __PK__")]   # never change the key on update
        return create, update, [f"{p}|{r}" for p, r in parents.items()]

    def _generate_service(self, table) -> str:
        """Generate service layer class."""
        entity_name = self._to_pascal(table.name)
        var_name = self._to_camel(table.name)
        pk_type = self._get_pk_type(table)
        create_map, update_map, parents = self._dto_mapping(table)
        parent_imports = "".join(
            f"import {self.base_package}.repository.{p.split('|')[0]}Repository;\n"
            for p in parents if p.split('|')[0] != entity_name)
        parent_fields = "".join(
            f"\n    @Autowired\n    private {p.split('|')[0]}Repository {p.split('|')[1]};\n"
            for p in parents if p.split('|')[0] != entity_name)
        # Self-referencing FKs reuse the table's own repository field (skipped above).
        create_body = "\n".join(create_map)
        update_body = "\n".join(update_map)
        id_import = (f"import {self.base_package}.entity.{entity_name}Id;\n"
                     if self._composite_pk.get(table.name) else "")

        return f"""package {self.base_package}.service;

import {self.base_package}.entity.{entity_name};
{id_import}import {self.base_package}.repository.{entity_name}Repository;
{parent_imports}import {self.base_package}.dto.{entity_name}DTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for {entity_name} operations.
 */
@Service
@Transactional
public class {entity_name}Service {{

    @Autowired
    private {entity_name}Repository {var_name}Repository;
{parent_fields}
    @Transactional(readOnly = true)
    public List<{entity_name}> findAll() {{
        return {var_name}Repository.findAll();
    }}

    @Transactional(readOnly = true)
    public Optional<{entity_name}> findById({pk_type} id) {{
        return {var_name}Repository.findById(id);
    }}

    public {entity_name} create({entity_name}DTO dto) {{
        {entity_name} entity = new {entity_name}();
{create_body}
        return {var_name}Repository.save(entity);
    }}

    public {entity_name} update({pk_type} id, {entity_name}DTO dto) {{
        {entity_name} entity = {var_name}Repository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "{entity_name} not found: " + id));
{update_body}
        return {var_name}Repository.save(entity);
    }}

    public void delete({pk_type} id) {{
        if (!{var_name}Repository.existsById(id)) {{
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "{entity_name} not found: " + id);
        }}
        {var_name}Repository.deleteById(id);
    }}
}}
"""

    def _generate_controller(self, table) -> str:
        """Generate REST controller."""
        entity_name = self._to_pascal(table.name)
        var_name = self._to_camel(table.name)
        endpoint = self._to_kebab(table.name)
        pk_type = self._get_pk_type(table)
        comp = self.composite_key(table)
        if comp:
            vars_ = [self._to_camel(c.name) for c in comp]
            id_path = "/" + "/".join("{" + v + "}" for v in vars_)
            id_params = ", ".join(f"@PathVariable {self._map_java_type(c.access_type)} {v}"
                                  for c, v in zip(comp, vars_))
            id_build = f"        {pk_type} id = new {pk_type}({', '.join(vars_)});\n"
            id_import = f"import {self.base_package}.entity.{pk_type};\n"
        else:
            id_path, id_params, id_build, id_import = "/{id}", f"@PathVariable {pk_type} id", "", ""

        return f"""package {self.base_package}.controller;

import {self.base_package}.entity.{entity_name};
{id_import}import {self.base_package}.service.{entity_name}Service;
import {self.base_package}.dto.{entity_name}DTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for {entity_name} operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/{endpoint}")
public class {entity_name}Controller {{

    @Autowired
    private {entity_name}Service {var_name}Service;

    @GetMapping
    public List<{entity_name}> getAll() {{
        return {var_name}Service.findAll();
    }}

    @GetMapping("{id_path}")
    public ResponseEntity<{entity_name}> getById({id_params}) {{
{id_build}        return {var_name}Service.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }}

    @PostMapping
    public {entity_name} create(@Valid @RequestBody {entity_name}DTO dto) {{
        return {var_name}Service.create(dto);
    }}

    @PutMapping("{id_path}")
    public {entity_name} update({id_params}, @Valid @RequestBody {entity_name}DTO dto) {{
{id_build}        return {var_name}Service.update(id, dto);
    }}

    @DeleteMapping("{id_path}")
    public ResponseEntity<Void> delete({id_params}) {{
{id_build}        {var_name}Service.delete(id);
        return ResponseEntity.ok().build();
    }}
}}
"""

    def _generate_lookup_controller(self, table) -> str:
        """Generate read-only controller for lookup tables."""
        entity_name = self._to_pascal(table.name)
        var_name = self._to_camel(table.name)
        endpoint = self._to_kebab(table.name)

        return f"""package {self.base_package}.controller;

import {self.base_package}.entity.{entity_name};
import {self.base_package}.repository.{entity_name}Repository;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * Read-only controller for {entity_name} lookup data.
 */
@RestController
@RequestMapping("/api/{endpoint}")
public class {entity_name}Controller {{

    @Autowired
    private {entity_name}Repository {var_name}Repository;

    @GetMapping
    public List<{entity_name}> getAll() {{
        return {var_name}Repository.findAll();
    }}
}}
"""

    @staticmethod
    def _dto_constraints(col) -> list[str]:
        """Bean-validation annotations derived ONLY from the column's Access metadata."""
        out: list[str] = []
        # `is_calculated` is True on every column in extracted IRs, so only a
        # non-empty calculated_expression proves a real calculated column.
        calculated = bool(getattr(col, "is_calculated", False)
                          and (getattr(col, "calculated_expression", "") or "").strip())
        generated = col.primary_key or col.auto_number or calculated
        has_default = bool((getattr(col, "default_value", None) or "").strip())
        if col.required and not generated and not has_default:
            out.append(f'@NotNull(message = "{col.name} is required")')
        if (col.access_type in ("Short Text", "Text") and (col.size or 0) > 0):
            out.append(f'@Size(max = {int(col.size)}, message = "{col.name} must be at most {int(col.size)} characters")')
        return out

    def _generate_exception_handler(self) -> str:
        """Maps validation / constraint failures to structured 400/409 responses."""
        return f"""package {self.base_package}.exception;

import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

import java.util.LinkedHashMap;
import java.util.Map;

/** Returns {{"message": ..., "errors": {{field: message}}}} so the React form can show field errors. */
@RestControllerAdvice
public class GlobalExceptionHandler {{

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<Map<String, Object>> handleValidation(MethodArgumentNotValidException ex) {{
        Map<String, String> errors = new LinkedHashMap<>();
        ex.getBindingResult().getFieldErrors()
            .forEach(fe -> errors.putIfAbsent(fe.getField(), fe.getDefaultMessage()));
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("message", "Validation failed");
        body.put("errors", errors);
        return ResponseEntity.status(HttpStatus.BAD_REQUEST).body(body);
    }}

    @ExceptionHandler(DataIntegrityViolationException.class)
    public ResponseEntity<Map<String, Object>> handleIntegrity(DataIntegrityViolationException ex) {{
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("message", "The record violates a database constraint (duplicate value or missing/in-use reference).");
        return ResponseEntity.status(HttpStatus.CONFLICT).body(body);
    }}
}}
"""

    def _generate_dto(self, table) -> str:
        """Generate DTO class."""
        entity_name = self._to_pascal(table.name)

        lines = [
            f"package {self.base_package}.dto;",
            "",
            "import jakarta.validation.constraints.NotNull;",
            "import jakarta.validation.constraints.Size;",
            "import java.math.BigDecimal;",
            "import java.time.LocalDateTime;",
            "",
            f"/** DTO for {entity_name}. Constraints come from the Access column metadata only. */",
            f"public class {entity_name}DTO {{",
        ]

        # Fields (same as entity but without JPA annotations)
        for col in table.columns:
            field_name = self._to_camel(col.name)
            java_type = self._map_java_type(col.access_type)
            for ann in self._dto_constraints(col):
                lines.append(f"    {ann}")
            lines.append(f"    private {java_type} {field_name};")

        lines.append("")

        # Getters and Setters
        for col in table.columns:
            field_name = self._to_camel(col.name)
            java_type = self._map_java_type(col.access_type)
            lines.append(f"    public {java_type} get{self._to_pascal(field_name)}() {{ return {field_name}; }}")
            lines.append(f"    public void set{self._to_pascal(field_name)}({java_type} {field_name}) {{ this.{field_name} = {field_name}; }}")
            lines.append("")

        lines.append("}")
        return "\n".join(lines)

    def _generate_query_stubs(self) -> str:
        """Generate TODO stubs for Access queries not converted to endpoints.

        Queries that reference custom VBA functions or unsupported features are
        not automatically converted. This file lists them with their original
        SQL so nothing is silently dropped.
        """
        # Built-in Access functions that the SQL translator handles
        _BUILTIN_FUNCS = {
            'Nz', 'IIf', 'Format', 'DatePart', 'DateAdd', 'DateDiff',
            'Year', 'Month', 'Day', 'Now', 'Date', 'Time',
            'Trim', 'UCase', 'LCase', 'Left', 'Right', 'Mid',
            'Len', 'InStr', 'Val', 'CStr', 'CInt', 'CLng', 'CDbl',
            'CBool', 'CDate', 'IsNull', 'IsNumeric',
        }

        stubs = []
        handled = getattr(self, "handled_queries", {}) or {}
        for query in self.app.queries:
            if query.name in handled:
                continue  # replaced by a target-platform service (access_system)
            # Check if query references custom VBA functions
            vba_funcs = [f for f in query.access_functions if f not in _BUILTIN_FUNCS]
            if vba_funcs:
                self.warnings.append(
                    f"Query '{query.name}' references custom VBA functions: "
                    f"{', '.join(vba_funcs)} — emitted as TODO stub, not a live endpoint"
                )

            # Sanitize SQL for Java comment (prevent premature comment close)
            sql = (query.sql or '').replace('*/', '* /').strip()
            sql_lines = sql[:500].split('\n') if sql else ['(no SQL extracted)']
            sql_comment = '\n     *   '.join(sql_lines)

            kind = query.kind.value if hasattr(query.kind, 'value') else str(query.kind)
            funcs = ', '.join(query.access_functions) if query.access_functions else 'none'

            stubs.append(f"""
    /**
     * TODO: Access query '{query.name}' ({kind})
     *
     * Original SQL:
     *   {sql_comment}
     *
     * Access functions used: {funcs}
     * Custom/VBA functions: {', '.join(vba_funcs) if vba_funcs else 'none'}
     *
     * This query was not automatically converted to a service method.
     * To implement: translate the SQL above into a Spring Data JPA query
     * or native SQL, and add the missing VBA function equivalents as Java methods.
     */
    // public List<?> {self._to_camel(query.name)}() {{ throw new UnsupportedOperationException("Not yet implemented"); }}""")

        if not stubs:
            return ""

        return f"""package {self.base_package}.service;

import org.springframework.stereotype.Service;

import java.util.List;

/**
 * Stub file for Access queries that were not automatically converted.
 *
 * Each stub below contains the original Access SQL and notes about which
 * VBA functions it references. Implement these as needed by translating
 * the SQL into Spring Data JPA queries or native SQL.
 *
 * Total unconverted queries: {len(stubs)}
 */
@Service
public class QueryStubs {{
{''.join(stubs)}
}}
"""

    def _generate_application_class(self) -> str:
        """Generate Spring Boot main application class."""
        return f"""package {self.base_package};

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Main entry point for {self.app_name}.
 * Generated from MS Access application.
 */
@SpringBootApplication
public class Application {{

    public static void main(String[] args) {{
        SpringApplication.run(Application.class, args);
    }}
}}
"""

    def _generate_cors_config(self) -> str:
        """Generate Spring Web and CORS configuration."""
        return f"""package {self.base_package}.config;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Configuration;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.io.ClassPathResource;
import org.springframework.core.io.Resource;
import org.springframework.web.servlet.config.annotation.CorsRegistry;
import org.springframework.web.servlet.config.annotation.ResourceHandlerRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;
import org.springframework.web.servlet.resource.PathResourceResolver;

import java.io.IOException;

/**
 * CORS for a separately hosted React frontend (origins come from
 * app.cors.allowed-origins; dev default is localhost only, never "*" with
 * credentials) plus single-jar hosting of the built React app
 * (classpath:/static) with a fallback to index.html so client-side routes
 * such as /data/tbl-cvend survive a refresh.
 */
@Configuration
public class WebConfig implements WebMvcConfigurer {{

    @Value("${{app.cors.allowed-origins:http://localhost:[*],http://127.0.0.1:[*]}}")
    private String[] allowedOrigins;

    @Override
    public void addCorsMappings(CorsRegistry registry) {{
        registry.addMapping("/api/**")
                .allowedOriginPatterns(allowedOrigins)
                .allowedMethods("GET", "POST", "PUT", "DELETE", "OPTIONS")
                .allowedHeaders("Content-Type", "Authorization", "X-User-Login")
                .allowCredentials(true);
    }}

    @Override
    public void addResourceHandlers(ResourceHandlerRegistry registry) {{
        registry.addResourceHandler("/**")
                .addResourceLocations("classpath:/static/")
                .resourceChain(true)
                .addResolver(new PathResourceResolver() {{
                    @Override
                    protected Resource getResource(String resourcePath, Resource location) throws IOException {{
                        Resource requested = location.createRelative(resourcePath);
                        if (requested.exists() && requested.isReadable()) {{
                            return requested;
                        }}
                        if (resourcePath.startsWith("api/")) {{
                            return null;
                        }}
                        return new ClassPathResource("/static/index.html");
                    }}
                }});
    }}
}}
"""

    def _generate_id_class_test(self, table) -> str:
        entity = self._to_pascal(table.name)
        cols = self.composite_key(table)
        samples = []
        for i, c in enumerate(cols):
            jt = self._map_java_type(c.access_type)
            samples.append({"String": f'"k{i}"', "Integer": str(i + 1), "Long": f"{i + 1}L"}.get(jt, "null"))
        a = ", ".join(samples)
        last = samples[-1] if samples else "null"
        other = '"other"' if last.startswith('"') else "99L" if last.endswith("L") else "99"
        b = ", ".join(samples[:-1] + [other])
        return f"""package {self.base_package}.entity;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/** Composite key {entity}Id: value semantics required by JPA @IdClass. */
class {entity}IdTest {{

    @Test
    void equalKeysAreEqualAndHashAlike() {{
        assertEquals(new {entity}Id({a}), new {entity}Id({a}));
        assertEquals(new {entity}Id({a}).hashCode(), new {entity}Id({a}).hashCode());
    }}

    @Test
    void differentKeyPartIsNotEqual() {{
        assertNotEquals(new {entity}Id({a}), new {entity}Id({b}));
    }}
}}
"""

    def _generate_migration_it(self) -> str:
        """Empty DB -> Flyway -> Hibernate validate; runs only with TEST_DB_URL."""
        tables = [t for t in self.app.tables if t.role not in ("SYSTEM", "INTERNAL")]
        schema = self.db_schema_name or "public"
        names = ", ".join(f'"{self.physical_table(t.name)}"' for t in tables)
        return f"""package {self.base_package};

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;

import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Point TEST_DB_URL / TEST_DB_USER / TEST_DB_PASSWORD at an EMPTY PostgreSQL
 * database. Context startup itself proves Flyway ran and Hibernate
 * ddl-auto=validate accepted every entity mapping.
 */
@SpringBootTest
@EnabledIfEnvironmentVariable(named = "TEST_DB_URL", matches = ".+")
class SchemaMigrationIT {{

    @DynamicPropertySource
    static void db(DynamicPropertyRegistry r) {{
        r.add("spring.datasource.url", () -> System.getenv("TEST_DB_URL"));
        r.add("spring.datasource.username", () -> System.getenv().getOrDefault("TEST_DB_USER", "postgres"));
        r.add("spring.datasource.password", () -> System.getenv().getOrDefault("TEST_DB_PASSWORD", "postgres"));
    }}

    @Autowired
    JdbcTemplate jdbc;

    @Test
    void flywayCreatedEveryEntityTable() {{
        for (String t : List.of({names})) {{
            Integer n = jdbc.queryForObject(
                "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = ? AND table_name = ?",
                Integer.class, "{schema}", t);
            assertEquals(1, n, "missing table {schema}." + t);
        }}
    }}
}}
"""

    def _generate_application_yml(self) -> str:
        """Generate application.yml configuration."""
        return f"""spring:
  application:
    name: {self.app_name}
  datasource:
    url: ${{DB_URL:jdbc:postgresql://localhost:5432/{self._to_snake(self.app_name)}}}
    username: ${{DB_USERNAME:postgres}}
    password: ${{DB_PASSWORD:}}
    driver-class-name: org.postgresql.Driver
  jpa:
    hibernate:
      ddl-auto: validate
    show-sql: false
    properties:
      hibernate:
        dialect: org.hibernate.dialect.PostgreSQLDialect
        format_sql: true
  # Flyway is the single authoritative migration mechanism; it runs at startup
  # before Hibernate validates the entity mappings.
  flyway:
    enabled: true
    locations: classpath:db/migration
    schemas: {self.db_schema_name or "public"}
    default-schema: {self.db_schema_name or "public"}
    create-schemas: true
    baseline-on-migrate: true
  liquibase:
    enabled: false

server:
  port: ${{SERVER_PORT:8080}}

app:
  cors:
    allowed-origins: ${{APP_CORS_ORIGINS:http://localhost:[*],http://127.0.0.1:[*]}}
  security:
    # DEV ONLY: trust the X-User-Login header. Set false (and add OIDC/JWT) in production.
    dev-header-auth: ${{APP_DEV_HEADER_AUTH:true}}
    admin-logins: ${{APP_ADMIN_LOGINS:}}

logging:
  level:
    {self.base_package}: DEBUG
    org.hibernate.SQL: DEBUG
"""

    def _generate_pom(self) -> str:
        """Generate Maven pom.xml.

        Dependencies are added only when something generated actually needs
        them (spec section 29), and versions are pinned exactly rather than
        ranged (spec section 26).
        """
        extra_dependencies = ""
        if self._needs_pdf_dependency:
            from ...reporting.spring_reports import PDF_DEPENDENCY

            extra_dependencies = f"""
        <!-- Required by generated report PDF output (Access reports). -->
        <dependency>
            <groupId>{PDF_DEPENDENCY['groupId']}</groupId>
            <artifactId>{PDF_DEPENDENCY['artifactId']}</artifactId>
            <version>{PDF_DEPENDENCY['version']}</version>
        </dependency>"""

        return f"""<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 http://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>

    <parent>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-parent</artifactId>
        <version>4.1.0</version>
        <relativePath/>
    </parent>

    <groupId>{self.base_package}</groupId>
    <artifactId>{self._to_kebab(self.app_name)}</artifactId>
    <version>1.0.0</version>
    <name>{self.app_name}</name>
    <description>Generated from MS Access application</description>

    <properties>
        <java.version>25</java.version>
    </properties>

    <dependencies>
        <dependency>
            <groupId>org.springframework.boot</groupId>
            <artifactId>spring-boot-starter-web</artifactId>
        </dependency>
        <dependency>
            <groupId>org.springframework.boot</groupId>
            <artifactId>spring-boot-starter-data-jpa</artifactId>
        </dependency>
        <dependency>
            <groupId>org.springframework.boot</groupId>
            <artifactId>spring-boot-starter-validation</artifactId>
        </dependency>
        <dependency>
            <groupId>org.postgresql</groupId>
            <artifactId>postgresql</artifactId>
            <scope>runtime</scope>
        </dependency>
        <!-- Flyway: the single runtime migration mechanism (db/migration). -->
        <dependency>
            <groupId>org.springframework.boot</groupId>
            <artifactId>spring-boot-starter-flyway</artifactId>
        </dependency>
        <dependency>
            <groupId>org.flywaydb</groupId>
            <artifactId>flyway-database-postgresql</artifactId>
        </dependency>
        <dependency>
            <groupId>org.springframework.boot</groupId>
            <artifactId>spring-boot-starter-security</artifactId>
        </dependency>{extra_dependencies}
        <dependency>
            <groupId>org.springframework.boot</groupId>
            <artifactId>spring-boot-starter-test</artifactId>
            <scope>test</scope>
        </dependency>
    </dependencies>

    <build>
        <plugins>
            <plugin>
                <groupId>org.springframework.boot</groupId>
                <artifactId>spring-boot-maven-plugin</artifactId>
            </plugin>
        </plugins>
    </build>
</project>
"""

    def _map_java_type(self, access_type: str) -> str:
        """Map Access type to Java type."""
        type_map = {
            "Short Text": "String",
            "Long Text": "String",
            "Byte": "Integer",
            "Integer (Short)": "Integer",
            "Integer": "Integer",
            "Long Integer": "Long",
            "BigInt": "Long",
            "Single": "Float",
            "Double": "Double",
            "Currency": "BigDecimal",
            "Decimal": "BigDecimal",
            "Numeric": "BigDecimal",
            "Date/Time": "LocalDateTime",
            "Yes/No": "Boolean",
            "Binary": "byte[]",
            "Replication ID": "String",
            "Hyperlink": "String",
            "OLE Object": "byte[]",
        }
        return type_map.get(access_type, "String")

    def _get_pk_type(self, table) -> str:
        """Determine the Java type of a table's primary key."""
        if self._composite_pk.get(table.name):
            return f"{self._to_pascal(table.name)}Id"
        pk_col_name = self._pk_map.get(table.name)
        if pk_col_name is None:
            return "Long"  # Synthetic PK type

        for col in table.columns:
            if col.name == pk_col_name:
                return self._map_java_type(col.access_type)

        return "Long"

    @staticmethod
    def _to_pascal(name: str) -> str:
        from ...naming import to_pascal
        return to_pascal(name)

    @staticmethod
    def _to_camel(name: str) -> str:
        from ...naming import to_camel
        return to_camel(name)

    @staticmethod
    def _to_snake(name: str) -> str:
        from ...naming import to_snake
        return to_snake(name)

    @staticmethod
    def _to_kebab(name: str) -> str:
        from ...naming import to_kebab
        return to_kebab(name)


def generate_spring_boot(app_ir, output_dir: str | Path, **kwargs) -> dict[str, str]:
    """Entry point to generate Spring Boot backend."""
    generator = SpringBootGenerator(app_ir, **kwargs)
    return generator.generate(output_dir)
