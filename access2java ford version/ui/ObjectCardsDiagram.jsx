import React, { useMemo, useState, useCallback, useEffect } from 'react';
import { createPortal } from 'react-dom';
import FormPreview from './FormPreview';
import { Layout, FileText, Settings, Code2, Code, Database, CheckCircle2, MoreHorizontal, ArrowRight, X, Copy, Check } from 'lucide-react';

/**
 * Light 3D card view for Access UI and logic objects.
 * Everything is built dynamically from the extracted .accdb / .accdr
 * discovery data — no object names are hardcoded.
 */

const asObj = (item) => (typeof item === 'string' ? { name: item } : (item || {}));
const clean = (v) => (v === null || v === undefined || v === 'None' ? '' : String(v));
const isTrue = (v) => v === true || v === 'True' || v === 'true';

function controlSummary(controls) {
    const counts = {};
    (Array.isArray(controls) ? controls : []).forEach(c => {
        const t = clean(c?.control_type) || 'Other';
        counts[t] = (counts[t] || 0) + 1;
    });
    return Object.entries(counts).sort((a, b) => b[1] - a[1]);
}

function boundFields(controls) {
    return (Array.isArray(controls) ? controls : [])
        .map(c => clean(c?.control_source))
        .filter(s => s && !s.startsWith('='));
}

function vbaProcedures(source) {
    const out = [];
    const re = /^\s*(?:Public\s+|Private\s+|Friend\s+)?(?:Static\s+)?(Sub|Function|Property\s+(?:Get|Let|Set))\s+([A-Za-z_][\w]*)/gim;
    let m;
    while ((m = re.exec(clean(source)))) out.push(`${m[2]}()`);
    return [...new Set(out)];
}

function macroActions(source) {
    const src = clean(source);
    const names = [...src.matchAll(/MacroName\s*=\s*"([^"]+)"/gi)].map(m => m[1]);
    const actions = [...src.matchAll(/Action\s*=\s*"([^"]+)"/gi)].map(m => m[1]);
    const xmlActions = [...src.matchAll(/<Action\s+Name="([^"]+)"/gi)].map(m => m[1]);
    return { names: [...new Set(names)], actions: [...new Set([...actions, ...xmlActions])] };
}

// Visual identity per object kind (raised 3D icon tiles)
const KIND = {
    form: { label: 'FORM', icon: Layout, color: '#d97706', pillBg: '#fef3c7', pillFg: '#b45309', tile: 'linear-gradient(145deg,#fde68a,#f59e0b)' },
    report: { label: 'REPORT', icon: FileText, color: '#2563eb', pillBg: '#dbeafe', pillFg: '#1d4ed8', tile: 'linear-gradient(145deg,#bfdbfe,#3b82f6)' },
    macro: { label: 'MACRO', icon: Settings, color: '#db2777', pillBg: '#fce7f3', pillFg: '#be185d', tile: 'linear-gradient(145deg,#fbcfe8,#ec4899)' },
    module: { label: 'MODULE', icon: Code2, color: '#2563eb', pillBg: '#dbeafe', pillFg: '#1d4ed8', tile: 'linear-gradient(145deg,#c7d2fe,#4f46e5)' },
};

const STATUS = {
    ready: { label: 'Ready', fg: '#047857', bg: '#d1fae5', border: '#a7f3d0' },
    converted: { label: 'Converted', fg: '#047857', bg: '#d1fae5', border: '#a7f3d0' },
    review: { label: 'Needs Review', fg: '#b45309', bg: '#fef3c7', border: '#fde68a' },
};

/** Derive a readiness status from the extracted metadata only. */
function deriveStatus(kind, o) {
    if (o.status && STATUS[String(o.status).toLowerCase()]) return String(o.status).toLowerCase();
    // Objects recovered from a legacy (Access 95/97, secured, foreign-bitness)
    // binary catalogue are partial by definition: always flag for review.
    if (clean(o.recovered_from)) return 'review';
    if (kind === 'module' && !clean(o.source)) return 'review';
    if (kind === 'form' || kind === 'report') {
        // Forms/reports with VBA code-behind need manual review of event logic.
        return vbaProcedures(o.module_source).length > 0 ? 'review' : 'ready';
    }
    if (kind === 'macro') {
        return macroActions(o.source).actions.length > 0 || isTrue(o.is_autoexec) ? 'converted' : 'ready';
    }
    if (kind === 'module') {
        const src = clean(o.source);
        // Win32 API declarations / external automation are not portable.
        return isTrue(o.uses_external) || /\bDeclare\s+(PtrSafe\s+)?(Function|Sub)\b/i.test(src) || /CreateObject\s*\(/i.test(src)
            ? 'review' : 'ready';
    }
    return 'ready';
}

function buildRows(kind, raw) {
    const o = asObj(raw);
    const rows = [];
    if (clean(o.recovered_from)) {
        rows.push(['Extraction', clean(o.extraction_status) === 'NAME_ONLY'
            ? 'Name only (legacy design could not be read)'
            : 'Recovered from legacy binary (partial — review)']);
    }
    if (kind === 'form' || kind === 'report') {
        const rs = clean(o.record_source);
        rows.push(['Record Source', rs || 'Unbound', { icon: Database, block: true }]);
        if (clean(o.caption)) rows.push(['Caption', clean(o.caption)]);
        const ctrl = controlSummary(o.controls);
        const total = ctrl.reduce((t, [, n]) => t + n, 0);
        if (total) rows.push(['Controls', `${total} (${ctrl.map(([t, n]) => `${n} ${t}`).join(', ')})`]);
        const fields = boundFields(o.controls);
        if (fields.length) rows.push(['Bound Fields', fields.join(', ')]);
        const events = Object.keys(o.events || {});
        if (events.length) rows.push(['Events', events.join(', ')]);
        if (kind === 'report' && Array.isArray(o.groups) && o.groups.length) rows.push(['Groups', String(o.groups.length)]);
        if (isTrue(o.is_subform)) rows.push(['Type', 'Subform']);
        const procs = vbaProcedures(o.module_source);
        if (procs.length) rows.push(['VBA', procs.join(', ')]);
    } else if (kind === 'macro') {
        const { names, actions } = macroActions(o.source);
        rows.push(['Type', isTrue(o.is_autoexec) ? 'AutoExec' : 'Macro']);
        if (names.length) rows.push(['Sub-macros', names.join(', ')]);
        if (actions.length) rows.push(['Actions', actions.join(', '), { icon: FileText }]);
        const rec = Array.isArray(o.recovered_strings) ? [...new Set(o.recovered_strings)] : [];
        if (rec.length) rows.push(['References', rec.join(', ')]);
    } else if (kind === 'module') {
        if (clean(o.module_type)) rows.push(['Type', clean(o.module_type)]);
        if (!clean(o.source)) rows.push(['Source', 'Not captured — module code could not be read']);
        const procs = vbaProcedures(o.source);
        if (procs.length) rows.push(['Procedures', `${procs.length}: ${procs.join(', ')}`]);
        const lines = clean(o.source).split(/\r?\n/).filter(l => l.trim()).length;
        if (lines) rows.push(['Lines', String(lines)]);
    }
    return rows;
}

const truncate = (s, n) => (s.length > n ? `${s.slice(0, n)}…` : s);

// ---------------------------------------------------------------- styles
const CSS = `
.oc3d-section { background: linear-gradient(180deg,#ffffff 0%,#f6f9fe 100%); border: 1px solid #e3eaf5; border-radius: 22px;
  box-shadow: 0 1px 0 #ffffff inset, 0 18px 40px -22px rgba(30,64,175,.25), 0 4px 12px -6px rgba(15,23,42,.06); padding: 1.4rem 1.5rem 1.5rem; }
.oc3d-tile { border-radius: 14px; display:flex; align-items:center; justify-content:center; color:#fff;
  box-shadow: inset 0 1px 0 rgba(255,255,255,.55), inset 0 -3px 6px rgba(0,0,0,.12), 0 8px 16px -6px rgba(37,99,235,.45); }
.oc3d-card { position:relative; background: linear-gradient(180deg,#ffffff 0%,#fbfdff 100%); border:1px solid #e6edf7; border-radius:16px;
  box-shadow: 0 1px 0 #fff inset, 0 10px 24px -14px rgba(30,64,175,.28), 0 2px 6px -2px rgba(15,23,42,.06);
  transition: transform .2s ease, box-shadow .2s ease, border-color .2s ease; display:flex; flex-direction:column; padding: 1rem 1rem .9rem; }
.oc3d-card:hover { transform: translateY(-4px); border-color:#93c5fd;
  box-shadow: 0 1px 0 #fff inset, 0 22px 36px -18px rgba(37,99,235,.45), 0 0 0 3px rgba(147,197,253,.25); }
.oc3d-card.is-active { border-color:#60a5fa; box-shadow: 0 0 0 3px rgba(96,165,250,.25), 0 22px 36px -18px rgba(37,99,235,.45); }
.oc3d-icon { width:38px; height:38px; border-radius:11px; display:flex; align-items:center; justify-content:center;
  background: linear-gradient(145deg,#ffffff,#f1f5fb); box-shadow: inset 0 1px 0 #fff, 0 4px 10px -4px rgba(15,23,42,.18); }
.oc3d-btn { flex:1; display:flex; align-items:center; justify-content:center; gap:6px; font-weight:700; font-size:.78rem; color:#1d4ed8;
  background: linear-gradient(180deg,#eff6ff,#dbeafe); border:1px solid #bfdbfe; border-radius:10px; padding:.5rem .75rem; cursor:pointer;
  box-shadow: inset 0 1px 0 #fff, 0 3px 6px -3px rgba(37,99,235,.35); transition: transform .15s ease, box-shadow .15s ease; }
.oc3d-btn:hover { transform: translateY(-1px); box-shadow: inset 0 1px 0 #fff, 0 6px 12px -4px rgba(37,99,235,.45); }
.oc3d-ghost { width:38px; display:flex; align-items:center; justify-content:center; color:#475569; background: linear-gradient(180deg,#fff,#f1f5f9);
  border:1px solid #e2e8f0; border-radius:10px; cursor:pointer; box-shadow: inset 0 1px 0 #fff, 0 3px 6px -3px rgba(15,23,42,.18); }
.oc3d-ghost:hover { color:#1d4ed8; border-color:#bfdbfe; }
.oc3d-btn:focus-visible, .oc3d-ghost:focus-visible, .oc3d-chip:focus-visible { outline:2px solid #3b82f6; outline-offset:2px; }
.oc3d-chip { font-size:.72rem; font-weight:700; padding:5px 12px; border-radius:999px; cursor:pointer; border:1px solid #e2e8f0; color:#475569;
  background: linear-gradient(180deg,#fff,#f8fafc); box-shadow: 0 2px 4px -2px rgba(15,23,42,.12); }
.oc3d-chip.on { color:#fff; border-color:#2563eb; background: linear-gradient(180deg,#3b82f6,#2563eb); box-shadow: 0 6px 12px -6px rgba(37,99,235,.6); }
.oc3d-grid { display:grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 1rem; max-height: 620px; overflow-y:auto; padding: .5rem .35rem .75rem; }
.oc3d-grid::-webkit-scrollbar { width:8px } .oc3d-grid::-webkit-scrollbar-thumb { background:#cbd5e1; border-radius:8px }
.oc3d-menu { position:absolute; right:12px; bottom:52px; z-index:5; background:#fff; border:1px solid #e2e8f0; border-radius:10px; padding:4px;
  box-shadow: 0 16px 30px -12px rgba(15,23,42,.3); min-width:150px; }
.oc3d-menu button { width:100%; display:flex; align-items:center; gap:8px; background:none; border:none; padding:7px 10px; font-size:.75rem; color:#334155; border-radius:7px; cursor:pointer; text-align:left; }
.oc3d-menu button:hover { background:#eff6ff; color:#1d4ed8; }
.oc3d-backdrop { position:fixed; inset:0; width:100vw; height:100vh; background: rgba(15,23,42,.45); backdrop-filter: blur(4px); z-index:10000; display:flex; align-items:center; justify-content:center; padding:2vh 2vw; box-sizing:border-box; }
.oc3d-modal { background: linear-gradient(180deg,#ffffff,#f8fbff); border-radius:20px; width:min(1100px,94vw); height:min(860px,90vh); display:flex; flex-direction:column; overflow:hidden; border:1px solid #e3eaf5;
  box-shadow: 0 40px 80px -30px rgba(15,23,42,.55); animation: oc3dPop .18s ease-out; }
@keyframes oc3dPop { from { opacity:0; transform: scale(.96) } to { opacity:1; transform: scale(1) } }
`;

// ---------------------------------------------------------------- details modal
function DetailsModal({ kind, item, status, onClose }) {
    const k = KIND[kind];
    const Icon = k.icon;
    const o = asObj(item);
    const rows = buildRows(kind, item);
    const st = STATUS[status];
    const code = kind === 'module' ? clean(o.source) : (kind === 'macro' ? clean(o.source) : clean(o.module_source));
    useEffect(() => {
        const onKey = (e) => { if (e.key === 'Escape') onClose(); };
        const prev = document.body.style.overflow;
        document.body.style.overflow = 'hidden';
        window.addEventListener('keydown', onKey);
        return () => { document.body.style.overflow = prev; window.removeEventListener('keydown', onKey); };
    }, [onClose]);
    return createPortal(
        <div className="oc3d-backdrop" role="presentation" onClick={onClose}>
            <style>{CSS}</style>
            <div className="oc3d-modal" role="dialog" aria-modal="true" aria-label={`${o.name} details`} onClick={(e) => e.stopPropagation()}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '1.1rem 1.25rem', borderBottom: '1px solid #eef2f7' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 12, minWidth: 0 }}>
                        <div className="oc3d-tile" style={{ width: 42, height: 42, background: k.tile }}><Icon size={20} /></div>
                        <div style={{ minWidth: 0 }}>
                            <div style={{ fontWeight: 800, fontSize: '1.05rem', color: '#0f172a', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{o.name || 'Unnamed'}</div>
                            <div style={{ display: 'flex', gap: 6, marginTop: 4 }}>
                                <span style={{ fontSize: '.65rem', fontWeight: 800, padding: '2px 8px', borderRadius: 6, background: k.pillBg, color: k.pillFg }}>{k.label}</span>
                                <span style={{ fontSize: '.65rem', fontWeight: 700, padding: '2px 8px', borderRadius: 999, background: st.bg, color: st.fg, border: `1px solid ${st.border}` }}>{st.label}</span>
                            </div>
                        </div>
                    </div>
                    <button type="button" className="oc3d-ghost" style={{ height: 34 }} onClick={onClose} aria-label="Close details"><X size={16} /></button>
                </div>
                <div style={{ padding: '1rem 1.5rem 1.5rem', flex: 1, minHeight: 0, display: 'flex', flexDirection: 'column', overflow: 'auto' }}>
                    {rows.length === 0 && <div style={{ fontSize: '.8rem', color: '#94a3b8', fontStyle: 'italic' }}>No details extracted</div>}
                    {rows.map(([label, value]) => (
                        <div key={label} style={{ display: 'grid', gridTemplateColumns: '130px 1fr', gap: 12, padding: '.55rem 0', borderBottom: '1px solid #f1f5f9', fontSize: '.8rem' }}>
                            <span style={{ color: '#64748b', fontWeight: 600 }}>{label}</span>
                            <span style={{ color: '#0f172a', wordBreak: 'break-word' }}>{value}</span>
                        </div>
                    ))}
                    {(kind === 'form' || kind === 'report') && (
                        <div style={{ marginTop: '1rem' }}>
                            <div style={{ fontSize: '.75rem', fontWeight: 700, color: '#475569', marginBottom: 6 }}>{kind === 'form' ? 'Form' : 'Report'} Preview</div>
                            <FormPreview item={o} kind={kind} />
                        </div>
                    )}
                    {code && (
                        <div style={{ marginTop: '1rem', flex: 1, minHeight: 240, display: 'flex', flexDirection: 'column' }}>
                            <div style={{ fontSize: '.75rem', fontWeight: 700, color: '#475569', marginBottom: 6 }}>Source</div>
                            <pre style={{ margin: 0, flex: 1, minHeight: 0, overflow: 'auto', background: '#0f172a', color: '#e2e8f0', fontSize: '.8rem', lineHeight: 1.55, padding: '1rem 1.1rem', borderRadius: 12, boxShadow: 'inset 0 2px 8px rgba(0,0,0,.35)' }}>{code}</pre>
                        </div>
                    )}
                </div>
            </div>
        </div>,
        document.body
    );
}

// ---------------------------------------------------------------- card
function ObjectCard({ kind, item, status, onOpen, active }) {
    const k = KIND[kind];
    const Icon = k.icon;
    const o = asObj(item);
    const rows = buildRows(kind, item).slice(0, 3);
    const st = STATUS[status];
    const [menu, setMenu] = useState(false);
    const [copied, setCopied] = useState(false);

    const copyName = useCallback(() => {
        navigator.clipboard?.writeText(o.name || '').then(() => {
            setCopied(true);
            setTimeout(() => { setCopied(false); setMenu(false); }, 900);
        }).catch(() => setMenu(false));
    }, [o.name]);

    return (
        <div className={`oc3d-card${active ? ' is-active' : ''}`} onMouseLeave={() => setMenu(false)}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div className="oc3d-icon"><Icon size={22} color={k.color} strokeWidth={2.2} /></div>
                <span style={{ fontSize: '.68rem', fontWeight: 700, padding: '3px 10px', borderRadius: 999, background: st.bg, color: st.fg, border: `1px solid ${st.border}`, boxShadow: 'inset 0 1px 0 rgba(255,255,255,.7)' }}>{st.label}</span>
            </div>

            <div title={o.name} style={{ marginTop: '.75rem', fontWeight: 800, fontSize: '.98rem', color: '#0f172a', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{o.name || 'Unnamed'}</div>
            <span style={{ alignSelf: 'flex-start', marginTop: 6, fontSize: '.64rem', fontWeight: 800, letterSpacing: '.03em', padding: '2px 8px', borderRadius: 6, background: k.pillBg, color: k.pillFg }}>{k.label}</span>

            <div style={{ marginTop: '.7rem', paddingTop: '.6rem', borderTop: '1px solid #eef2f7', flex: 1, fontSize: '.74rem' }}>
                {rows.length === 0 && <div style={{ color: '#94a3b8', fontStyle: 'italic' }}>No details extracted</div>}
                {rows.map(([label, value, opts = {}]) => {
                    const RowIcon = opts.icon;
                    if (opts.block) {
                        return (
                            <div key={label} style={{ marginBottom: 6 }}>
                                <div style={{ display: 'flex', alignItems: 'center', gap: 6, color: '#334155', fontWeight: 600 }}>
                                    {RowIcon && <RowIcon size={13} color="#64748b" />}{label}
                                </div>
                                <div title={value} style={{ color: '#334155', marginTop: 2, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{value}</div>
                            </div>
                        );
                    }
                    return (
                        <div key={label} style={{ display: 'grid', gridTemplateColumns: '78px 1fr', gap: 8, padding: '2px 0' }}>
                            <span style={{ color: '#334155', fontWeight: 600 }}>{label}</span>
                            <span title={value} style={{ color: '#334155', display: 'flex', gap: 4, minWidth: 0 }}>
                                {RowIcon && <RowIcon size={12} color="#64748b" style={{ flexShrink: 0, marginTop: 2 }} />}
                                <span style={{ display: '-webkit-box', WebkitLineClamp: 3, WebkitBoxOrient: 'vertical', overflow: 'hidden', wordBreak: 'break-word' }}>{truncate(value, 120)}</span>
                            </span>
                        </div>
                    );
                })}
            </div>

            <div style={{ display: 'flex', gap: 8, marginTop: '.75rem' }}>
                <button type="button" className="oc3d-btn" onClick={onOpen}>View Details <ArrowRight size={14} /></button>
                <button type="button" className="oc3d-ghost" onClick={() => setMenu((m) => !m)} aria-label={`More actions for ${o.name}`} aria-expanded={menu}><MoreHorizontal size={16} /></button>
            </div>

            {menu && (
                <div className="oc3d-menu" role="menu">
                    <button type="button" role="menuitem" onClick={copyName}>{copied ? <Check size={13} /> : <Copy size={13} />}{copied ? 'Copied' : 'Copy name'}</button>
                    <button type="button" role="menuitem" onClick={() => { setMenu(false); onOpen(); }}><ArrowRight size={13} />Open details</button>
                </div>
            )}
        </div>
    );
}

// ---------------------------------------------------------------- section
export default function ObjectCardsDiagram({ title, subtitle, groups }) {
    const available = useMemo(() => groups.filter(g => g.items && g.items.length > 0), [groups]);
    const [filter, setFilter] = useState('all');
    const [selected, setSelected] = useState(null);

    const entries = useMemo(() => available.flatMap(g => g.items.map((item, i) => ({
        id: `${g.kind}-${asObj(item).name || i}-${i}`,
        kind: g.kind,
        item,
        status: deriveStatus(g.kind, asObj(item)),
    }))), [available]);

    if (available.length === 0) return null;

    const shown = filter === 'all' ? entries : entries.filter(e => e.kind === filter);
    const total = entries.length;
    const readyCount = entries.filter(e => e.status !== 'review').length;
    const isFrontend = available.every(g => g.kind === 'form' || g.kind === 'report');
    const HeaderIcon = isFrontend ? Layout : Code;
    const countLabel = available.length === 1
        ? `${total} ${available[0].label}`
        : `${total} Objects`;
    const sel = selected && entries.find(e => e.id === selected);

    return (
        <div className="oc3d-section">
            <style>{CSS}</style>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '1rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.9rem' }}>
                    <div className="oc3d-tile" style={{ width: 46, height: 46, background: isFrontend ? 'linear-gradient(145deg,#bfdbfe,#2563eb)' : 'linear-gradient(145deg,#93c5fd,#1d4ed8)' }}>
                        <HeaderIcon size={22} />
                    </div>
                    <div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '.6rem' }}>
                            <h3 style={{ fontSize: '1.1rem', fontWeight: 800, color: '#0f172a', margin: 0 }}>{title}</h3>
                            <span style={{ fontSize: '.7rem', fontWeight: 700, color: '#475569', background: 'linear-gradient(180deg,#f8fafc,#eef2f7)', border: '1px solid #e2e8f0', padding: '3px 10px', borderRadius: 999 }}>{countLabel}</span>
                        </div>
                        <p style={{ fontSize: '0.78rem', color: '#64748b', margin: '0.25rem 0 0' }}>{subtitle}</p>
                    </div>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
                    {available.length > 1 && (
                        <div style={{ display: 'flex', gap: '0.35rem', flexWrap: 'wrap' }}>
                            {[{ kind: 'all', label: 'All', count: total }, ...available.map(g => ({ kind: g.kind, label: g.label, count: g.items.length }))].map(b => (
                                <button key={b.kind} type="button" className={`oc3d-chip${filter === b.kind ? ' on' : ''}`} onClick={() => setFilter(b.kind)}>{b.label} ({b.count})</button>
                            ))}
                        </div>
                    )}
                    <span style={{ display: 'flex', alignItems: 'center', gap: 6, fontWeight: 800, fontSize: '.85rem', color: readyCount === total ? '#047857' : '#b45309' }}>
                        <CheckCircle2 size={18} /> {readyCount}/{total} ready
                    </span>
                </div>
            </div>

            <div className="oc3d-grid">
                {shown.map(e => (
                    <ObjectCard key={e.id} kind={e.kind} item={e.item} status={e.status} active={selected === e.id} onOpen={() => setSelected(e.id)} />
                ))}
            </div>

            {sel && <DetailsModal kind={sel.kind} item={sel.item} status={sel.status} onClose={() => setSelected(null)} />}
        </div>
    );
}
