"""Data-workbench pages: one real, routed CRUD page per migrated table.

Access forms are converted by the theme engine.  Many Access files (back-end
``.mdb``/``.mde``/``.accde`` databases, or forms that could not be extracted)
yield no forms at all, which used to leave an empty ``AppRouter``.  This module
guarantees that every migrated table is reachable in the browser and talks to
its real Spring endpoint (``/api/<kebab-table>``) through the generated service
module - list / search / create / edit / delete with loading, error, empty and
validation states.

Everything is derived from the IR (column names, types, sizes, keys); nothing is
application specific.
"""
from __future__ import annotations

import json
import re
from typing import Callable

ROUTE_PREFIX = "/data"

_NUMBER = {"Byte", "Integer", "Integer (Short)", "Long Integer", "BigInt",
           "Single", "Double", "Currency", "Decimal", "Numeric"}
_INTEGER = {"Byte", "Integer", "Integer (Short)", "Long Integer", "BigInt"}
_SKIP = {"Binary", "OLE Object"}


def _field_type(access_type: str) -> str:
    if access_type in _INTEGER:
        return "integer"
    if access_type in _NUMBER:
        return "number"
    if access_type == "Yes/No":
        return "boolean"
    if access_type == "Date/Time":
        return "datetime"
    if access_type == "Long Text":
        return "textarea"
    return "text"


def build_table_specs(app, pk_map: dict[str, str], to_pascal: Callable, to_camel: Callable,
                      to_kebab: Callable) -> list[dict]:
    names = {t.name: t for t in app.tables}
    fk_by_child: dict[str, dict[str, tuple[str, str]]] = {}
    for rel in getattr(app, "relationships", []) or []:
        for i, col in enumerate(rel.child_columns):
            parent_col = rel.parent_columns[i] if i < len(rel.parent_columns) else rel.parent_columns[0]
            fk_by_child.setdefault(rel.child_table, {})[col] = (rel.parent_table, parent_col)

    specs = []
    for table in app.tables:
        if table.role in ("SYSTEM", "INTERNAL"):
            continue
        pk_col = pk_map.get(table.name)
        fks = fk_by_child.get(table.name, {})
        fields = []
        for col in table.columns:
            if col.access_type in _SKIP or getattr(col, "is_ole", False) or getattr(col, "is_attachment", False):
                continue
            is_pk = col.name == pk_col
            fk = fks.get(col.name)
            # The entity exposes an FK column as the parent object, so read it back from there.
            read_from = None
            if fk and fk[0] in names:
                read_from = [to_camel(fk[0]), to_camel(fk[1])]
            generated = bool(is_pk and col.auto_number)
            required = bool(not col.allow_null and not generated
                            and not (getattr(col, "default_value", None) or "").strip())
            fields.append({
                "name": to_camel(col.name),
                "label": col.name,
                "type": _field_type(col.access_type),
                "required": required,
                "maxLength": int(col.size) if col.access_type in ("Short Text", "Text") and (col.size or 0) > 0 else None,
                "readOnly": generated,
                "isKey": is_pk,
                "readFrom": read_from,
            })
        entity = to_pascal(table.name)
        specs.append({
            "entity": entity,
            "title": table.name,
            "route": f"{ROUTE_PREFIX}/{to_kebab(table.name)}",
            "key": to_camel(pk_col) if pk_col else "generatedId",
            "keyEditable": bool(pk_col and not any(c.name == pk_col and c.auto_number for c in table.columns)),
            "fields": fields,
        })
    return specs


def generate_table_pages(specs: list[dict], has_other_pages: bool, app_name: str) -> dict[str, str]:
    """Return {path relative to src/: content}."""
    files: dict[str, str] = {}
    files["components/common/EntityCrudPage.jsx"] = ENTITY_CRUD_PAGE
    files["components/common/EntityCrudPage.css"] = ENTITY_CRUD_CSS
    files["components/common/__tests__/EntityCrudPage.test.jsx"] = ENTITY_CRUD_TEST

    imports, routes = [], []
    for spec in specs:
        e = spec["entity"]
        cfg = json.dumps({k: v for k, v in spec.items() if k != "entity"}, indent=2)
        files[f"pages/tables/{e}TablePage.jsx"] = (
            "import React from 'react';\n"
            "import EntityCrudPage from '../../components/common/EntityCrudPage';\n"
            f"import * as service from '../../services/{e}Service';\n\n"
            f"const config = {cfg};\n\n"
            f"export default function {e}TablePage() {{\n"
            "  return <EntityCrudPage config={config} service={service} />;\n"
            "}\n")
        imports.append(f"import {e}TablePage from '../pages/tables/{e}TablePage';")
        routes.append(f'    <Route key="{e}" path="{spec["route"]}/*" element={{<{e}TablePage />}} />,')

    tables_json = json.dumps([{"title": s["title"], "route": s["route"]} for s in specs], indent=2)
    redirect = ('    <Route key="home" path="/" element={<Navigate to="' + ROUTE_PREFIX + '" replace />} />,\n'
                if not has_other_pages else "")
    files["routes/DataRoutes.jsx"] = (
        "import React from 'react';\n"
        "import { Route, Navigate } from 'react-router-dom';\n"
        "import DataHomePage from '../pages/tables/DataHomePage';\n"
        + "\n".join(imports) + "\n\n"
        "// Spread inside <Routes>: {dataRoutes}\n"
        "export const dataRoutes = [\n"
        f'    <Route key="data-home" path="{ROUTE_PREFIX}" element={{<DataHomePage />}} />,\n'
        + redirect + "\n".join(routes) + "\n];\n\n"
        "export default dataRoutes;\n")
    files["pages/tables/DataHomePage.jsx"] = (
        "import React from 'react';\n"
        "import { Link } from 'react-router-dom';\n\n"
        f"const tables = {tables_json};\n\n"
        "export default function DataHomePage() {\n"
        "  return (\n"
        "    <section aria-labelledby=\"data-home-title\">\n"
        f"      <h1 id=\"data-home-title\">{_js_text(app_name)} - Data</h1>\n"
        "      <p>Browse and maintain the migrated tables.</p>\n"
        "      <ul className=\"data-home-list\">\n"
        "        {tables.map((t) => (\n"
        "          <li key={t.route}><Link to={t.route}>{t.title}</Link></li>\n"
        "        ))}\n"
        "      </ul>\n"
        "    </section>\n"
        "  );\n"
        "}\n")
    return files


def _js_text(value: str) -> str:
    return re.sub(r"[<>{}]", "", str(value))


def patch_router_and_nav(files: dict[str, str], src_dir) -> tuple[bool, bool]:
    """Mount ``dataRoutes`` in whichever generated file holds ``<Routes>`` and add a nav link.

    Returns (routes_mounted, nav_linked).
    """
    import os
    mounted = False
    linked = False
    routes_file = os.path.join(str(src_dir), "routes", "DataRoutes")
    for path in list(files):
        norm = path.replace("\\", "/")
        if "/src/" not in norm and not norm.startswith("src/"):
            continue
        if not norm.endswith((".jsx", ".js")):
            continue
        content = files[path]
        if "</Routes>" in content and not mounted and "dataRoutes" not in content:
            rel = os.path.relpath(routes_file, os.path.dirname(path)).replace("\\", "/")
            if not rel.startswith("."):
                rel = "./" + rel
            content = content.replace("</Routes>", "{dataRoutes}\n</Routes>", 1)
            content = _add_import(content, f"import {{ dataRoutes }} from '{rel}';")
            files[path] = content
            mounted = True
    for path in list(files):
        norm = path.replace("\\", "/")
        if norm.endswith("/layout/AppLayout.jsx") or norm.endswith("/AppShell.jsx"):
            content = files[path]
            if "</nav>" in content and 'href="/data"' not in content and 'to="/data"' not in content:
                files[path] = content.replace("</nav>", '  <a href="/data">Data</a>\n      </nav>', 1)
                linked = True
    return mounted, linked


def _add_import(content: str, line: str) -> str:
    matches = list(re.finditer(r"^import .*?;\s*$", content, re.M))
    if not matches:
        return line + "\n" + content
    end = matches[-1].end()
    return content[:end] + "\n" + line + content[end:]


ENTITY_CRUD_PAGE = r"""import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, Route, Routes, useNavigate, useParams } from 'react-router-dom';
import './EntityCrudPage.css';

const PAGE_SIZE = 15;

function readValue(row, field) {
  if (!row) return '';
  let v = row[field.name];
  if ((v === undefined || v === null) && field.readFrom) {
    const parent = row[field.readFrom[0]];
    v = parent && typeof parent === 'object' ? parent[field.readFrom[1]] : parent;
  }
  return v === undefined || v === null ? '' : v;
}

function display(value, field) {
  if (value === '' || value === null || value === undefined) return '';
  if (field.type === 'boolean') return value ? 'Yes' : 'No';
  if (field.type === 'datetime') return String(value).replace('T', ' ').slice(0, 19);
  return String(value);
}

function toPayload(values, config) {
  const out = {};
  config.fields.forEach((f) => {
    if (f.readOnly) return;
    let v = values[f.name];
    if (v === '' || v === undefined) v = null;
    if (v !== null) {
      if (f.type === 'integer') v = parseInt(v, 10);
      else if (f.type === 'number') v = Number(v);
      else if (f.type === 'datetime' && String(v).length === 16) v = `${v}:00`;
    }
    if (f.type === 'boolean') v = Boolean(values[f.name]);
    out[f.name] = v;
  });
  return out;
}

function validate(values, config) {
  const errors = {};
  config.fields.forEach((f) => {
    if (f.readOnly) return;
    const v = values[f.name];
    const empty = v === '' || v === null || v === undefined;
    if (f.required && f.type !== 'boolean' && empty) errors[f.name] = `${f.label} is required`;
    else if (!empty && f.maxLength && String(v).length > f.maxLength) {
      errors[f.name] = `${f.label} must be at most ${f.maxLength} characters`;
    } else if (!empty && (f.type === 'integer') && !/^-?\d+$/.test(String(v))) {
      errors[f.name] = `${f.label} must be a whole number`;
    } else if (!empty && f.type === 'number' && Number.isNaN(Number(v))) {
      errors[f.name] = `${f.label} must be a number`;
    }
  });
  return errors;
}

function EntityList({ config, service }) {
  const navigate = useNavigate();
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(0);
  const [sort, setSort] = useState({ name: null, dir: 1 });
  const [toDelete, setToDelete] = useState(null);

  const columns = useMemo(() => config.fields.slice(0, 8), [config]);

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await service.getAll();
      setRows(Array.isArray(data) ? data : []);
    } catch (e) {
      setError(e.message || 'Failed to load records');
    } finally {
      setLoading(false);
    }
  }, [service]);

  useEffect(() => { load(); }, [load]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    let out = rows;
    if (q) {
      out = rows.filter((r) => config.fields.some((f) => display(readValue(r, f), f).toLowerCase().includes(q)));
    }
    if (sort.name) {
      const f = config.fields.find((x) => x.name === sort.name);
      out = [...out].sort((a, b) => {
        const av = readValue(a, f); const bv = readValue(b, f);
        if (av === bv) return 0;
        return (av > bv ? 1 : -1) * sort.dir;
      });
    }
    return out;
  }, [rows, search, sort, config]);

  const pages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const current = Math.min(page, pages - 1);
  const visible = filtered.slice(current * PAGE_SIZE, (current + 1) * PAGE_SIZE);

  async function confirmDelete() {
    const row = toDelete;
    setToDelete(null);
    try {
      await service.remove(row[config.key]);
      setMessage('Record deleted');
      await load();
    } catch (e) {
      setError(e.message || 'Delete failed');
    }
  }

  return (
    <section className="ecp" aria-labelledby="ecp-title">
      <header className="ecp-head">
        <h1 id="ecp-title">{config.title}</h1>
        <div>
          <Link to="/data">All tables</Link>{' '}
          <button type="button" onClick={() => navigate(`${config.route}/new`)}>New record</button>
        </div>
      </header>
      {message && <p role="status" className="ecp-ok">{message}</p>}
      {error && <p role="alert" className="ecp-err">{error} <button type="button" onClick={load}>Retry</button></p>}
      <label className="ecp-search">Search
        <input type="search" value={search} onChange={(e) => { setSearch(e.target.value); setPage(0); }} />
      </label>
      {loading ? <p role="status">Loading...</p> : filtered.length === 0 ? (
        <p className="ecp-empty">{rows.length === 0 ? 'No records yet.' : 'No records match the search.'}</p>
      ) : (
        <div className="ecp-scroll">
          <table>
            <thead>
              <tr>
                {columns.map((f) => (
                  <th key={f.name} scope="col">
                    <button type="button" className="ecp-sort"
                      onClick={() => setSort((s) => ({ name: f.name, dir: s.name === f.name ? -s.dir : 1 }))}>
                      {f.label}{sort.name === f.name ? (sort.dir === 1 ? ' ▲' : ' ▼') : ''}
                    </button>
                  </th>
                ))}
                <th scope="col">Actions</th>
              </tr>
            </thead>
            <tbody>
              {visible.map((r, i) => (
                <tr key={`${r[config.key]}-${i}`}>
                  {columns.map((f) => <td key={f.name}>{display(readValue(r, f), f)}</td>)}
                  <td className="ecp-actions">
                    <Link to={`${config.route}/${encodeURIComponent(r[config.key])}`}>Edit</Link>{' '}
                    <button type="button" onClick={() => setToDelete(r)}>Delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <nav className="ecp-pager" aria-label="Pagination">
        <button type="button" disabled={current === 0} onClick={() => setPage(current - 1)}>Previous</button>
        <span>Page {current + 1} of {pages} ({filtered.length} records)</span>
        <button type="button" disabled={current >= pages - 1} onClick={() => setPage(current + 1)}>Next</button>
      </nav>
      {toDelete && (
        <div role="alertdialog" aria-modal="true" aria-labelledby="ecp-del" className="ecp-dialog">
          <div>
            <p id="ecp-del">Delete this record? This cannot be undone.</p>
            <button type="button" autoFocus onClick={confirmDelete}>Delete</button>{' '}
            <button type="button" onClick={() => setToDelete(null)}>Cancel</button>
          </div>
        </div>
      )}
    </section>
  );
}

function EntityForm({ config, service }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const isNew = !id || id === 'new';
  const [values, setValues] = useState({});
  const [errors, setErrors] = useState({});
  const [loading, setLoading] = useState(!isNew);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (isNew) return undefined;
    let alive = true;
    (async () => {
      try {
        const row = await service.getById(decodeURIComponent(id));
        if (!alive) return;
        const v = {};
        config.fields.forEach((f) => { v[f.name] = readValue(row, f); });
        setValues(v);
      } catch (e) {
        if (alive) setError(e.message || 'Failed to load record');
      } finally {
        if (alive) setLoading(false);
      }
    })();
    return () => { alive = false; };
  }, [id, isNew, service, config]);

  async function submit(e) {
    e.preventDefault();
    const found = validate(values, config);
    setErrors(found);
    if (Object.keys(found).length) return;
    setSaving(true);
    setError('');
    try {
      const payload = toPayload(values, config);
      if (isNew) await service.create(payload);
      else await service.update(decodeURIComponent(id), payload);
      navigate(config.route);
    } catch (err) {
      setError(err.message || 'Save failed');
      if (err.errors) setErrors((prev) => ({ ...prev, ...err.errors }));
    } finally {
      setSaving(false);
    }
  }

  if (loading) return <p role="status">Loading...</p>;
  return (
    <section className="ecp" aria-labelledby="ecp-form-title">
      <h1 id="ecp-form-title">{isNew ? 'New' : 'Edit'} {config.title}</h1>
      {error && <p role="alert" className="ecp-err">{error}</p>}
      <form onSubmit={submit} noValidate>
        {config.fields.map((f) => {
          const readOnly = f.readOnly || (f.isKey && !isNew) || (f.isKey && !config.keyEditable && !isNew);
          if (f.readOnly && isNew) return null;
          const inputId = `f-${f.name}`;
          const common = {
            id: inputId,
            disabled: readOnly,
            'aria-invalid': errors[f.name] ? 'true' : undefined,
            'aria-describedby': errors[f.name] ? `${inputId}-err` : undefined,
          };
          const set = (val) => setValues((p) => ({ ...p, [f.name]: val }));
          let control;
          if (f.type === 'boolean') {
            control = <input type="checkbox" {...common} checked={Boolean(values[f.name])} onChange={(e) => set(e.target.checked)} />;
          } else if (f.type === 'textarea') {
            control = <textarea rows={4} {...common} value={values[f.name] ?? ''} onChange={(e) => set(e.target.value)} />;
          } else {
            const type = f.type === 'integer' || f.type === 'number' ? 'number'
              : f.type === 'datetime' ? 'datetime-local' : 'text';
            const val = f.type === 'datetime' ? String(values[f.name] ?? '').slice(0, 16) : (values[f.name] ?? '');
            control = <input type={type} step={f.type === 'number' ? 'any' : undefined} maxLength={f.maxLength || undefined}
              {...common} value={val} onChange={(e) => set(e.target.value)} />;
          }
          return (
            <div className="ecp-field" key={f.name}>
              <label htmlFor={inputId}>{f.label}{f.required ? ' *' : ''}</label>
              {control}
              {errors[f.name] && <span id={`${inputId}-err`} role="alert" className="ecp-err">{errors[f.name]}</span>}
            </div>
          );
        })}
        <div className="ecp-buttons">
          <button type="submit" disabled={saving}>{saving ? 'Saving...' : 'Save'}</button>{' '}
          <button type="button" onClick={() => navigate(config.route)}>Cancel</button>
        </div>
      </form>
    </section>
  );
}

export default function EntityCrudPage({ config, service }) {
  return (
    <Routes>
      <Route index element={<EntityList config={config} service={service} />} />
      <Route path="new" element={<EntityForm config={config} service={service} />} />
      <Route path=":id" element={<EntityForm config={config} service={service} />} />
    </Routes>
  );
}
"""

ENTITY_CRUD_CSS = """.ecp { max-width: 1100px; margin: 0 auto; padding: 1rem; }
.ecp-head { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: .5rem; }
.ecp-scroll { overflow-x: auto; }
.ecp table { border-collapse: collapse; width: 100%; }
.ecp th, .ecp td { border: 1px solid #d0d5dd; padding: .35rem .6rem; text-align: left; }
.ecp-sort { background: none; border: 0; font: inherit; font-weight: 600; cursor: pointer; }
.ecp-search { display: block; margin: .75rem 0; }
.ecp-search input { margin-left: .5rem; }
.ecp-pager { display: flex; gap: 1rem; align-items: center; margin-top: .75rem; }
.ecp-ok { color: #067647; }
.ecp-err { color: #b42318; }
.ecp-empty { padding: 1rem; color: #475467; }
.ecp-field { display: flex; flex-direction: column; gap: .25rem; margin-bottom: .75rem; max-width: 520px; }
.ecp-dialog { position: fixed; inset: 0; background: rgba(0,0,0,.4); display: flex; align-items: center; justify-content: center; }
.ecp-dialog > div { background: #fff; padding: 1.25rem; border-radius: 8px; }
button:focus-visible, a:focus-visible, input:focus-visible, textarea:focus-visible { outline: 2px solid #1d4ed8; outline-offset: 2px; }
@media (max-width: 640px) { .ecp { padding: .5rem; } }
"""

ENTITY_CRUD_TEST = r"""import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import EntityCrudPage from '../EntityCrudPage';

const config = {
  title: 'Widgets',
  route: '/data/widgets',
  key: 'id',
  keyEditable: false,
  fields: [
    { name: 'id', label: 'Id', type: 'integer', required: false, readOnly: true, isKey: true, maxLength: null, readFrom: null },
    { name: 'name', label: 'Name', type: 'text', required: true, readOnly: false, isKey: false, maxLength: 5, readFrom: null },
  ],
};

function renderAt(path, service) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <EntityCrudPage config={config} service={service} />
    </MemoryRouter>,
  );
}

const service = (over = {}) => ({
  getAll: vi.fn().mockResolvedValue([]),
  getById: vi.fn(),
  create: vi.fn().mockResolvedValue({}),
  update: vi.fn(),
  remove: vi.fn(),
  ...over,
});

describe('EntityCrudPage', () => {
  it('lists rows returned by the backend service', async () => {
    renderAt('/data/widgets', service({ getAll: vi.fn().mockResolvedValue([{ id: 1, name: 'Bolt' }]) }));
    expect(await screen.findByText('Bolt')).toBeTruthy();
  });

  it('shows an empty state', async () => {
    renderAt('/data/widgets', service());
    expect(await screen.findByText('No records yet.')).toBeTruthy();
  });

  it('shows the backend error', async () => {
    renderAt('/data/widgets', service({ getAll: vi.fn().mockRejectedValue(new Error('boom')) }));
    expect((await screen.findByRole('alert')).textContent).toContain('boom');
  });

  it('validates required and max-length fields before calling the API', async () => {
    const svc = service();
    renderAt('/data/widgets/new', svc);
    await userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findByText('Name is required')).toBeTruthy();
    expect(svc.create).not.toHaveBeenCalled();
  });

  it('creates a record with the entered values', async () => {
    const svc = service();
    renderAt('/data/widgets/new', svc);
    await userEvent.type(screen.getByLabelText(/Name/), 'Nut');
    await userEvent.click(screen.getByRole('button', { name: 'Save' }));
    await waitFor(() => expect(svc.create).toHaveBeenCalledWith({ name: 'Nut' }));
  });

  it('displays field errors returned by the backend', async () => {
    const err = Object.assign(new Error('Validation failed'), { errors: { name: 'Name is taken' } });
    renderAt('/data/widgets/new', service({ create: vi.fn().mockRejectedValue(err) }));
    await userEvent.type(screen.getByLabelText(/Name/), 'Nut');
    await userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findByText('Name is taken')).toBeTruthy();
  });
});
"""
