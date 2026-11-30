"""Classic Enterprise Theme — clean, professional design with top navigation.

This theme reproduces the existing ReactGenerator output (the "apple" design).
It serves as the zero-regression baseline and deterministic fallback.
"""
from __future__ import annotations

from .base import Theme
from ..ui.models import UIPresentation, UIField, InfoLevel


class ClassicTheme(Theme):
    """Classic enterprise design — top navbar, traditional tables, blue/gray palette."""

    @property
    def name(self) -> str:
        return "Classic Enterprise"

    @property
    def key(self) -> str:
        return "classic"

    # ──────────────────────────────────── CSS

    def get_css(self, app_name: str, presentations: list[UIPresentation]) -> dict[str, str]:
        css_files = {
            "index.css": """@import './styles/tokens.css';
@import './styles/reset.css';

/* ───────── App shell: sidebar + topbar ───────── */
:root {
  --c-primary: #1762b5; --c-primary-dark: #124d8f; --c-primary-soft: #eaf1fb;
  --c-bg: #f1f5f9; --c-surface: #ffffff; --c-border: #e2e8f0;
  --c-text: #1e293b; --c-muted: #64748b; --c-danger: #dc2626; --c-success: #16a34a;
  --radius: 10px; --shadow: 0 1px 3px rgba(15,23,42,.06), 0 4px 12px rgba(15,23,42,.05);
}
* { box-sizing: border-box; }
body { margin: 0; font-family: 'Segoe UI', system-ui, -apple-system, Roboto, sans-serif; background: var(--c-bg); color: var(--c-text); }
/* Explicit row direction: reset.css declares `.app { flex-direction: column }`
   for the top-navbar shell, which otherwise stacks the page under the sidebar.
   `body .app` outranks it whatever order the bundler injects the sheets in. */
body .app { display: flex; flex-direction: row; align-items: stretch; min-height: 100vh; background: var(--c-bg); color: var(--c-text); }
.sidebar { width: 250px; flex: 0 0 250px; align-self: flex-start; background: #0f2747; color: #cbd5e1; display: flex; flex-direction: column; position: sticky; top: 0; height: 100vh; z-index: 10; }
.sidebar-brand { display: flex; align-items: center; gap: 10px; padding: 18px 18px 14px; color: #fff; font-weight: 800; font-size: 16px; border-bottom: 1px solid rgba(255,255,255,.08); }
.sidebar-brand .logo { width: 32px; height: 32px; border-radius: 8px; background: linear-gradient(135deg,#3b82f6,#1762b5); display: grid; place-items: center; font-size: 15px; }
.sidebar-search { margin: 12px 14px 6px; padding: 8px 10px; border-radius: 8px; border: 1px solid rgba(255,255,255,.12); background: rgba(255,255,255,.06); color: #fff; font-size: 13px; outline: none; }
.sidebar-search::placeholder { color: #94a3b8; }
.sidebar-nav { flex: 1; overflow-y: auto; padding: 6px 10px 16px; display: flex; flex-direction: column; gap: 2px; }
.sidebar-section { font-size: 10.5px; text-transform: uppercase; letter-spacing: .08em; color: #64748b; padding: 12px 10px 4px; font-weight: 700; }
.sidebar-nav a { display: flex; align-items: center; gap: 10px; color: #cbd5e1; text-decoration: none; padding: 8px 10px; border-radius: 7px; font-size: 13.5px; font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.sidebar-nav a:hover { background: rgba(255,255,255,.07); color: #fff; }
.sidebar-nav a.active { background: var(--c-primary); color: #fff; font-weight: 600; }
.nav-dot { width: 22px; height: 22px; border-radius: 6px; flex-shrink: 0; display: grid; place-items: center; font-size: 11px; font-weight: 700; background: rgba(255,255,255,.1); color: #fff; }
.main { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.topbar { height: 56px; background: var(--c-surface); border-bottom: 1px solid var(--c-border); display: flex; align-items: center; justify-content: space-between; padding: 0 24px; position: sticky; top: 0; z-index: 5; }
.topbar-title { font-weight: 700; color: var(--c-text); font-size: 15px; }
.topbar-user { display: flex; align-items: center; gap: 8px; color: var(--c-muted); font-size: 13px; }
.topbar-user .avatar { width: 30px; height: 30px; border-radius: 50%; background: var(--c-primary-soft); color: var(--c-primary); display: grid; place-items: center; font-weight: 700; }
.content { padding: 24px; flex: 1; }
.navbar { display: none; }

/* ───────── Home ───────── */
.home-hero { background: linear-gradient(135deg,#1762b5,#0f2747); color: #fff; border-radius: 14px; padding: 28px 32px; margin-bottom: 24px; box-shadow: var(--shadow); }
.home-hero h1 { margin: 0 0 6px; font-size: 26px; font-weight: 800; color: #fff; }
.home-hero p { margin: 0; opacity: .85; }
.home-stats { display: flex; gap: 14px; margin-top: 18px; flex-wrap: wrap; }
.home-stat { background: rgba(255,255,255,.12); border-radius: 10px; padding: 10px 16px; min-width: 120px; }
.home-stat strong { display: block; font-size: 22px; }
.home-stat span { font-size: 12px; opacity: .8; }
.tile-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 16px; }
.tile { display: flex; gap: 12px; align-items: flex-start; background: var(--c-surface); border: 1px solid var(--c-border); border-radius: var(--radius); padding: 16px; text-decoration: none; color: var(--c-text); box-shadow: var(--shadow); transition: transform .15s, box-shadow .15s, border-color .15s; }
.tile:hover { transform: translateY(-2px); border-color: #88a9d6; box-shadow: 0 8px 20px rgba(11,59,130,.12); }
.tile-icon { width: 38px; height: 38px; border-radius: 9px; display: grid; place-items: center; font-weight: 800; color: #fff; flex-shrink: 0; }
.tile-title { font-weight: 700; font-size: 14.5px; margin-bottom: 3px; }
.tile-sub { font-size: 12px; color: var(--c-muted); }
.section-title { font-size: 13px; font-weight: 700; color: var(--c-muted); text-transform: uppercase; letter-spacing: .06em; margin: 8px 0 12px; }

/* ───────── Page primitives ───────── */
.page-card { background: var(--c-surface); border: 1px solid var(--c-border); border-radius: 12px; padding: 22px 24px; box-shadow: var(--shadow); }
.page-header { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 16px; padding-bottom: 14px; border-bottom: 1px solid var(--c-border); }
.page-header h1 { margin: 0; font-size: 22px; font-weight: 800; color: var(--c-text); }
.form-description, .source-badge { display: inline-flex; align-items: center; gap: 6px; font-size: 12px; color: var(--c-muted); background: #f8fafc; border: 1px solid var(--c-border); border-radius: 999px; padding: 4px 10px; margin: 0 0 18px; }
form { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 14px 20px; }
form > .form-actions, form > .error, form > [role="alert"] { grid-column: 1 / -1; }
.form-group { display: flex; flex-direction: column; gap: 6px; margin-bottom: 4px; }
.form-group label { font-size: 13px; font-weight: 600; color: #334155; }
.required { color: var(--c-danger); }
input, select, textarea { font: inherit; font-size: 14px; padding: 9px 11px; border: 1px solid #cbd5e1; border-radius: 8px; background: #fff; color: var(--c-text); transition: border-color .15s, box-shadow .15s; }
input:focus, select:focus, textarea:focus { outline: none; border-color: var(--c-primary); box-shadow: 0 0 0 3px rgba(23,98,181,.15); }
input[type="checkbox"], input[type="radio"] { width: 18px; height: 18px; accent-color: var(--c-primary); }
textarea { min-height: 90px; resize: vertical; }
.error { color: var(--c-danger); font-size: 12.5px; }
.form-actions, .button-group { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 18px; padding-top: 16px; border-top: 1px solid var(--c-border); }
button, .btn { font: inherit; font-size: 14px; font-weight: 600; padding: 9px 18px; border-radius: 8px; border: 1px solid transparent; background: var(--c-primary); color: #fff; cursor: pointer; transition: background .15s, transform .05s; }
button:hover, .btn:hover { background: var(--c-primary-dark); }
button:active { transform: translateY(1px); }
button:disabled { opacity: .55; cursor: not-allowed; }
.btn-secondary, button[class*="secondary"] { background: #fff; color: #334155; border-color: #cbd5e1; }
.btn-secondary:hover, button[class*="secondary"]:hover { background: #f1f5f9; }
.table-wrapper { overflow-x: auto; border: 1px solid var(--c-border); border-radius: 10px; margin-bottom: 16px; }
.data-table { width: 100%; border-collapse: collapse; font-size: 13.5px; background: #fff; }
.data-table th { background: #f8fafc; text-align: left; padding: 11px 14px; font-weight: 700; color: #475569; font-size: 12px; text-transform: uppercase; letter-spacing: .04em; border-bottom: 1px solid var(--c-border); position: sticky; top: 0; }
.data-table td { padding: 11px 14px; border-bottom: 1px solid #f1f5f9; }
.data-table tbody tr:nth-child(even) { background: #fbfdff; }
.data-table tbody tr:hover { background: var(--c-primary-soft); cursor: pointer; }
.empty { text-align: center; color: var(--c-muted); padding: 32px; background: #f8fafc; border: 1px dashed #cbd5e1; border-radius: 10px; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: none; } }
@media (max-width: 820px) {
  body .app { flex-direction: column; }
  .sidebar { width: 100%; flex: 0 0 auto; align-self: stretch; height: auto; position: static; }
  .sidebar-nav { flex-direction: row; overflow-x: auto; }
  .sidebar-section, .sidebar-search { display: none; }
  .content { padding: 14px; }
}
"""
        }
        
        # Dynamic per-page styles (CSS Modules)
        for p in presentations:
            name = self._to_pascal(p.screen_id.replace("frm", ""))
            hue = sum(ord(c) for c in name) % 360
            css_files[f"pages/{name}Page.module.css"] = f"""/* {name} CSS Module */
.pageContainer {{
    --form-accent: hsl({hue}, 65%, 40%);
    animation: fadeIn 0.4s ease-out;
    background: #fff;
    border: 1px solid #e2e8f0;
    border-top: 4px solid var(--form-accent);
    border-radius: 12px;
    padding: 22px 24px;
    margin-bottom: 2rem;
    box-shadow: 0 1px 3px rgba(15,23,42,.06), 0 4px 12px rgba(15,23,42,.05);
}}
.pageContainer:hover {{
    border-color: #88a9d6;
    box-shadow: 0 4px 12px rgba(11,59,130,.10);
}}

.pageContainer :global(h1) {{
    color: #1e293b;
    font-size: 22px;
    margin-bottom: 0.5rem;
    font-weight: 800;
}}

.pageContainer :global(.btn), .pageContainer :global(button[type="submit"]) {{
    background-color: #1762b5;
    border-radius: 5px;
    padding: 9px 14px;
    font-weight: 700;
    color: #fff;
    border: none;
    cursor: pointer;
}}
.pageContainer :global(.btn):hover {{
    background-color: #124d8f;
}}
"""
        return css_files

    # ──────────────────────────────────── Pages

    def _columns_js(self, presentation, var_name: str) -> tuple[str, str]:
        """(JS columns declaration, primary-key JSON key) from real table metadata."""
        table = self._table_for(presentation.record_source)
        pk = self._pk_json_key(table) if table is not None else "id"
        cols = self._resolve_table_columns(presentation)
        if cols:
            items = ",\n        ".join("{ key: '%s', label: '%s' }" % (k, l.replace("'", "\\'")) for k, l in cols)
            return f"const columns = [\n        {items},\n    ];", pk
        # No column resolvable from metadata: derive from the returned rows.
        return (
            f"const sample = ({var_name} && {var_name}[0]) || {{}};\n"
            "    const columns = Object.keys(sample)\n"
            "        .filter((k) => sample[k] === null || typeof sample[k] !== 'object')\n"
            "        .slice(0, 6)\n"
            "        .map((k) => ({ key: k, label: k }));"), pk

    def render_list_page(self, presentation, endpoint, api_name, helper_imports):
        page_name = self._to_pascal(presentation.screen_id.replace("frm", ""))
        var_name = self._to_camel(page_name)
        columns_js, pk = self._columns_js(presentation, var_name)

        return f"""import React, {{ useState }} from 'react';
import {{ useNavigate }} from 'react-router-dom';
import {{ getAll }} from '../services/{api_name}Service';
import {{ useApi }} from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './{page_name}Page.module.css';

export default function {page_name}Page() {{
    const navigate = useNavigate();
    const {{ data: {var_name}, loading, error }} = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={{error}} />;

    {columns_js}

    return (
        <div className={{`${{styles.pageContainer}} {page_name.lower()}-page`}}>
            <PageHeader title="{presentation.screen_name}" />
            
            {{!{var_name} || {var_name}.length === 0 ? (
                <EmptyState message="No {page_name.lower()}s found." />
            ) : (
                <DataTable 
                    data={{{var_name}}} 
                    columns={{columns}} 
                    onRowClick={{(row) => navigate(`/{endpoint}/${{row['{pk}']}}`)}}
                />
            )}}
            
            <Button onClick={{() => navigate(`/{endpoint}/new`)}}>Add New</Button>
        </div>
    );
}}
"""

    def render_form_page(self, presentation, endpoint, api_name, helper_imports):
        page_name = self._to_pascal(presentation.screen_id.replace("frm", ""))
        ev = self._event_support(presentation)
        vp = self._validation_for(presentation)
        opt = self._options_support(presentation)
        form_fields_jsx = self._build_form_fields_jsx(presentation.fields, ev["wiring"], ev["uses_ui"],
                                                      vp.keys, options=opt["plans"])
        opt_decls = (opt["decls"] + "\n") if opt["active"] else ""
        validate_decl = (vp.js + "\n") if vp.active else ""
        validate_gate = ("        const validationErrors = validate(formData);\n"
                         "        setErrors(validationErrors);\n"
                         "        if (Object.keys(validationErrors).length > 0) return;\n") if vp.active else ""
        fk_js = self._fk_flatten_js(presentation)
        load_expr = "flattenForeignKeys(data)" if fk_js else "data"
        if ev["load_js"]:
            # Access fires Open/Load/Current once the record is available.
            load_expr = f"{ev['load_js']}({load_expr})"
        change_decl = (self.HANDLE_CHANGE_WITH_HOOKS if ev["hooks"] else
                       "    const handleChange = (e) => {\n"
                       "        const { name, value, type, checked } = e.target;\n"
                       "        setFormData(prev => ({\n"
                       "            ...prev,\n"
                       "            [name]: type === 'checkbox' ? checked : value\n"
                       "        }));\n"
                       "    };\n")
        new_record_load = (f"    useEffect(() => {{\n        if (!isEdit) setFormData({ev['load_js']}({{}}));\n    }}, [isEdit]);\n\n"
                           if ev["load_js"] else "")
        ev_decls = ev["decls"] + "\n" if ev["decls"] else ""

        return f"""import React, {{ useState, useEffect }} from 'react';
import {{ useNavigate, useParams }} from 'react-router-dom';
import {{ getById, create, update }} from '../services/{api_name}Service';
import PageHeader from '../components/common/PageHeader';
import FormField from '../components/common/FormField';
import Button from '../components/common/Button';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
{opt["imports"]}
import styles from './{page_name}Page.module.css';

{fk_js}
export default function {page_name}FormPage() {{
    const {{ id }} = useParams();
    const navigate = useNavigate();
    const isEdit = Boolean(id) && id !== 'new';
    const [formData, setFormData] = useState({{}});
    const [loading, setLoading] = useState(isEdit);
    const [error, setError] = useState(null);
    const [errors, setErrors] = useState({{}});
    const [submitError, setSubmitError] = useState(null);

    useEffect(() => {{
        if (isEdit) {{
            getById(id)
                .then(data => setFormData({load_expr}))
                .catch(err => setError(err.message))
                .finally(() => setLoading(false));
        }}
    }}, [id, isEdit]);

{opt_decls}{new_record_load}{ev_decls}{validate_decl}{change_decl}
    const handleSubmit = async (e) => {{
        e.preventDefault();
        setSubmitError(null);
{validate_gate}        try {{
            if (isEdit) await update(id, formData);
            else await create(formData);
            navigate('/{endpoint}');
{self.SUBMIT_ERROR_HANDLING}    }};

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={{error}} />;

    return (
        <div className={{`${{styles.pageContainer}} {page_name.lower()}-form`}}>
            <PageHeader title={{isEdit ? \'Edit {presentation.screen_name}\' : \'Add {presentation.screen_name}\'}} />
            {{submitError && <ErrorMessage message={{submitError}} />}}
            <form onSubmit={{handleSubmit}} noValidate>
{opt["error_jsx"]}{form_fields_jsx}
                <div className="form-actions">
                    <Button type="submit">Save</Button>
                    <Button variant="secondary" onClick={{() => navigate(`/{endpoint}`)}}>Cancel</Button>
                </div>
            </form>
        </div>
    );
}}
"""

    def render_dashboard_page(self, presentation, endpoint, api_name, helper_imports):
        page_name = self._to_pascal(presentation.screen_id.replace("frm", ""))
        buttons_jsx = self._render_action_buttons_jsx(presentation, endpoint)
        ev = self._event_support(presentation)
        opt = self._options_support(presentation)
        needs_navigate = self._action_plans_need_navigate(presentation, endpoint) or ev["needs_navigate"]
        form_fields_jsx = self._build_form_fields_jsx(presentation.fields, ev["wiring"], ev["uses_ui"],
                                                      options=opt["plans"])
        nav_import = "import { useNavigate } from 'react-router-dom';\n" if needs_navigate else ""
        nav_decl = "    const navigate = useNavigate();\n" if needs_navigate else ""
        # Fields of an unbound form are plain inputs: they need local state
        # (the previous output referenced formData/handleChange without
        # declaring them, which crashed the page at render time).
        if form_fields_jsx.strip():
            change_decl = (self.HANDLE_CHANGE_WITH_HOOKS if ev["hooks"] else
                           "    const handleChange = (e) => {\n"
                           "        const { name, value, type, checked } = e.target;\n"
                           "        setFormData((prev) => ({ ...prev, [name]: type === 'checkbox' ? checked : value }));\n"
                           "    };\n")
            load_effect = (f"    useEffect(() => {{ setFormData({ev['load_js']}(formData)); }}, []);\n"
                           if ev["load_js"] else "")
            state_decl = ("    const [formData, setFormData] = useState({});\n"
                          + opt["decls"] + ev["decls"] + change_decl + load_effect)
            react_import = ("import React, { useState, useEffect } from 'react';"
                            if (ev["load_js"] or opt["active"]) else "import React, { useState } from 'react';")
            field_import = "import FormField from '../components/common/FormField';\n" + opt["imports"]
        else:
            state_decl, react_import, field_import = "", "import React from 'react';", ""
        button_import = "import Button from '../components/common/Button';\n" if buttons_jsx.strip() else ""
        button_block = (f'            <div className="button-group">\n{buttons_jsx}\n            </div>\n'
                        if buttons_jsx.strip() else "")

        return f"""{react_import}
{nav_import}import PageHeader from '../components/common/PageHeader';
{button_import}{field_import}
import styles from './{page_name}Page.module.css';

export default function {page_name}Page() {{
{nav_decl}{state_decl}    return (
        <div className={{`${{styles.pageContainer}} {page_name.lower()}-page`}}>
            <PageHeader title="{presentation.screen_name}" />
            <p className="source-badge">Migrated from Access form <strong>{presentation.screen_id}</strong></p>
{opt["error_jsx"]}{form_fields_jsx}
{button_block}        </div>
    );
}}
"""

    def render_detail_page(self, presentation, endpoint, api_name, helper_imports):
        return self.render_list_page(presentation, endpoint, api_name, helper_imports)

    def render_master_detail_page(self, presentation, endpoint, api_name, helper_imports):
        return self.render_list_page(presentation, endpoint, api_name, helper_imports)

    def render_app_shell(self, app_name, pages, report_import, report_route, report_link) -> dict[str, str]:
        import json as _json
        imports = "\n".join(p["import"] for p in pages)
        routes = "\n".join(p["routes"] for p in pages)

        nav_items = [{"path": p.get("nav_path", "/"), "label": p.get("nav_link_text", ""),
                      "data": bool(p.get("dashboard_api_name"))} for p in pages]
        if report_link:
            import re as _re
            m = _re.search(r'to="([^"]+)"', report_link)
            if m:
                nav_items.append({"path": m.group(1), "label": "Reports", "data": False})
        nav_js = _json.dumps(nav_items, indent=2, ensure_ascii=False)
        app_name_js = _json.dumps(app_name)

        nav_module = f"""// Navigation model shared by the sidebar and the home dashboard.
export const APP_NAME = {app_name_js};

export const NAV_ITEMS = {nav_js};

const PALETTE = ['#1762b5', '#0d9488', '#7c3aed', '#db2777', '#ea580c', '#16a34a', '#0891b2', '#9333ea'];

export function colorFor(label) {{
    let h = 0;
    for (const c of String(label)) h = (h * 31 + c.charCodeAt(0)) >>> 0;
    return PALETTE[h % PALETTE.length];
}}

export function initials(label) {{
    const words = String(label).replace(/[^A-Za-z0-9 ]/g, ' ').trim().split(/\\s+/).filter(Boolean);
    return ((words[0] || '?')[0] + ((words[1] || '')[0] || '')).toUpperCase();
}}
"""

        app_jsx = """import React from 'react';
import { BrowserRouter as Router } from 'react-router-dom';
import AppLayout from './components/layout/AppLayout';
import AppRouter from './routes/AppRouter';
import ErrorBoundary from './components/common/ErrorBoundary';

export default function App() {
    return (
        <ErrorBoundary>
            <Router>
                <AppLayout>
                    <AppRouter />
                </AppLayout>
            </Router>
        </ErrorBoundary>
    );
}
"""

        app_router_jsx = f"""import React from 'react';
import {{ Routes, Route, Link }} from 'react-router-dom';
import {{ APP_NAME, NAV_ITEMS, colorFor, initials }} from '../components/layout/navItems';
{report_import}{imports}

export default function AppRouter() {{
    return (
        <Routes>
            <Route path="/" element={{<HomePage />}} />
{report_route}{routes}
        </Routes>
    );
}}

function Tile({{ item, sub }}) {{
    return (
        <Link to={{item.path}} className="tile">
            <span className="tile-icon" style={{{{ background: colorFor(item.label) }}}}>{{initials(item.label)}}</span>
            <span>
                <div className="tile-title">{{item.label}}</div>
                <div className="tile-sub">{{sub}}</div>
            </span>
        </Link>
    );
}}

function HomePage() {{
    const dataPages = NAV_ITEMS.filter((i) => i.data);
    const screens = NAV_ITEMS.filter((i) => !i.data);
    return (
        <div className="home">
            <section className="home-hero">
                <h1>{{APP_NAME}}</h1>
                <p>Modernized web application migrated from Microsoft Access.</p>
                <div className="home-stats">
                    <div className="home-stat"><strong>{{NAV_ITEMS.length}}</strong><span>Screens</span></div>
                    <div className="home-stat"><strong>{{dataPages.length}}</strong><span>Data modules</span></div>
                    <div className="home-stat"><strong>{{screens.length}}</strong><span>Menus &amp; dialogs</span></div>
                </div>
            </section>
            {{dataPages.length > 0 && (<>
                <div className="section-title">Data modules</div>
                <div className="tile-grid" style={{{{ marginBottom: 24 }}}}>
                    {{dataPages.map((i) => <Tile key={{i.path}} item={{i}} sub="Browse, add and edit records" />)}}
                </div>
            </>)}}
            {{screens.length > 0 && (<>
                <div className="section-title">Menus, dialogs &amp; tools</div>
                <div className="tile-grid">
                    {{screens.map((i) => <Tile key={{i.path}} item={{i}} sub="Open screen" />)}}
                </div>
            </>)}}
        </div>
    );
}}
"""

        app_layout_jsx = """import React, { useMemo, useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { APP_NAME, NAV_ITEMS, colorFor, initials } from './navItems';

export default function AppLayout({ children }) {
    const [query, setQuery] = useState('');
    const location = useLocation();
    const q = query.trim().toLowerCase();
    const filtered = useMemo(
        () => NAV_ITEMS.filter((i) => !q || i.label.toLowerCase().includes(q)),
        [q],
    );
    const dataItems = filtered.filter((i) => i.data);
    const otherItems = filtered.filter((i) => !i.data);
    const current = NAV_ITEMS.find((i) => i.path !== '/' && location.pathname.startsWith(i.path));

    const renderLink = (i) => (
        <NavLink key={i.path} to={i.path} title={i.label}
                 className={({ isActive }) => (isActive ? 'active' : '')}>
            <span className="nav-dot" style={{ background: colorFor(i.label) }}>{initials(i.label)}</span>
            {i.label}
        </NavLink>
    );

    return (
        <div className="app">
            <aside className="sidebar">
                <div className="sidebar-brand">
                    <span className="logo">{initials(APP_NAME)}</span>
                    <span>{APP_NAME}</span>
                </div>
                <input className="sidebar-search" placeholder="Search screens…"
                       value={query} onChange={(e) => setQuery(e.target.value)} />
                <nav className="sidebar-nav">
                    <NavLink to="/" end className={({ isActive }) => (isActive ? 'active' : '')}>
                        <span className="nav-dot">⌂</span>Home
                    </NavLink>
                    {dataItems.length > 0 && <div className="sidebar-section">Data</div>}
                    {dataItems.map(renderLink)}
                    {otherItems.length > 0 && <div className="sidebar-section">Screens</div>}
                    {otherItems.map(renderLink)}
                </nav>
            </aside>
            <div className="main">
                <header className="topbar">
                    <div className="topbar-title">{current ? current.label : 'Home'}</div>
                    <div className="topbar-user"><span className="avatar">U</span>User</div>
                </header>
                <main className="content">{children}</main>
            </div>
        </div>
    );
}
"""

        return {
            "App.jsx": app_jsx,
            "routes/AppRouter.jsx": app_router_jsx,
            "components/layout/AppLayout.jsx": app_layout_jsx,
            "components/layout/navItems.js": nav_module,
        }
