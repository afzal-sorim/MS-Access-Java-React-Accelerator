"""Abstract Theme base class — defines the rendering contract for all themes.

Every theme must implement these methods to produce valid React JSX + CSS
from a UIPresentation model.
"""
from __future__ import annotations

import re
from abc import ABC, abstractmethod
from typing import Optional

from ..ui.models import UIPresentation, UIScreen, UIField, UIAction, PageType


class Theme(ABC):
    """Abstract base for design system themes."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable theme name."""
        ...

    @property
    @abstractmethod
    def key(self) -> str:
        """Unique theme identifier."""
        ...

    # ──────────────────────────────────── CSS generation

    @abstractmethod
    def get_css(self, app_name: str, presentations: list[UIPresentation]) -> dict[str, str] | str:
        """Generate the complete CSS for the application (or a dict of CSS files)."""
        ...

    # ──────────────────────────────────── Page rendering

    @abstractmethod
    def render_list_page(
        self,
        presentation: UIPresentation,
        endpoint: str,
        api_name: str,
        helper_imports: str,
    ) -> str:
        """Render a list/table page."""
        ...

    @abstractmethod
    def render_form_page(
        self,
        presentation: UIPresentation,
        endpoint: str,
        api_name: str,
        helper_imports: str,
    ) -> str:
        """Render a CRUD form page."""
        ...

    @abstractmethod
    def render_dashboard_page(
        self,
        presentation: UIPresentation,
        endpoint: str = "",
        api_name: str = "",
        helper_imports: str = "",
    ) -> str:
        """Render a dashboard/info page."""
        ...

    @abstractmethod
    def render_detail_page(
        self,
        presentation: UIPresentation,
        endpoint: str,
        api_name: str,
        helper_imports: str,
    ) -> str:
        """Render a detail view page (read-heavy with sections)."""
        ...

    @abstractmethod
    def render_master_detail_page(
        self,
        presentation: UIPresentation,
        endpoint: str,
        api_name: str,
        helper_imports: str,
    ) -> str:
        """Render a master-detail (split view) page."""
        ...

    @abstractmethod
    def render_app_shell(
        self,
        app_name: str,
        pages: list[dict],
        report_import: str,
        report_route: str,
        report_link: str,
    ) -> dict[str, str] | str:
        """Render the App.jsx with navigation shell and routing."""
        ...

    # ──────────────────────────────────── Helpers

    def render_page(
        self,
        presentation: UIPresentation,
        endpoint: str = "",
        api_name: str = "",
        helper_imports: str = "",
    ) -> str:
        """Route to the appropriate page renderer based on page type."""
        pt = presentation.page_type

        if pt in (PageType.DASHBOARD, PageType.SETTINGS):
            return self.render_dashboard_page(presentation, endpoint, api_name, helper_imports)
        elif pt == PageType.LIST:
            return self.render_list_page(presentation, endpoint, api_name, helper_imports)
        elif pt == PageType.MASTER_DETAIL:
            return self.render_master_detail_page(presentation, endpoint, api_name, helper_imports)
        elif pt in (PageType.DETAIL, PageType.PROFILE):
            return self.render_detail_page(presentation, endpoint, api_name, helper_imports)
        else:
            return self.render_form_page(presentation, endpoint, api_name, helper_imports)

    @staticmethod
    def _to_pascal(name: str) -> str:
        from ....naming import to_pascal
        return to_pascal(name)

    @staticmethod
    def _to_camel(name: str) -> str:
        from ....naming import to_camel
        return to_camel(name)

    @staticmethod
    def _to_kebab(name: str) -> str:
        from ....naming import to_kebab
        return to_kebab(name)

    @staticmethod
    def _sanitize_field(source: str) -> str:
        """Sanitize a field name for use as a JS identifier."""
        from ....expressions import _to_js_identifier
        return _to_js_identifier(source)

    def _field_key(self, field: UIField) -> str:
        return self._to_camel(self._sanitize_field(field.data_source or field.id))

    def _event_fields(self, presentation: UIPresentation) -> dict:
        """norm(control name) -> (state key, is_numeric) for fields actually rendered."""
        from ..ui.event_resolver import norm as enorm
        out = {}
        for f in presentation.fields:
            if f.field_type.value == "label" or f.is_expression:
                continue
            numeric = f.field_type.value in ("number", "currency")
            out[enorm(f.id)] = (self._field_key(f), numeric)
        return out

    def _event_plans_for(self, presentation: UIPresentation) -> list:
        """Resolve (once) every non-button event of a screen into an EventPlan."""
        from ..ui.event_resolver import resolve_event
        if not hasattr(self, "_event_plan_cache"):
            self._event_plan_cache = {}
        sid = presentation.screen_id
        if sid not in self._event_plan_cache:
            fields = self._event_fields(presentation)
            plans = []
            for i, src in enumerate(getattr(presentation, "event_sources", []) or []):
                plans.append(resolve_event(
                    src["target"], src["event"], src.get("body"),
                    fields=fields, module_source=getattr(presentation, "module_source", None),
                    handler_id=f"evt{i}_{re.sub(r'[^A-Za-z0-9]', '', src['target'])}_{src['event']}"))
            self._event_plan_cache[sid] = plans
        return self._event_plan_cache[sid]

    def event_manifest(self) -> dict[str, list[dict]]:
        return {sid: [p.to_dict() for p in plans]
                for sid, plans in getattr(self, "_event_plan_cache", {}).items()}

    def _event_support(self, presentation: UIPresentation) -> dict:
        """Generated JS/JSX pieces that wire the screen's converted events.

        Returns keys: decls (component-body JS), wiring (field key -> wrapper
        props), ui_keys, hooks_js, load_js, needs_navigate, active (bool).
        """
        from ..ui.event_resolver import ORDER_FIELD, LOAD_EVENTS, handler_js, handler_prop
        import json as _json
        plans = [p for p in self._event_plans_for(presentation) if p.status == "implemented"]
        res = {"decls": "", "wiring": {}, "load_js": "", "hooks": False,
               "needs_navigate": False, "active": bool(plans), "uses_ui": False}
        if not plans:
            return res
        uses = set().union(*(p.uses for p in plans))
        res["needs_navigate"] = "navigate" in uses
        res["uses_ui"] = "ui" in uses
        parts = []
        if "ui" in uses:
            ui_init = {}
            for f in presentation.fields:
                st = {}
                if not f.visible:
                    st["visible"] = False
                if not f.enabled:
                    st["enabled"] = False
                if st:
                    ui_init[self._field_key(f)] = st
            parts.append(f"    const [ui, setUi] = useState({_json.dumps(ui_init)});\n"
                         "    const setUiProp = (k, p, val) => setUi((prev) => ({ ...prev, [k]: { ...prev[k], [p]: val } }));\n"
                         "    const isVisible = (k) => ui[k]?.visible !== false;\n"
                         "    const isEnabled = (k) => ui[k]?.enabled !== false && !ui[k]?.locked;\n")
        if "focus" in uses:
            parts.append("    const focusField = (k) => { const el = document.getElementsByName(k)[0]; if (el) el.focus(); };\n")
        parts.append("    const isNull = (x) => x === null || x === undefined || x === '';\n")
        for p in plans:
            parts.append(handler_js(p))
        # field hooks in Access firing order: OnChange, BeforeUpdate, AfterUpdate
        by_field: dict = {}
        for p in plans:
            if p.kind == "field":
                by_field.setdefault(p.field_key, []).append(p)
        hook_entries = []
        for key, ps in by_field.items():
            ps.sort(key=lambda p: ORDER_FIELD.index(p.event))
            hook_entries.append(f"{_json.dumps(key)}: [{', '.join(p.handler for p in ps)}]")
        if hook_entries:
            parts.append("    const fieldHooks = { " + ", ".join(hook_entries) + " };\n")
            res["hooks"] = True
        loads = sorted((p for p in plans if p.kind == "load"), key=lambda p: LOAD_EVENTS.index(p.event))
        if loads:
            parts.append("    const runLoadEvents = (data) => [" + ", ".join(p.handler for p in loads)
                         + "].reduce((acc, h) => h(acc), data);\n")
            res["load_js"] = "runLoadEvents"
        for p in plans:
            prop = handler_prop(p.kind)
            if prop and p.field_key:
                res["wiring"].setdefault(p.field_key, []).append(
                    f"{prop}={{() => setFormData({p.handler}(formData))}}")
        res["decls"] = "".join(parts)
        return res

    HANDLE_CHANGE_WITH_HOOKS = (
        "    const handleChange = (e) => {\n"
        "        const { name, value, type, checked } = e.target;\n"
        "        let next = { ...formData, [name]: type === 'checkbox' ? checked : value };\n"
        "        (fieldHooks[name] || []).forEach((h) => { next = h(next); });\n"
        "        setFormData(next);\n"
        "    };\n")

    def _validation_for(self, presentation: UIPresentation):
        """Validation plan for a screen (built once, recorded for the manifest)."""
        from ..ui.validation import build_validation
        if not hasattr(self, "_validation_cache"):
            self._validation_cache = {}
        sid = presentation.screen_id
        if sid not in self._validation_cache:
            self._validation_cache[sid] = build_validation(presentation.fields, self._field_key)
        return self._validation_cache[sid]

    def validation_manifest(self) -> dict:
        return {sid: {"rules": p.rules, "manual_review": p.manual_review}
                for sid, p in getattr(self, "_validation_cache", {}).items()
                if p.rules or p.manual_review}

    SUBMIT_ERROR_HANDLING = (
        "        } catch (err) {\n"
        "            const body = err.response?.data;\n"
        "            if (body?.errors) setErrors(body.errors);\n"
        "            setSubmitError(body?.message || err.message);\n"
        "        }\n")

    def _options_plans(self, presentation: UIPresentation) -> dict:
        """{field key: OptionsPlan} for every combo/list field of the screen (built once)."""
        from ..ui.rowsource import OptionsPlan, resolve_options
        if not hasattr(self, "_options_cache"):
            self._options_cache = {}
        sid = presentation.screen_id
        if sid not in self._options_cache:
            from ..ui.action_resolver import norm
            app = getattr(self, "_app", None)
            tables = {norm(t.name): t for t in (app.tables if app else [])}
            plans = {}
            for f in presentation.fields:
                if f.field_type.value != "select" or f.is_expression:
                    continue
                key = self._field_key(f)
                plan = resolve_options(
                    f, key, tables_by_norm=tables, to_pascal=self._to_pascal,
                    to_key=lambda n: self._to_camel(self._sanitize_field(n)),
                    fk_columns=lambda t: set(self._fk_columns(t).keys()))
                if plan is None:
                    plan = OptionsPlan(f.id, key, "unsupported", "manual_review",
                                       "no RowSource in the form definition (list is filled at runtime "
                                       "by code, or is empty); no options can be generated from source metadata")
                plans[key] = plan
            self._options_cache[sid] = plans
        return self._options_cache[sid]

    def options_manifest(self) -> dict:
        return {sid: [p.to_dict() for p in plans.values()]
                for sid, plans in getattr(self, "_options_cache", {}).items() if plans}

    def _options_support(self, presentation: UIPresentation) -> dict:
        """Imports / component-body JS / error JSX for dropdown option loading."""
        from ..ui.rowsource import options_js
        plans = self._options_plans(presentation)
        imports, decls = options_js(list(plans.values()))
        active = bool(decls)
        error_jsx = ("            {optionState.error && <p className=\"error\" role=\"alert\">"
                     "Could not load dropdown options: {optionState.error}</p>}\n") if active else ""
        return {"imports": imports, "decls": decls, "error_jsx": error_jsx, "active": active,
                "plans": plans}

    def _build_form_fields_jsx(self, fields: list[UIField], wiring: Optional[dict] = None,
                               ui_controlled: bool = False, error_keys: Optional[set] = None,
                               options: Optional[dict] = None) -> str:
        """Generate form input fields JSX from UIField list.

        ``wiring``: {field key: [wrapper props]} for converted DblClick/Focus/Blur events.
        ``ui_controlled``: Visible/Enabled state is driven by VBA (isVisible/isEnabled).
        ``options``: {field key: OptionsPlan} from ``_options_plans`` (dropdown sources).
        """
        wiring = wiring or {}
        options = options or {}
        parts = []
        for field in fields:
            if field.field_type.value == "label" or field.is_expression:
                continue
            if not field.visible and not ui_controlled:
                continue

            field_name = self._to_camel(self._sanitize_field(field.data_source or field.id))
            label = field.label or field.id
            disabled_prop = " disabled" if field.readonly else ""
            if ui_controlled and not field.readonly:
                disabled_prop = f" disabled={{!isEnabled('{field_name}')}}"
            options_prop = ""
            plan = options.get(field_name) if field.field_type.value == "select" else None
            if plan is not None:
                if plan.status == "implemented":
                    options_prop = f"\n                    options={{optionsFor('{field_name}', formData.{field_name})}}"
                    if plan.kind == "table" and not field.readonly and not ui_controlled:
                        disabled_prop = " disabled={optionState.loading}"
                elif not field.readonly and not ui_controlled:
                    disabled_prop = " disabled"       # no options can be generated: do not offer an empty control
            if error_keys and field_name in error_keys:
                disabled_prop += f" error={{errors['{field_name}']}}"
            if field.required and field.field_type.value != "checkbox":
                disabled_prop += " required"

            if field.field_type.value == "checkbox":
                parts.append(f"""
                <FormField
                    label="{label}"
                    name="{field_name}"
                    type="checkbox"
                    value={{formData.{field_name}}}
                    onChange={{handleChange}}{disabled_prop}
                />""")
            elif field.field_type.value == "select":
                parts.append(f"""
                <FormField
                    label="{label}"
                    name="{field_name}"
                    type="select"
                    value={{formData.{field_name}}}{options_prop}
                    onChange={{handleChange}}{disabled_prop}
                />""")
            elif field.field_type.value == "textarea":
                parts.append(f"""
                <FormField
                    label="{label}"
                    name="{field_name}"
                    type="textarea"
                    value={{formData.{field_name}}}
                    onChange={{handleChange}}{disabled_prop}
                    rows={{4}}
                />""")
            else:
                input_type = self._field_type_to_input(field)
                parts.append(f"""
                <FormField
                    label="{label}"
                    name="{field_name}"
                    type="{input_type}"
                    value={{formData.{field_name}}}
                    onChange={{handleChange}}{disabled_prop}
                />""")
            if field_name in wiring or ui_controlled:
                inner = parts.pop()
                props = " ".join(wiring.get(field_name, []))
                wrapped = f"\n                <div {props}>{inner}\n                </div>" if props else inner
                if ui_controlled:
                    wrapped = f"\n                {{isVisible('{field_name}') && ({wrapped}\n                )}}"
                parts.append(wrapped)
        return "\n".join(parts)

    @staticmethod
    def _field_type_to_input(field: UIField) -> str:
        """Map UIFieldType to HTML input type."""
        mapping = {
            "text": "text",
            "number": "number",
            "date": "date",
            "datetime": "datetime-local",
            "email": "email",
            "phone": "tel",
            "url": "url",
            "password": "password",
            "currency": "number",
            "percent": "number",
        }
        return mapping.get(field.field_type.value, "text")

    def _build_table_columns(self, fields: list[UIField], max_cols: int = 6) -> list[UIField]:
        """Select fields suitable for table column display."""
        display_fields = [
            f for f in fields
            if f.visible
            and f.field_type.value not in ("label", "hidden", "computed", "textarea")
            and not f.is_expression
            and not (f.data_source or f.id).lower().endswith("id")
        ]
        return display_fields[:max_cols]

    def set_route_map(self, route_map: dict[str, str]):
        """Set the route map for resolving dashboard navigation targets.

        The route map is built by the ReactGenerator and maps form/screen names
        to their actual route paths (e.g. {'PatientsForm': '/patients-form'}).
        """
        self._route_map = route_map

    # ── Application context (set by ReactGenerator) ───────────────────────

    def set_app_context(self, app_ir, has_reports: bool = False) -> None:
        """Give the theme the source IR so pages use real table metadata."""
        self._app = app_ir
        self._has_reports = has_reports
        self._action_plans: dict[str, list] = {}
        self._macro_idx: dict[str, dict] = {}
        self._macro_idx_ready = False

    def action_manifest(self) -> dict[str, list[dict]]:
        """Per-screen action decisions recorded while rendering (for traceability)."""
        return {sid: [p.to_dict() for p in plans]
                for sid, plans in getattr(self, "_action_plans", {}).items()}

    def _known_route(self, target: str) -> str:
        """Return the route for ``target`` ONLY if it exists in the route map.

        Exact (normalised) match on form name / screen name / record source.
        No substring guessing and no invented fallback routes.
        """
        from ..ui.action_resolver import norm
        route_map = getattr(self, "_route_map", {}) or {}
        if not target:
            return ""
        wanted = {norm(target), norm(re.sub(r"^(frm|Form_)", "", target, flags=re.I))}
        for key, route in route_map.items():
            if norm(key) in wanted or norm(re.sub(r"^(frm|Form_)", "", key, flags=re.I)) in wanted:
                return route
        return ""

    def _plans_for(self, presentation: UIPresentation, endpoint: str = "") -> list:
        """Resolve (once) every action of a screen into an ActionPlan."""
        from ..ui.action_resolver import resolve_action
        from ...macro_service import macro_index
        if not hasattr(self, "_action_plans"):
            self._action_plans = {}
        if not getattr(self, "_macro_idx_ready", False):
            self._macro_idx = macro_index(self._app) if getattr(self, "_app", None) else {}
            self._macro_idx_ready = True
        sid = presentation.screen_id
        if sid not in self._action_plans:
            self._action_plans[sid] = [
                resolve_action(
                    a,
                    is_bound=bool(presentation.record_source),
                    endpoint=endpoint,
                    resolve_route=self._known_route,
                    has_reports=getattr(self, "_has_reports", False),
                    macros=self._macro_idx,
                )
                for a in presentation.actions
            ]
        return self._action_plans[sid]

    @staticmethod
    def _js_attr(text: str) -> str:
        return (text or "").replace("\\", "\\\\").replace('"', "&quot;").replace("{", "(").replace("}", ")")

    def _render_action_buttons_jsx(self, presentation: UIPresentation, endpoint: str = "",
                                   button_tag: str = "Button", indent: str = "                ") -> str:
        """JSX for a screen's buttons: working onClick, or disabled + reason.

        A button never renders with an empty click handler.
        """
        parts = []
        for plan in self._plans_for(presentation, endpoint):
            label = self._js_attr((plan.label or "").replace("&", "", 1) if (plan.label or "").startswith("&") else plan.label)
            if plan.js:
                title = f' title="{self._js_attr(plan.reason)}"' if plan.reason else ""
                parts.append(f"{indent}<{button_tag} onClick={{() => {plan.js}}}{title}>{label}</{button_tag}>")
            else:
                parts.append(
                    f'{indent}<{button_tag} disabled title="Not migrated: {self._js_attr(plan.reason)}">'
                    f"{label}</{button_tag}>")
        return "\n".join(parts)

    def _action_plans_need_navigate(self, presentation: UIPresentation, endpoint: str = "") -> bool:
        return any(p.js and "navigate(" in p.js for p in self._plans_for(presentation, endpoint))

    # ── Real table metadata ──────────────────────────────────────────────

    def _table_for(self, record_source: Optional[str]):
        app = getattr(self, "_app", None)
        if not app or not record_source:
            return None
        from ..ui.action_resolver import norm
        for t in app.tables:
            if norm(t.name) == norm(record_source):
                return t
        return None

    def _fk_columns(self, table) -> dict[str, "object"]:
        """{child column name -> relationship} for FK columns of ``table``."""
        app = getattr(self, "_app", None)
        out: dict[str, object] = {}
        if not app or table is None:
            return out
        for r in app.relationships:
            if r.child_table == table.name and r.parent_columns and r.child_columns:
                out[r.child_columns[0]] = r
        return out

    def _resolve_table_columns(self, presentation: UIPresentation, max_cols: int = 6) -> list[tuple[str, str]]:
        """(json key, label) pairs backed by real columns of the record source.

        FK columns are skipped: the entity exposes the parent object, not the
        raw id, so a plain column would render blank.
        """
        table = self._table_for(presentation.record_source)
        if table is None:
            return []
        fks = self._fk_columns(table)
        by_name = {c.name.lower(): c for c in table.columns}
        cols: list[tuple[str, str]] = []
        for f in self._build_table_columns(presentation.fields, max_cols=len(presentation.fields) or 1):
            col = by_name.get((f.data_source or f.id or "").lower())
            if col is None or col.name in fks:
                continue
            cols.append((self._to_camel(col.name), f.label or col.name))
            if len(cols) >= max_cols:
                break
        return cols

    def _pk_json_key(self, table) -> str:
        """JSON property of the primary key (what the entity serialises)."""
        for c in table.columns:
            if getattr(c, "primary_key", False):
                return self._to_camel(c.name)
        return "id"

    def _fk_flatten_js(self, presentation: UIPresentation) -> str:
        """JS that turns entity ``{parent:{pk}}`` into the DTO's ``fkId`` field.

        The service resolves FKs from DTO ids; without this an edit form would
        submit no FK value and the update would clear the relationship.
        """
        table = self._table_for(presentation.record_source)
        if table is None:
            return ""
        items = []
        for col_name, r in self._fk_columns(table).items():
            items.append(
                "{ dto: '%s', rel: '%s', key: '%s' }" % (
                    self._to_camel(col_name), self._to_camel(r.parent_table),
                    self._to_camel(r.parent_columns[0])))
        if not items:
            return ""
        return (
            "const FK_FLATTEN = [" + ", ".join(items) + "];\n"
            "function flattenForeignKeys(record) {\n"
            "    const out = { ...record };\n"
            "    FK_FLATTEN.forEach(({ dto, rel, key }) => {\n"
            "        if (out[dto] === undefined && out[rel] && typeof out[rel] === 'object') {\n"
            "            out[dto] = out[rel][key];\n"
            "        }\n"
            "    });\n"
            "    return out;\n"
            "}\n")

    def _resolve_action_route(self, action: UIAction) -> str:
        """Resolve a UIAction to a route that EXISTS in the generated router.

        Returns "" when nothing resolves; callers must then render the action
        as unavailable instead of navigating to an invented path.
        """
        import re

        target = action.target
        if target:
            return self._known_route(target)
        if action.intent in ("open_form", "navigate"):
            label = re.sub(r'[^\x00-\x7F]+', '', action.label or action.id).strip()
            label = re.sub(r"^(open|go\s+to|show|view|navigate\s+to)\s+", "", label, flags=re.IGNORECASE)
            label = re.sub(r"\s*(form|page)$", "", label, flags=re.IGNORECASE).strip()
            return self._known_route(label)
        return ""

