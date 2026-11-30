import React, { useMemo } from 'react';
import { Layout } from 'lucide-react';

/**
 * Renders a wireframe "image" of an Access form/report from the extracted
 * control geometry (left/top/width/height in twips, per section).
 * Sections: 1 = header, 0 = detail, 2 = footer (others appended after).
 */
const SECTION_ORDER = [1, 3, 0, 4, 2];
const SECTION_NAME = { 0: 'Detail', 1: 'Form Header', 2: 'Form Footer', 3: 'Page Header', 4: 'Page Footer' };
const SECTION_GAP = 120;
const PAD = 120;

const num = (v) => (Number.isFinite(Number(v)) ? Number(v) : 0);
const txt = (v) => (v === null || v === undefined || v === 'None' ? '' : String(v));

/** Access stores colours as BGR integers. */
function accessColor(v, fallback) {
    const n = Number(v);
    if (!Number.isFinite(n) || n < 0 || n > 0xffffff) return fallback;
    const r = n & 0xff, g = (n >> 8) & 0xff, b = (n >> 16) & 0xff;
    return `rgb(${r},${g},${b})`;
}

function useLayout(controls) {
    return useMemo(() => {
        const list = (Array.isArray(controls) ? controls : []).filter(
            (c) => c && num(c.width) > 0 && num(c.height) > 0,
        );
        if (!list.length) return null;
        const bySection = new Map();
        list.forEach((c) => {
            const s = Number.isFinite(Number(c.section)) ? Number(c.section) : 0;
            if (!bySection.has(s)) bySection.set(s, []);
            bySection.get(s).push(c);
        });
        const order = [...SECTION_ORDER.filter((s) => bySection.has(s)), ...[...bySection.keys()].filter((s) => !SECTION_ORDER.includes(s))];
        let y = PAD;
        let width = 0;
        const sections = order.map((s) => {
            const items = bySection.get(s);
            const minTop = Math.min(...items.map((c) => num(c.top)));
            const h = Math.max(...items.map((c) => num(c.top) + num(c.height))) - Math.min(0, minTop);
            width = Math.max(width, ...items.map((c) => num(c.left) + num(c.width)));
            const sec = { id: s, name: SECTION_NAME[s] || `Section ${s}`, y, h: h + PAD, items };
            y += h + PAD + SECTION_GAP;
            return sec;
        });
        return { sections, width: width + PAD * 2, height: y };
    }, [controls]);
}

function Control({ c, oy }) {
    const x = num(c.left) + PAD;
    const y = num(c.top) + oy;
    const w = num(c.width);
    const h = num(c.height);
    const type = txt(c.control_type).toLowerCase();
    const label = txt(c.caption) || txt(c.control_source) || txt(c.name);
    const fs = Math.max(90, Math.min(h * 0.55, 220));
    const fg = accessColor(c.fore_color, '#0f172a');
    const opacity = c.visible === false ? 0.35 : 1;
    const clip = `clip-${txt(c.name).replace(/\W/g, '_')}-${x}-${y}`;
    const textEl = (t, color = fg, anchor = 'start', tx = x + 50) => (
        <text x={tx} y={y + h / 2} dominantBaseline="central" textAnchor={anchor} fontSize={fs} fill={color} clipPath={`url(#${clip})`} fontFamily="Segoe UI, Arial, sans-serif">{t}</text>
    );

    let body;
    if (type.includes('label')) {
        body = textEl(label, fg);
    } else if (type.includes('button') || type.includes('toggle')) {
        body = (<>
            <rect x={x} y={y} width={w} height={h} rx={60} fill="url(#fp-btn)" stroke="#1d4ed8" strokeWidth={14} />
            {textEl(label, '#ffffff', 'middle', x + w / 2)}
        </>);
    } else if (type.includes('check') || type.includes('option')) {
        const s = Math.min(w, h, 240);
        body = <rect x={x} y={y + (h - s) / 2} width={s} height={s} rx={type.includes('option') ? s / 2 : 30} fill="#fff" stroke="#64748b" strokeWidth={16} />;
    } else if (type.includes('subform') || type.includes('subreport')) {
        body = (<>
            <rect x={x} y={y} width={w} height={h} rx={40} fill="#eff6ff" stroke="#3b82f6" strokeDasharray="80 50" strokeWidth={16} />
            {textEl(`⧉ ${txt(c.name)}`, '#1d4ed8', 'middle', x + w / 2)}
        </>);
    } else if (type.includes('image') || type.includes('object')) {
        body = (<>
            <rect x={x} y={y} width={w} height={h} fill="#e2e8f0" stroke="#94a3b8" strokeWidth={12} />
            <line x1={x} y1={y} x2={x + w} y2={y + h} stroke="#94a3b8" strokeWidth={10} />
            <line x1={x + w} y1={y} x2={x} y2={y + h} stroke="#94a3b8" strokeWidth={10} />
        </>);
    } else if (type.includes('line')) {
        body = <line x1={x} y1={y} x2={x + w} y2={y + h} stroke="#475569" strokeWidth={14} />;
    } else if (type.includes('rect') || type.includes('box') && !type.includes('text') && !type.includes('list') && !type.includes('combo')) {
        body = <rect x={x} y={y} width={w} height={h} fill="none" stroke="#94a3b8" strokeWidth={14} rx={30} />;
    } else if (type.includes('tab')) {
        body = (<>
            <rect x={x} y={y} width={w} height={h} fill="#f8fafc" stroke="#94a3b8" strokeWidth={14} rx={30} />
            <rect x={x} y={y} width={Math.min(w, 1400)} height={Math.min(h, 300)} fill="#e0e7ff" stroke="#94a3b8" strokeWidth={10} />
        </>);
    } else {
        // TextBox, ComboBox, ListBox and anything else: input-like box
        const isCombo = type.includes('combo');
        body = (<>
            <rect x={x} y={y} width={w} height={h} rx={40} fill={accessColor(c.back_color, '#ffffff')} stroke="#94a3b8" strokeWidth={14} />
            {textEl(txt(c.control_source) || txt(c.name), '#64748b')}
            {isCombo && <text x={x + w - 60} y={y + h / 2} dominantBaseline="central" textAnchor="end" fontSize={fs} fill="#475569">▾</text>}
        </>);
    }

    return (
        <g opacity={opacity}>
            <defs><clipPath id={clip}><rect x={x} y={y} width={w} height={h} /></clipPath></defs>
            <title>{`${txt(c.name)} (${txt(c.control_type) || 'Control'})${c.control_source ? ` → ${c.control_source}` : ''}`}</title>
            {body}
        </g>
    );
}

/**
 * Auto-layout for controls with no geometry (Access 95/97 .mdb, recovered
 * designs, older extractions): labelled rows in the detail section, buttons
 * in the footer, caption in the header. Mirrors legacy_catalog.synthesize_layout.
 */
const FIELD_TYPES = /text|combo|list|check|option|toggle|frame|group|object/i;
function autoLayout(controls, caption) {
    const out = [];
    let y = 90;
    let bx = 120;
    let by = 90;
    const W = 1800 + 90 + 3600;
    controls.forEach((c) => {
        if (num(c.width) > 0 && num(c.height) > 0) { out.push(c); return; }
        const t = txt(c.control_type);
        if (/label/i.test(t) && !c.caption) return;
        if (/^unknown$/i.test(t) && !c.control_source && !c.caption && !Object.keys(c.events || {}).length) return;
        if (/button/i.test(t)) {
            const bw = Math.max(1200, 110 * txt(c.caption || c.name).length);
            if (bx > 120 && bx + bw > W + 120) { bx = 120; by += 480; }
            out.push({ ...c, left: bx, top: by, width: bw, height: 390, section: 2 });
            bx += bw + 90;
            return;
        }
        if (/subform|tab|list/i.test(t)) {
            const h = /list/i.test(t) ? 1320 : 1980;
            out.push({ ...c, left: 120, top: y, width: W, height: h, section: 0 });
            y += h + 90;
            return;
        }
        if (FIELD_TYPES.test(t) || /unknown/i.test(t)) {
            out.push({ name: `${c.name}_Label`, control_type: 'Label', caption: c.name, left: 120, top: y, width: 1800, height: 330, section: 0 });
            const fw = /check|option$/i.test(t) ? 330 : 3600;
            const fh = /group|frame/i.test(t) ? 990 : 330;
            out.push({ ...c, left: 120 + 1800 + 90, top: y, width: fw, height: fh, section: 0 });
            y += fh + 90;
            return;
        }
        out.push({ ...c, left: 120, top: y, width: W, height: 330, section: 0 });
        y += 420;
    });
    if (caption && !out.some((c) => c.name === 'FormCaption')) {
        out.push({ name: 'FormCaption', control_type: 'Label', caption, left: 120, top: 90, width: W, height: 390, section: 1 });
    }
    return out;
}

export default function FormPreview({ item, kind = 'form' }) {
    const caption = txt(item?.caption) || txt(item?.name) || 'Form';
    const controls = useMemo(() => {
        const base = [...(item?.controls || []), ...(item?.layout_extras || [])];
        const hasGeometry = base.some((c) => c && num(c.width) > 0 && num(c.height) > 0);
        const missing = base.some((c) => c && !(num(c.width) > 0 && num(c.height) > 0) && !c.layout_skipped);
        return hasGeometry && !missing ? base : autoLayout(base.filter(Boolean), caption);
    }, [item, caption]);
    const synthesized = Boolean(item?.layout_synthesized)
        || (item?.controls || []).some((c) => c && !(num(c.width) > 0 && num(c.height) > 0) && !c.layout_skipped);
    const layout = useLayout(controls);

    return (
        <div style={{ border: '1px solid #e3eaf5', borderRadius: 14, overflow: 'hidden', background: '#fff', boxShadow: 'inset 0 1px 0 #fff, 0 14px 28px -18px rgba(30,64,175,.35)' }}>
            {/* Window chrome */}
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '8px 12px', background: 'linear-gradient(180deg,#f1f5f9,#e2e8f0)', borderBottom: '1px solid #cbd5e1' }}>
                <Layout size={14} color="#475569" />
                <span style={{ fontSize: '.78rem', fontWeight: 700, color: '#334155', flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{caption}</span>
                <span style={{ display: 'flex', gap: 6 }}>
                    {['#fbbf24', '#34d399', '#f87171'].map((c) => <span key={c} style={{ width: 10, height: 10, borderRadius: 999, background: c }} />)}
                </span>
            </div>
            {layout ? (
                <div style={{ background: '#f8fafc', padding: 10, maxHeight: '48vh', overflow: 'auto' }}>
                    <svg
                        viewBox={`0 0 ${layout.width} ${layout.height}`}
                        style={{ width: '100%', height: 'auto', display: 'block', minWidth: 480 }}
                        role="img"
                        aria-label={`${kind} layout preview of ${caption}`}
                    >
                        <defs>
                            <linearGradient id="fp-btn" x1="0" y1="0" x2="0" y2="1">
                                <stop offset="0%" stopColor="#60a5fa" />
                                <stop offset="100%" stopColor="#2563eb" />
                            </linearGradient>
                        </defs>
                        {layout.sections.map((s) => (
                            <g key={s.id}>
                                <rect x={0} y={s.y - PAD / 2} width={layout.width} height={s.h} fill={s.id === 0 ? '#ffffff' : '#eef2ff'} stroke="#e2e8f0" strokeWidth={10} />
                                {layout.sections.length > 1 && (
                                    <text x={layout.width - 40} y={s.y - PAD / 2 + 130} textAnchor="end" fontSize={110} fill="#94a3b8" fontFamily="Segoe UI, Arial, sans-serif">{s.name}</text>
                                )}
                                {s.items.map((c, i) => <Control key={`${c.name}-${i}`} c={c} oy={s.y} />)}
                            </g>
                        ))}
                    </svg>
                    {synthesized && (
                        <div style={{ fontSize: '.7rem', color: '#92400e', background: '#fffbeb', border: '1px solid #fde68a', borderRadius: 8, padding: '6px 10px', marginTop: 8 }}>
                            Auto-arranged layout: the source design stores no readable control positions
                            (e.g. Access 95/97 .mdb). Controls, captions and bindings are real; placement is approximate.
                        </div>
                    )}
                </div>
            ) : (
                <div style={{ padding: '2.5rem 1rem', textAlign: 'center', color: '#94a3b8', fontSize: '.8rem', background: 'repeating-linear-gradient(45deg,#f8fafc,#f8fafc 10px,#f1f5f9 10px,#f1f5f9 20px)' }}>
                    No controls were found for this {kind}.
                    <div style={{ fontSize: '.72rem', marginTop: 4 }}>
                        The source design contains no recoverable controls; see the Source section for its code.
                    </div>
                </div>
            )}
        </div>
    );
}
