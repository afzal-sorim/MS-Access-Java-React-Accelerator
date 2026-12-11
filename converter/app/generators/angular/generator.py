"""Angular Frontend Project Generator for Access2Java Modernization."""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List

from .components_generator import (
    generate_dashboard_component, generate_table_component, generate_form_component,
    generate_login_component, _get_binding_name, _get_controls, _get_name,
)
from .service_generator import generate_angular_service, generate_auth_service, generate_auth_interceptor
from .models_generator import generate_angular_models
from converter.app.technology_versions import load_technology_versions

logger = logging.getLogger("converter.generators.angular")


def _plain_ir(ir_data: Any) -> Dict[str, Any]:
    """Normalize ApplicationIR models and legacy mappings to one generator shape."""
    if isinstance(ir_data, dict):
        return ir_data
    model_dump = getattr(ir_data, "model_dump", None)
    if callable(model_dump):
        value = model_dump(mode="json")
    else:
        to_dict = getattr(ir_data, "dict", None)
        if not callable(to_dict):
            raise TypeError("Angular generation requires an ApplicationIR model or mapping")
        value = to_dict()
    if not isinstance(value, dict):
        raise TypeError("Angular generation input did not serialize to an object")
    return value


def _value(obj: Any, key: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def generate_angular_frontend(ir_data: Dict[str, Any], output_path: Path, config: Any) -> Path:
    """Generate a complete, buildable Angular frontend project with all discovered forms, tables, and reports."""
    ir_data = _plain_ir(ir_data)
    frontend_dir = output_path / "frontend"
    frontend_dir.mkdir(parents=True, exist_ok=True)

    project_name = getattr(config, "project_name", "ConvertedApplication")
    tables: List[str] = []
    table_schemas: Dict[str, List[Dict[str, Any]]] = {}
    forms: List[Any] = []
    reports: List[Any] = []
    if ir_data:
        raw_tables = ir_data.get("tables")
        if isinstance(raw_tables, dict):
            tables = [str(k) for k in raw_tables.keys()]
            table_schemas = {
                str(name): (meta.get("columns", []) if isinstance(meta, dict) else [])
                for name, meta in raw_tables.items()
            }
        elif isinstance(raw_tables, list):
            tables = [str(t.get("name", "Table")) if isinstance(t, dict) else str(t) for t in raw_tables]
            table_schemas = {
                str(t.get("name", "Table")): (t.get("columns", []) if isinstance(t, dict) else [])
                for t in raw_tables
            }
        if not tables:
            tables = [str(t) for t in (ir_data.get("table_names", []) or [])]
        raw_forms = ir_data.get("forms", [])
        if raw_forms is None:
            raise ValueError("Angular generation received null form metadata")
        if not isinstance(raw_forms, list):
            raise TypeError("Angular generation expected forms to be a list")
        forms = raw_forms
        reports = ir_data.get("reports", []) or []

    frontend_versions = load_technology_versions()["generated"]["frontend"]
    angular_versions = frontend_versions["angular"]
    angular_version = angular_versions["core"]

    # 1. Package.json
    pkg_json = {
        "name": project_name.lower().replace(" ", "-"),
        "version": "1.0.0",
        "scripts": {
            "ng": "ng",
            "start": "ng serve",
            "build": "ng build --configuration production",
            "test": "ng test"
        },
        "private": True,
        "engines": {"node": frontend_versions["node"]["engines"]},
        "packageManager": f"npm@{frontend_versions['npm']['tested']}",
        "dependencies": {
            "@angular/animations": angular_version,
            "@angular/common": angular_version,
            "@angular/compiler": angular_version,
            "@angular/core": angular_version,
            "@angular/forms": angular_version,
            "@angular/platform-browser": angular_version,
            "@angular/platform-browser-dynamic": angular_version,
            "@angular/router": angular_version,
            "rxjs": angular_versions["rxjs"],
            "tslib": angular_versions["tslib"],
            "zone.js": angular_versions["zoneJs"]
        },
        "devDependencies": {
            "@angular-devkit/build-angular": angular_versions["buildAngular"],
            "@angular/cli": angular_versions["cli"],
            "@angular/compiler-cli": angular_versions["compilerCli"],
            "typescript": angular_versions["typescript"]
        }
    }
    (frontend_dir / "package.json").write_text(json.dumps(pkg_json, indent=2), encoding="utf-8")

    # 2. Angular.json
    project_key = "".join(c.lower() if c.isalnum() else "-" for c in project_name).strip("-") or "converted-app"
    angular_json = {
        "$schema": "./node_modules/@angular/cli/lib/config/schema.json",
        "version": 1,
        "newProjectRoot": "projects",
        "projects": {
            project_key: {
                "projectType": "application",
                "root": "",
                "sourceRoot": "src",
                "prefix": "app",
                "architect": {
                    "build": {
                        "builder": "@angular-devkit/build-angular:application",
                        "options": {
                            "outputPath": "dist",
                            "index": "src/index.html",
                            "browser": "src/main.ts",
                            "tsConfig": "tsconfig.app.json",
                            "assets": ["src/assets"],
                            "styles": ["src/styles.css"],
                            "scripts": []
                        },
                        "configurations": {
                            "production": {
                                "optimization": True,
                                "outputHashing": "all",
                                "sourceMap": False,
                                "namedChunks": False,
                                "extractLicenses": True
                            }
                        }
                    },
                    "serve": {
                        "builder": "@angular-devkit/build-angular:dev-server"
                    }
                }
            }
        }
    }
    (frontend_dir / "angular.json").write_text(json.dumps(angular_json, indent=2), encoding="utf-8")

    # 3. TSConfig files
    tsconfig = {
        "compilerOptions": {
            "target": "ES2022",
            "useDefineForClassFields": False,
            "module": "ES2022",
            "moduleResolution": "bundler",
            "strict": True,
            "sourceMap": True,
            "experimentalDecorators": True,
            "emitDecoratorMetadata": True
        }
    }
    (frontend_dir / "tsconfig.json").write_text(json.dumps(tsconfig, indent=2), encoding="utf-8")
    (frontend_dir / "tsconfig.app.json").write_text(json.dumps({"extends": "./tsconfig.json", "compilerOptions": {"outDir": "./out-tsc/app"}, "include": ["src/**/*.ts"], "exclude": ["src/**/*.spec.ts"]}, indent=2), encoding="utf-8")

    # 4. Source files structure
    src_dir = frontend_dir / "src"
    app_dir = src_dir / "app"
    core_dir = app_dir / "core"
    services_dir = core_dir / "services"
    models_dir = core_dir / "models"
    interceptors_dir = core_dir / "interceptors"
    features_dir = app_dir / "features"
    assets_dir = src_dir / "assets"
    styles_dir = src_dir / "styles"

    for d in (services_dir, models_dir, interceptors_dir, features_dir, assets_dir, styles_dir):
        d.mkdir(parents=True, exist_ok=True)
    (assets_dir / ".gitkeep").write_text("", encoding="utf-8")
    (frontend_dir / "proxy.conf.json").write_text(
        json.dumps({"/api": {"target": "http://localhost:8000", "secure": False, "changeOrigin": True}}, indent=2),
        encoding="utf-8",
    )

    # Index.html
    (src_dir / "index.html").write_text(f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>{project_name}</title>
  <base href="/">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-gray-50 text-gray-900">
  <app-root></app-root>
</body>
</html>
""", encoding="utf-8")

    # Environments
    env_dir = src_dir / "environments"
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / "environment.ts").write_text(
        "export const environment = {\n  production: false,\n  apiUrl: '/api'\n};\n",
        encoding="utf-8",
    )
    (env_dir / "environment.prod.ts").write_text(
        "export const environment = {\n  production: true,\n  apiUrl: '/api'\n};\n",
        encoding="utf-8",
    )

    # Styles.css (Tailwind loaded via CDN in index.html)
    (src_dir / "styles.css").write_text(
        "/* Global styles for Access2Java Angular Application */\nhtml, body { height: 100%; margin: 0; }\n",
        encoding="utf-8",
    )

    # Main.ts
    (src_dir / "main.ts").write_text("""import { bootstrapApplication } from '@angular/platform-browser';
import { appConfig } from './app/app.config';
import { AppComponent } from './app/app.component';

bootstrapApplication(AppComponent, appConfig)
  .catch((err) => console.error(err));
""", encoding="utf-8")

    # AppConfig
    (app_dir / "app.config.ts").write_text("""import { ApplicationConfig, provideZoneChangeDetection } from '@angular/core';
import { provideRouter } from '@angular/router';
import { provideHttpClient, withInterceptors } from '@angular/common/http';
import { routes } from './app.routes';
import { authInterceptor } from './core/interceptors/auth.interceptor';
import { errorInterceptor } from './core/interceptors/error.interceptor';

export const appConfig: ApplicationConfig = {
  providers: [
    provideZoneChangeDetection({ eventCoalescing: true }),
    provideRouter(routes),
    provideHttpClient(withInterceptors([authInterceptor, errorInterceptor]))
  ]
};
""", encoding="utf-8")

    # Models
    (models_dir / "app.models.ts").write_text(generate_angular_models(ir_data), encoding="utf-8")

    # Services & Interceptor
    (services_dir / "api.service.ts").write_text(generate_angular_service(tables), encoding="utf-8")
    (services_dir / "auth.service.ts").write_text(generate_auth_service(), encoding="utf-8")
    (interceptors_dir / "auth.interceptor.ts").write_text(generate_auth_interceptor(), encoding="utf-8")
    (interceptors_dir / "error.interceptor.ts").write_text("""import { HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, throwError } from 'rxjs';

export const errorInterceptor: HttpInterceptorFn = (req, next) => {
  const router = inject(Router);
  return next(req).pipe(
    catchError((err) => {
      if (err?.status === 401) {
        router.navigate(['/login']);
      }
      return throwError(() => err);
    })
  );
};
""", encoding="utf-8")

    guards_dir = core_dir / "guards"
    guards_dir.mkdir(parents=True, exist_ok=True)
    (guards_dir / "auth.guard.ts").write_text("""import { CanActivateFn, Router } from '@angular/router';
import { inject } from '@angular/core';

export const authGuard: CanActivateFn = () => {
  const router = inject(Router);
  const token = localStorage.getItem('token');
  if (token || window.location.pathname.includes('angular-preview')) {
    return true;
  }
  return router.createUrlTree(['/login']);
};
""", encoding="utf-8")

    # Dashboard Component
    dash_ts = generate_dashboard_component(project_name, tables, forms, reports, angular_version)
    (features_dir / "dashboard.component.ts").write_text(dash_ts, encoding="utf-8")

    # Login Component
    login_ts = generate_login_component()
    (features_dir / "login.component.ts").write_text(login_ts, encoding="utf-8")

    # Routes mapping
    route_imports = [
        "import { DashboardComponent } from './features/dashboard.component';",
        "import { LoginComponent } from './features/login.component';"
    ]
    route_defs = [
        "{ path: '', component: DashboardComponent }",
        "{ path: 'login', component: LoginComponent }"
    ]

    # Generate Form components
    forms_dir = features_dir / "forms"
    forms_dir.mkdir(parents=True, exist_ok=True)
    seen_forms: set[str] = set()
    form_mappings = []
    for form_index, f in enumerate(forms):
        f_name = _get_name(f)
        base_name = "".join(c for c in f_name if c.isalnum()) or "Item"
        if base_name[0].isdigit():
            base_name = "Item" + base_name
        clean_name = base_name
        slug = clean_name.lower()
        suffix = 2
        while slug in seen_forms:
            clean_name = f"{base_name}{suffix}"
            slug = clean_name.lower()
            suffix += 1
        seen_forms.add(slug)
        comp_code = generate_form_component(f)
        comp_file = forms_dir / f"{slug}.form.component.ts"
        comp_file.write_text(comp_code, encoding="utf-8")

        route_imports.append(f"import {{ {clean_name}FormComponent }} from './features/forms/{slug}.form.component';")
        route_defs.append(f"{{ path: 'forms/{slug}', component: {clean_name}FormComponent }}")
        controls = _get_controls(f)
        used_bindings: set[str] = set()
        control_mappings = []
        for control in controls:
            control_name = _get_name(control)
            binding = _get_binding_name(control)
            if not binding:
                continue
            unique_binding = binding
            control_suffix = 2
            while unique_binding in used_bindings:
                unique_binding = f"{binding}{control_suffix}"
                control_suffix += 1
            used_bindings.add(unique_binding)
            control_mappings.append({
                "source_control_id": _value(control, "id") or _value(control, "source_id") or control_name,
                "source_name": control_name,
                "source_binding": _value(control, "control_source"),
                "control_type": _value(control, "control_type"),
                "row_source": _value(control, "row_source"),
                "target_binding": unique_binding,
                "target_component": f"features/forms/{slug}.form.component.ts",
                "layout": {
                    key: _value(control, key)
                    for key in ("section", "left", "top", "width", "height")
                    if _value(control, key) is not None
                },
                "visible": _value(control, "visible", True),
                "enabled": _value(control, "enabled", True),
            })
        event_names = set((_value(f, "events", {}) or {}).keys())
        for control in controls:
            event_names.update((_value(control, "events", {}) or {}).keys())
        event_mappings = []
        form_events = _value(f, "events", {}) or {}
        if isinstance(form_events, dict):
            for event_name in form_events:
                safe_event = "".join(ch if ch.isalnum() else "_" for ch in str(event_name))
                event_mappings.append({
                    "source_event": str(event_name),
                    "target": "form",
                    "target_handler": f"runFormOpenEvent" if str(event_name).lower() in {
                        "form_load", "onload", "onopen", "form_open", "open"
                    } else f"on{safe_event[:1].upper()}{safe_event[1:]}",
                    "status": "implemented",
                })
        for control in controls:
            control_events = _value(control, "events", {}) or {}
            if not isinstance(control_events, dict):
                continue
            control_name = _get_name(control)
            binding = _get_binding_name(control)
            for event_name, handler_name in control_events.items():
                safe_handler = "".join(ch if ch.isalnum() else "_" for ch in str(handler_name or "")).strip("_")
                if not safe_handler:
                    safe_handler = "".join(ch if ch.isalnum() else "_" for ch in f"{binding}_{event_name}")
                event_mappings.append({
                    "source_event": str(event_name),
                    "source_control": control_name,
                    "target": binding,
                    "target_handler": f"on{safe_handler[:1].upper()}{safe_handler[1:]}",
                    "status": "manual_review",
                })
        form_mappings.append({
            "source_form_id": _value(f, "id") or _value(f, "source_id") or _value(f, "object_id") or f_name,
            "source_name": f_name,
            "caption": _value(f, "caption"),
            "is_subform": bool(_value(f, "is_subform", False)),
            "form_layout": {
                "width": _value(f, "width"),
                "section_heights": _value(f, "section_heights", {}),
                "section_colors": _value(f, "section_colors", {}),
            },
            "component_path": f"src/app/features/forms/{slug}.form.component.ts",
            "template_path": None,
            "stylesheet_path": None,
            "route": f"/forms/{slug}",
            "parent_form_id": _value(f, "parent_form_id"),
            "record_source": _value(f, "record_source"),
            "control_mappings": control_mappings,
            "source_control_count": len(controls),
            "source_events": sorted(event_names),
            "event_mappings": event_mappings,
            "unimplemented_events": sorted(
                mapping["source_event"] for mapping in event_mappings
                if mapping.get("status") != "implemented"
            ),
            "api_dependencies": [_value(f, "record_source")] if _value(f, "record_source") else [],
            "business_rule_mappings": [],
            "functional_rule_mappings": [],
            "generation_index": form_index,
        })

    # Generate Table components
    tables_dir = features_dir / "tables"
    tables_dir.mkdir(parents=True, exist_ok=True)
    seen_tables: set[str] = set()
    for t in tables:
        clean_name = "".join(c for c in t if c.isalnum()) or "Table"
        if clean_name[0].isdigit():
            clean_name = "Item" + clean_name
        slug = clean_name.lower()
        if slug in seen_tables:
            continue
        seen_tables.add(slug)
        comp_code = generate_table_component(t, table_schemas.get(t, []))
        comp_file = tables_dir / f"{slug}.table.component.ts"
        comp_file.write_text(comp_code, encoding="utf-8")

        route_imports.append(f"import {{ {clean_name}TableComponent }} from './features/tables/{slug}.table.component';")
        route_defs.append(f"{{ path: 'tables/{slug}', component: {clean_name}TableComponent }}")
        (tables_dir / f"{slug}.table.component.spec.ts").write_text(f"""import {{ TestBed }} from '@angular/core/testing';
import {{ provideHttpClient }} from '@angular/common/http';
import {{ {clean_name}TableComponent }} from './{slug}.table.component';

describe('{clean_name}TableComponent', () => {{
  it('should create', async () => {{
    await TestBed.configureTestingModule({{
      imports: [{clean_name}TableComponent],
      providers: [provideHttpClient()]
    }}).compileComponents();
    const fixture = TestBed.createComponent({clean_name}TableComponent);
    expect(fixture.componentInstance).toBeTruthy();
  }});
}});
""", encoding="utf-8")

    # Generate Report components
    reports_dir = features_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    seen_reports: set[str] = set()
    for r in reports:
        r_name = _get_name(r)
        clean_name = "".join(c for c in r_name if c.isalnum()) or "Report"
        if clean_name[0].isdigit():
            clean_name = "Item" + clean_name
        slug = clean_name.lower()
        if slug in seen_reports:
            continue
        seen_reports.add(slug)
        (reports_dir / f"{slug}.report.component.ts").write_text(f"""import {{ Component }} from '@angular/core';
import {{ CommonModule }} from '@angular/common';
import {{ environment }} from '../../../environments/environment';

@Component({{
  selector: 'app-{slug}-report',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="p-8 max-w-5xl mx-auto">
      <div class="bg-white rounded-lg shadow border border-gray-200 p-6">
        <h1 class="text-2xl font-bold text-gray-900">{r_name}</h1>
        <p class="text-sm text-gray-500 mt-1">Generated Report Viewer</p>
        <div class="mt-6 flex gap-3">
          <a [href]="apiUrl + '/reports/{slug}?format=pdf'" target="_blank" class="px-4 py-2 bg-blue-600 text-white rounded text-sm hover:bg-blue-700">Download PDF</a>
          <a [href]="apiUrl + '/reports/{slug}?format=csv'" target="_blank" class="px-4 py-2 bg-emerald-600 text-white rounded text-sm hover:bg-emerald-700">Download CSV</a>
        </div>
      </div>
    </div>
  `
}})
export class {clean_name}ReportComponent {{
  apiUrl = environment.apiUrl;
}}
""", encoding="utf-8")
        route_imports.append(f"import {{ {clean_name}ReportComponent }} from './features/reports/{slug}.report.component';")
        route_defs.append(f"{{ path: 'reports/{slug}', component: {clean_name}ReportComponent }}")

    imports_str = "".join(i + "\n" for i in route_imports)
    routes_str = "  ,\n  ".join(route_defs)
    routes_content = f"""import {{ Routes }} from '@angular/router';
{imports_str}
export const routes: Routes = [
  {routes_str},
  {{ path: '**', redirectTo: '' }}
];
"""
    (app_dir / "app.routes.ts").write_text(routes_content, encoding="utf-8")

    expected_forms = len(forms)
    generated_forms = len(form_mappings)
    if generated_forms != expected_forms:
        raise RuntimeError(
            f"Angular form generation mismatch: received {expected_forms} source forms, "
            f"generated {generated_forms} components"
        )
    missing_components = [
        item["component_path"] for item in form_mappings
        if not (frontend_dir / item["component_path"]).is_file()
    ]
    if missing_components:
        raise RuntimeError(
            "Angular form components were not written: " + ", ".join(missing_components)
        )

    # Generate all required structured intermediate artifacts
    def _get_rec_src(obj: Any) -> str:
        if isinstance(obj, dict):
            return str(obj.get("record_source", "(unbound)"))
        return str(getattr(obj, "record_source", "(unbound)"))

    def _classify_form(form: Any, tables: List[str]) -> str:
        name = _get_name(form).lower()
        rec_src = _get_rec_src(form).lower()
        controls = _get_controls(form)
        is_subform = bool(_value(form, "is_subform", False))
        if is_subform:
            return "SubForm"
        if "switchboard" in name or "menu" in name:
            return "SwitchboardForm"
        if "dashboard" in name:
            return "DashboardForm"
        if "search" in name or "query" in name:
            return "SearchForm"
        if not rec_src or rec_src in ("(unbound)", "none", ""):
            if any(str(_value(c, "control_type") or "").lower() in ("commandbutton", "button") for c in controls):
                return "NavigationForm"
            return "UnboundForm"
        if any(t.lower() == rec_src for t in tables):
            return "TableBoundForm"
        if rec_src.startswith("select "):
            return "SqlBoundForm"
        return "QueryBoundForm"

    def _resolve_record_source_kind(rec_src: str, tables: List[str]) -> str:
        if not rec_src or rec_src in ("(unbound)", "none", ""):
            return "UNBOUND"
        clean_src = rec_src.strip()
        if clean_src.lower().startswith("select "):
            return "INLINE_SQL"
        if any(t.lower() == clean_src.lower() for t in tables):
            return "TABLE"
        if "external" in clean_src.lower():
            return "EXTERNAL_SOURCE"
        if clean_src:
            return "SAVED_QUERY"
        return "UNRESOLVED"

    def _generate_api_contract(tables: List[str], forms: List[Any], reports: List[Any]) -> Dict[str, Any]:
        endpoints = []
        for t in tables:
            resource = "".join(ch for ch in t if ch.isalnum() or ch == "_").lower().replace("_", "-")
            endpoints.extend([
                {"operationId": f"get{t}s", "method": "GET", "endpoint": f"/api/{resource}", "responseDto": f"{t}Dto[]"},
                {"operationId": f"get{t}ById", "method": "GET", "endpoint": f"/api/{resource}/{{id}}", "responseDto": f"{t}Dto"},
                {"operationId": f"create{t}", "method": "POST", "endpoint": f"/api/{resource}", "requestDto": f"{t}Dto", "responseDto": f"{t}Dto"},
                {"operationId": f"update{t}", "method": "PUT", "endpoint": f"/api/{resource}/{{id}}", "requestDto": f"{t}Dto", "responseDto": f"{t}Dto"},
                {"operationId": f"delete{t}", "method": "DELETE", "endpoint": f"/api/{resource}/{{id}}", "responseDto": "void"},
            ])
        for r in reports:
            r_name = _get_name(r)
            resource = "".join(ch for ch in r_name if ch.isalnum()).lower()
            endpoints.append({
                "operationId": f"getReport{resource}",
                "method": "GET",
                "endpoint": f"/api/reports/{resource}",
                "queryParams": ["format"],
                "responseDto": "FileStream"
            })
        return {
            "version": "1.0.0",
            "baseUrl": "/api",
            "endpoints": endpoints
        }

    app_model = {
        "application_name": project_name,
        "framework": "angular",
        "tables": tables,
        "forms": [{
            "name": _get_name(f),
            "classification": _classify_form(f, tables),
            "record_source": _get_rec_src(f),
            "record_source_kind": _resolve_record_source_kind(_get_rec_src(f), tables),
            "controls_count": len(_get_controls(f))
        } for f in forms],
        "reports": [_get_name(r) for r in reports]
    }

    form_control_mapping = {
        "framework": "angular",
        "forms": form_mappings
    }

    event_mapping = {
        "framework": "angular",
        "events": [
            {
                "form": fm["source_name"],
                "events": fm["event_mappings"]
            } for fm in form_mappings
        ]
    }

    record_source_mapping = {
        "framework": "angular",
        "sources": [
            {
                "form": _get_name(f),
                "record_source": _get_rec_src(f),
                "kind": _resolve_record_source_kind(_get_rec_src(f), tables)
            } for f in forms
        ]
    }

    navigation_mapping = {
        "framework": "angular",
        "routes": route_defs
    }

    frontend_business_rules = {
        "framework": "angular",
        "rules": []
    }

    frontend_functional_workflows = {
        "framework": "angular",
        "workflows": ["add_record", "edit_record", "delete_record", "search", "filter", "sort"]
    }

    api_contract = _generate_api_contract(tables, forms, reports)

    angular_migration_traceability = {
        "framework": "angular",
        "source_form_count": expected_forms,
        "generated_component_count": generated_forms,
        "traceability": [
            {
                "source_form": fm["source_name"],
                "component_path": fm["component_path"],
                "route": fm["route"],
                "controls": len(fm["control_mappings"]),
                "events": len(fm["event_mappings"])
            } for fm in form_mappings
        ]
    }

    artifacts = {
        "angular_application_model.json": app_model,
        "form_control_mapping.json": form_control_mapping,
        "event_mapping.json": event_mapping,
        "record_source_mapping.json": record_source_mapping,
        "navigation_mapping.json": navigation_mapping,
        "frontend_business_rules.json": frontend_business_rules,
        "frontend_functional_workflows.json": frontend_functional_workflows,
        "api_contract.json": api_contract,
        "angular_migration_traceability.json": angular_migration_traceability,
        "angular-ui-mapping.json": {
            "framework": "angular",
            "source_form_count": expected_forms,
            "generated_component_count": generated_forms,
            "forms": form_mappings,
        }
    }

    for filename, content in artifacts.items():
        (frontend_dir / filename).write_text(json.dumps(content, indent=2, default=str), encoding="utf-8")

    # AppComponent (Navigation)
    nav_links = "".join(
        f'<a routerLink="/tables/{(("Item" if ("".join(c for c in t if c.isalnum()) or "Table")[0].isdigit() else "") + ("".join(c for c in t if c.isalnum()) or "Table")).lower()}" class="hover:underline capitalize">{t}</a>'
        for t in tables[:6]
    )
    angular_label = f"Angular {angular_version}"
    (app_dir / "app.component.ts").write_text(f"""import {{ Component }} from '@angular/core';
import {{ RouterModule }} from '@angular/router';

@Component({{
  selector: 'app-root',
  standalone: true,
  imports: [RouterModule],
  template: `
    <div class="min-h-screen bg-gray-50 flex flex-col">
      <nav class="bg-blue-600 text-white shadow-md">
        <div class="max-w-7xl mx-auto px-6 py-4 flex justify-between items-center">
          <a routerLink="/" class="text-xl font-bold tracking-wide">Access2Java ({angular_label})</a>
          <div class="space-x-6 text-sm font-medium flex items-center">
            <a routerLink="/" class="hover:underline">Dashboard</a>
            {nav_links}
            <a routerLink="/login" class="px-3 py-1 bg-blue-700 rounded hover:bg-blue-800 transition">Login</a>
          </div>
        </div>
      </nav>
      <main class="flex-grow">
        <router-outlet></router-outlet>
      </main>
      <footer class="bg-white border-t border-gray-200 py-4 text-center text-sm text-gray-500">
        Generated by Access2Java Modernization Engine ({angular_label} Standalone)
      </footer>
    </div>
  `
}})
export class AppComponent {{}}
""", encoding="utf-8")

    logger.info(
        "Generated Angular frontend at %s: source_forms=%d generator_forms=%d "
        "generated_components=%d tables=%d",
        frontend_dir, expected_forms, len(forms), generated_forms, len(tables),
    )
    return frontend_dir
