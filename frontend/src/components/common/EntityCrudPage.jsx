import React, { useCallback, useEffect, useMemo, useState } from 'react';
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
  const wildcardRoute = `${config.route.replace(/\/+$/, '')}/*`;
  return (
    <Routes>
      <Route path={wildcardRoute} element={
        <Routes>
          <Route index element={<EntityList config={config} service={service} />} />
          <Route path="new" element={<EntityForm config={config} service={service} />} />
          <Route path=":id" element={<EntityForm config={config} service={service} />} />
        </Routes>
      } />
    </Routes>
  );
}
