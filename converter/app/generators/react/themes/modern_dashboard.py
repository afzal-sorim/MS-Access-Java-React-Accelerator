"""Modern Dashboard Theme — dark sidebar, card-based layouts, gradient accents.

Features:
- Collapsible dark sidebar navigation
- Card-based data display with stat widgets
- Gradient header accents
- Dark mode color scheme with vibrant accent colors
- Floating card panels for forms
"""
from __future__ import annotations

from .base import Theme
from ..ui.models import UIPresentation, InfoLevel


class ModernDashboardTheme(Theme):

    @property
    def name(self) -> str:
        return "Modern Dashboard"

    @property
    def key(self) -> str:
        return "modern_dashboard"

    def get_css(self, app_name: str, presentations: list) -> dict[str, str]:
        css_files = {
            "index.css": """:root {
    --md-bg-dark: #0f172a;
    --md-bg-surface: #1e293b;
    --md-bg-card: #1e293b;
    --md-bg-hover: #334155;
    --md-text-primary: #f1f5f9;
    --md-text-secondary: #94a3b8;
    --md-text-muted: #64748b;
    --md-accent: #6366f1;
    --md-accent-light: #818cf8;
    --md-accent-gradient: linear-gradient(135deg, #6366f1, #8b5cf6);
    --md-success: #22c55e;
    --md-warning: #f59e0b;
    --md-danger: #ef4444;
    --md-border: #334155;
    --md-radius: 12px;
    --md-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.3);
    --md-shadow-lg: 0 10px 25px -3px rgba(0, 0, 0, 0.4);
    --md-sidebar-width: 260px;
}

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

* { box-sizing: border-box; margin: 0; padding: 0; }
body {
    font-family: 'Inter', system-ui, sans-serif;
    background: var(--md-bg-dark);
    color: var(--md-text-primary);
    line-height: 1.6;
}

.app {
    display: flex;
    min-height: 100vh;
}

/* ─── Sidebar Navigation ─── */
.sidebar {
    width: var(--md-sidebar-width);
    background: var(--md-bg-surface);
    border-right: 1px solid var(--md-border);
    display: flex;
    flex-direction: column;
    position: fixed;
    height: 100vh;
    overflow-y: auto;
    z-index: 100;
}

.sidebar-header {
    padding: 1.5rem;
    border-bottom: 1px solid var(--md-border);
}

.sidebar-header h1 {
    font-size: 1.25rem;
    font-weight: 800;
    background: var(--md-accent-gradient);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}

.sidebar-nav {
    padding: 1rem 0;
    flex: 1;
}

.sidebar-nav a {
    display: flex;
    align-items: center;
    padding: 0.75rem 1.5rem;
    color: var(--md-text-secondary);
    text-decoration: none;
    font-size: 0.9rem;
    font-weight: 500;
    transition: all 0.2s;
    border-left: 3px solid transparent;
}

.sidebar-nav a:hover {
    background: var(--md-bg-hover);
    color: var(--md-text-primary);
    border-left-color: var(--md-accent);
}

.sidebar-nav a.active {
    background: rgba(99, 102, 241, 0.1);
    color: var(--md-accent-light);
    border-left-color: var(--md-accent);
}

/* ─── Main Content ─── */
.content {
    margin-left: var(--md-sidebar-width);
    flex: 1;
    padding: 2rem;
    min-height: 100vh;
}

.page-header {
    margin-bottom: 2rem;
}

.page-header h1 {
    font-size: 1.75rem;
    font-weight: 800;
    color: var(--md-text-primary);
    margin-bottom: 0.25rem;
}

.page-header p {
    color: var(--md-text-secondary);
    font-size: 0.9rem;
}

/* ─── Cards ─── */
.card {
    background: var(--md-bg-card);
    border: 1px solid var(--md-border);
    border-radius: var(--md-radius);
    padding: 1.5rem;
    margin-bottom: 1.5rem;
    box-shadow: var(--md-shadow);
    transition: transform 0.2s, box-shadow 0.2s;
}

.card:hover {
    box-shadow: var(--md-shadow-lg);
}

.card h2 {
    font-size: 1rem;
    font-weight: 700;
    margin-bottom: 1rem;
    color: var(--md-text-primary);
}

.card-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
    gap: 1.5rem;
}

.stat-card {
    background: var(--md-bg-card);
    border: 1px solid var(--md-border);
    border-radius: var(--md-radius);
    padding: 1.25rem;
    text-align: center;
}

.stat-card .stat-value {
    font-size: 2rem;
    font-weight: 800;
    background: var(--md-accent-gradient);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}

.stat-card .stat-label {
    font-size: 0.8rem;
    color: var(--md-text-muted);
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

/* ─── Forms ─── */
.form-group { margin-bottom: 1.25rem; }
.form-group label {
    display: block;
    margin-bottom: 0.4rem;
    font-weight: 600;
    font-size: 0.85rem;
    color: var(--md-text-secondary);
    text-transform: uppercase;
    letter-spacing: 0.03em;
}

.form-group input, .form-group select, .form-group textarea {
    width: 100%;
    padding: 0.75rem 1rem;
    background: var(--md-bg-dark);
    border: 1px solid var(--md-border);
    border-radius: 8px;
    color: var(--md-text-primary);
    font-size: 0.9rem;
    transition: border-color 0.2s, box-shadow 0.2s;
}

.form-group input:focus, .form-group select:focus, .form-group textarea:focus {
    outline: none;
    border-color: var(--md-accent);
    box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.15);
}

.form-actions {
    display: flex;
    gap: 0.75rem;
    margin-top: 1.5rem;
    padding-top: 1.5rem;
    border-top: 1px solid var(--md-border);
}

/* ─── Buttons ─── */
.btn {
    padding: 0.65rem 1.25rem;
    border-radius: 8px;
    background: var(--md-accent-gradient);
    color: white;
    border: none;
    cursor: pointer;
    font-weight: 600;
    font-size: 0.85rem;
    transition: all 0.2s;
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
}

.btn:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(99, 102, 241, 0.3);
}

.btn-secondary {
    background: var(--md-bg-hover);
    color: var(--md-text-primary);
}

.btn-secondary:hover {
    background: var(--md-border);
}

.btn-danger {
    background: var(--md-danger);
}

/* ─── Table ─── */
.data-table {
    width: 100%;
    border-collapse: collapse;
    margin: 1rem 0;
}

.data-table th, .data-table td {
    padding: 0.875rem 1rem;
    text-align: left;
    border-bottom: 1px solid var(--md-border);
}

.data-table th {
    font-weight: 600;
    font-size: 0.75rem;
    color: var(--md-text-muted);
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

.data-table tr:hover td {
    background: rgba(99, 102, 241, 0.05);
}

.data-table a {
    color: var(--md-accent-light);
    text-decoration: none;
    font-weight: 500;
}

/* ─── Utilities ─── */
.two-column {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 1rem;
}

.section-card { /* alias for card */ }

.loading { text-align: center; padding: 3rem; color: var(--md-text-muted); }
.error { color: #fca5a5; padding: 1rem; background: rgba(239, 68, 68, 0.1); border: 1px solid rgba(239, 68, 68, 0.3); border-radius: 8px; margin: 1rem 0; }
.empty { text-align: center; color: var(--md-text-muted); padding: 3rem; }

.info-field {
    display: flex;
    padding: 0.75rem 0;
    border-bottom: 1px solid var(--md-border);
}

.info-label {
    width: 180px;
    font-weight: 600;
    color: var(--md-text-muted);
    font-size: 0.8rem;
    text-transform: uppercase;
}

.info-value { flex: 1; color: var(--md-text-primary); }

.button-group {
    display: flex;
    flex-wrap: wrap;
    gap: 0.75rem;
    margin-top: 1.5rem;
}

@media (max-width: 768px) {
    .sidebar { display: none; }
    .content { margin-left: 0; }
    .two-column { grid-template-columns: 1fr; }
    .card-grid { grid-template-columns: 1fr; }
}

@keyframes fadeIn {
    from { opacity: 0; transform: translateY(8px); }
    to { opacity: 1; transform: translateY(0); }
}
"""
        }
        for p in presentations:
            name = self._to_pascal(p.screen_id.replace("frm", ""))
            cls = name.lower()
            css_files[f"pages/{name}Page.module.css"] = f"""/* {name} CSS Module */
.pageContainer, .{cls}-page, .{cls}-form {{
    animation: fadeIn 0.3s ease-out;
}}
"""
        return css_files

    # ──────────────────────────────────── Pages

    def render_list_page(self, presentation, endpoint, api_name, helper_imports):
        page_name = self._to_pascal(presentation.screen_id.replace("frm", ""))
        var_name = self._to_camel(page_name)
        
        return f"""import React, {{ useState }} from 'react';
import {{ useNavigate }} from 'react-router-dom';
import {{ getAll }} from '../services/{api_name}Service';
import {{ useApi }} from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import Card from '../components/common/Card';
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

    const columns = [
        {{ key: 'id', label: 'ID' }},
        // TODO: Map other columns
    ];

    return (
        <div className="{page_name.lower()}-page">
            <PageHeader 
                title="{presentation.screen_name}" 
                subtitle={{`${{{var_name} ? {var_name}.length : 0}} records found`}}
            />
            
            <Card>
                {{!{var_name} || {var_name}.length === 0 ? (
                    <EmptyState message="No {page_name.lower()}s found." />
                ) : (
                    <DataTable 
                        data={{{var_name}}} 
                        columns={{columns}} 
                        onRowClick={{(row) => navigate(`/{endpoint}/${{row.id}}`)}}
                    />
                )}}
            </Card>
            
            <Button onClick={{() => navigate(`/{endpoint}/new`)}}>+ Add New</Button>
        </div>
    );
}}
"""

    def render_form_page(self, presentation, endpoint, api_name, helper_imports):
        page_name = self._to_pascal(presentation.screen_id.replace("frm", ""))
        form_fields_jsx = self._build_form_fields_jsx(presentation.fields)

        return f"""import React, {{ useState, useEffect }} from 'react';
import {{ useNavigate, useParams }} from 'react-router-dom';
import {{ getById, create, update }} from '../services/{api_name}Service';
import PageHeader from '../components/common/PageHeader';
import FormField from '../components/common/FormField';
import Button from '../components/common/Button';
import Card from '../components/common/Card';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';

import styles from './{page_name}Page.module.css';

export default function {page_name}FormPage() {{
    const {{ id }} = useParams();
    const navigate = useNavigate();
    const isEdit = Boolean(id);
    const [formData, setFormData] = useState({{}});
    const [loading, setLoading] = useState(isEdit);
    const [error, setError] = useState(null);

    useEffect(() => {{
        if (isEdit) {{
            getById(id)
                .then(data => setFormData(data))
                .catch(err => setError(err.message))
                .finally(() => setLoading(false));
        }}
    }}, [id, isEdit]);

    const handleChange = (e) => {{
        const {{ name, value, type, checked }} = e.target;
        setFormData(prev => ({{
            ...prev,
            [name]: type === 'checkbox' ? checked : value
        }}));
    }};

    const handleSubmit = async (e) => {{
        e.preventDefault();
        try {{
            if (isEdit) await update(id, formData);
            else await create(formData);
            navigate('/{endpoint}');
        }} catch (err) {{
            setError(err.message);
        }}
    }};

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={{error}} />;

    return (
        <div className="{page_name.lower()}-form">
            <PageHeader title={{isEdit ? \'Edit {presentation.screen_name}\' : \'Add {presentation.screen_name}\'}} />
            <Card>
                <form onSubmit={{handleSubmit}}>
{form_fields_jsx}
                    <div className="form-actions">
                        <Button type="submit">Save</Button>
                        <Button variant="secondary" onClick={{() => navigate(`/{endpoint}`)}}>Cancel</Button>
                    </div>
                </form>
            </Card>
        </div>
    );
}}
"""

    def render_dashboard_page(self, presentation, endpoint, api_name, helper_imports):
        page_name = self._to_pascal(presentation.screen_id.replace("frm", ""))
        button_cards = []
        for action in presentation.actions:
            route = self._resolve_action_route(action)
            on_click = (
                f"role=\"button\" tabIndex={{0}} onClick={{() => navigate('{route}')}} "
                f"onKeyDown={{(e) => {{ if (e.key === 'Enter' || e.key === ' ') {{ e.preventDefault(); navigate('{route}'); }} }}}}"
            ) if route else ""
            button_cards.append(f"""
                <div className="stat-card" style={{{{cursor: 'pointer'}}}} {on_click}>
                    <div className="stat-value">→</div>
                    <div className="stat-label">{action.label or action.id}</div>
                </div>""")
        cards_jsx = "\n".join(button_cards)
        return f"""import React from 'react';
import {{ useNavigate }} from 'react-router-dom';
import PageHeader from '../components/common/PageHeader';

import styles from './{page_name}Page.module.css';

export default function {page_name}Page() {{
    const navigate = useNavigate();
    return (
        <div className="{page_name.lower()}-page">
            <PageHeader title="{presentation.screen_name}" subtitle="Dashboard overview" />
            <div className="card-grid">
{cards_jsx}
            </div>
        </div>
    );
}}
"""

    def render_detail_page(self, presentation, endpoint, api_name, helper_imports):
        return self.render_list_page(presentation, endpoint, api_name, helper_imports)

    def render_master_detail_page(self, presentation, endpoint, api_name, helper_imports):
        return self.render_list_page(presentation, endpoint, api_name, helper_imports)

    def render_app_shell(self, app_name, pages, report_import, report_route, report_link) -> dict[str, str]:
        imports = "\n".join(p["import"] for p in pages)
        routes = "\n".join(p["routes"] for p in pages)
        nav_links = "".join(p.get("nav_link", "") for p in pages)
        if not nav_links and "nav_link_text" in pages[0]:
            nav_links = "\\n".join(f"""                    <Link to="{{p["nav_path"]}}" style={{{{ color: '#cbd5e1', padding: '0.75rem 1rem', borderRadius: '8px', textDecoration: 'none', display: 'block' }}}}>{{p["nav_link_text"]}}</Link>""" for p in pages if "nav_link_text" in p)

        app_jsx = f"""import React, {{ useState }} from 'react';
import {{ BrowserRouter as Router }} from 'react-router-dom';
import AppLayout from './components/layout/AppLayout';
import AppRouter from './routes/AppRouter';
import ErrorBoundary from './components/common/ErrorBoundary';

export default function App() {{
    return (
        <ErrorBoundary>
            <Router>
                <AppLayout>
                    <AppRouter />
                </AppLayout>
            </Router>
        </ErrorBoundary>
    );
}}
"""

        app_router_jsx = f"""import React, {{ useState }} from 'react';
import {{ Routes, Route }} from 'react-router-dom';
{report_import}{imports}

export default function AppRouter() {{
    return (
        <Routes>
            <Route path="/" element={{<HomePage />}} />
{report_route}{routes}
        </Routes>
    );
}}

function HomePage() {{
    return (
        <div>
            <div className="page-header">
                <h1>Welcome</h1>
                <p>{app_name} — Dashboard</p>
            </div>
            <div className="card-grid">
                <div className="stat-card">
                    <div className="stat-value">✓</div>
                    <div className="stat-label">System Online</div>
                </div>
            </div>
        </div>
    );
}}
"""

        app_layout_jsx = f"""import React from 'react';
import {{ Link }} from 'react-router-dom';

export default function AppLayout({{ children }}) {{
    return (
        <div className="app">
            <aside className="sidebar">
                <div className="sidebar-header">
                    <h1>{app_name}</h1>
                </div>
                <nav className="sidebar-nav">
                    <Link to="/">Dashboard</Link>
{nav_links}
                    {report_link}
                </nav>
            </aside>
            <main className="content">
                {{children}}
            </main>
        </div>
    );
}}
"""
        return {
            "App.jsx": app_jsx,
            "routes/AppRouter.jsx": app_router_jsx,
            "components/layout/AppLayout.jsx": app_layout_jsx,
        }