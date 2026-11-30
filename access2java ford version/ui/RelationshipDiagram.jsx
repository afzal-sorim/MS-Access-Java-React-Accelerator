import React, { useMemo, useState, useCallback } from 'react';
import { Key, Link, Table2, MoreHorizontal, ZoomIn, ZoomOut, Maximize2, Layers } from 'lucide-react';

/*
 * Dynamic ER diagram for the Discovery step.
 *
 * Everything is derived from the discovered schema (`data.tables`,
 * `data.relationships`) — no table/column names are hardcoded:
 *   - tables are laid out in levels: parents above their children, connected
 *     tables grouped by component, unrelated tables in a trailing grid;
 *   - relationship lines are routed between actual card edges with
 *     cardinality labels (1 / ∞, or 1 / 1 for one-to-one relations);
 *   - PK / FK markers come from column metadata and relationship columns.
 */

// ---------------------------------------------------------------- layout constants
const CARD_W = 250;
const H_GAP = 90;
const V_GAP = 110;
const PAD = 40;
const MAX_COLS = 4;
const HEADER_H = 78;
const ROW_H = 24;
const FOOTER_H = 34;
const BODY_PAD = 8;
const COLLAPSED_ROWS = 7;

const COLORS = {
    canvas: '#f3f7fd',
    grid: 'rgba(100,116,139,0.18)',
    cardBg: 'linear-gradient(180deg, #ffffff 0%, #f7faff 100%)',
    cardBorder: '#c7d8f5',
    cardGlow: 'inset 0 1px 0 #ffffff, 0 14px 28px -16px rgba(30,64,175,0.35), 0 3px 8px -3px rgba(15,23,42,0.08)',
    cardGlowActive: 'inset 0 1px 0 #ffffff, 0 0 0 3px rgba(96,165,250,0.30), 0 24px 40px -18px rgba(37,99,235,0.55)',
    edge: '#3b82f6',
    text: '#0f172a',
    muted: '#64748b',
    pk: '#d97706',
    fk: '#2563eb',
};

const ACCESS_TYPE_LABELS = {
    text: 'Short Text',
    memo: 'Long Text',
    'long integer': 'Number',
    integer: 'Number',
    byte: 'Number',
    single: 'Number',
    double: 'Number',
    'yes/no': 'Yes/No',
    boolean: 'Yes/No',
    'date/time': 'Date/Time',
    datetime: 'Date/Time',
};

const normalizeName = (name) => String(name || '').replace(/[\[\]`"]+/g, '').trim().toLowerCase();

const typeLabel = (col) => {
    const raw = col.access_type || col.type || col.pg_type || '';
    return ACCESS_TYPE_LABELS[String(raw).toLowerCase()] || raw || 'Text';
};

const complexityOf = (colCount, relCount) => {
    if (colCount > 15 || relCount > 5) return { label: 'Complex Table', color: '#b91c1c', bg: '#fee2e2', border: '#fecaca' };
    if (colCount > 8 || relCount > 2) return { label: 'Medium Detail', color: '#b45309', bg: '#fef3c7', border: '#fde68a' };
    return { label: 'Standard Table', color: '#047857', bg: '#d1fae5', border: '#a7f3d0' };
};

// ---------------------------------------------------------------- schema normalisation
function useSchema(data) {
    return useMemo(() => {
        const { tables = {}, relationships = [] } = data || {};
        let raw = [];
        if (Array.isArray(tables?.items)) raw = tables.items;
        else if (Array.isArray(tables)) raw = tables;

        const tableMap = new Map();
        raw.forEach((t) => {
            const key = normalizeName(t?.name);
            if (key && !tableMap.has(key)) tableMap.set(key, t);
        });

        // Deduplicate relationships and drop those referencing unknown tables.
        const seen = new Set();
        const rels = [];
        (relationships || []).forEach((r) => {
            const parent = normalizeName(r?.parent_table);
            const child = normalizeName(r?.child_table);
            if (!tableMap.has(parent) || !tableMap.has(child) || parent === child) return;
            const sig = `${parent}|${child}|${(r.parent_columns || []).join(',')}|${(r.child_columns || []).join(',')}`;
            if (seen.has(sig)) return;
            seen.add(sig);
            rels.push({ ...r, parent, child });
        });

        const fkCols = new Map();
        rels.forEach((r) => {
            const set = fkCols.get(r.child) || new Set();
            (r.child_columns || []).forEach((c) => set.add(normalizeName(c)));
            fkCols.set(r.child, set);
        });

        const relCount = new Map();
        rels.forEach((r) => {
            relCount.set(r.parent, (relCount.get(r.parent) || 0) + 1);
            relCount.set(r.child, (relCount.get(r.child) || 0) + 1);
        });

        const nodes = [...tableMap.entries()].map(([key, t]) => {
            const fks = fkCols.get(key) || new Set();
            const columns = (t.columns || []).map((c) => ({
                name: c.name,
                type: typeLabel(c),
                isPk: Boolean(c.is_pk || c.primary_key),
                isFk: Boolean(c.is_fk || fks.has(normalizeName(c.name))),
            }));
            // Primary key columns first, original order otherwise.
            columns.sort((a, b) => Number(b.isPk) - Number(a.isPk));
            return {
                key,
                name: t.name,
                columns,
                relCount: relCount.get(key) || 0,
                complexity: complexityOf(columns.length, relCount.get(key) || 0),
            };
        });

        return { nodes, rels };
    }, [data]);
}

// ---------------------------------------------------------------- layout
const cardHeight = (node, expanded) => {
    const visible = expanded ? node.columns.length : Math.min(node.columns.length, COLLAPSED_ROWS);
    return HEADER_H + BODY_PAD * 2 + Math.max(visible, 1) * ROW_H + FOOTER_H;
};

function computeLayout(nodes, rels, expandedSet) {
    const byKey = new Map(nodes.map((n) => [n.key, n]));
    const children = new Map(nodes.map((n) => [n.key, []]));
    const parents = new Map(nodes.map((n) => [n.key, []]));
    const neighbours = new Map(nodes.map((n) => [n.key, new Set()]));
    rels.forEach((r) => {
        children.get(r.parent).push(r.child);
        parents.get(r.child).push(r.parent);
        neighbours.get(r.parent).add(r.child);
        neighbours.get(r.child).add(r.parent);
    });

    // Connected components (largest first); isolated tables collected separately.
    const visited = new Set();
    const components = [];
    const isolated = [];
    const degreeOrder = [...nodes].sort((a, b) => b.relCount - a.relCount || b.columns.length - a.columns.length);
    degreeOrder.forEach((n) => {
        if (visited.has(n.key)) return;
        if (neighbours.get(n.key).size === 0) {
            visited.add(n.key);
            isolated.push(n.key);
            return;
        }
        const comp = [];
        const stack = [n.key];
        visited.add(n.key);
        while (stack.length) {
            const k = stack.pop();
            comp.push(k);
            neighbours.get(k).forEach((m) => {
                if (!visited.has(m)) {
                    visited.add(m);
                    stack.push(m);
                }
            });
        }
        components.push(comp);
    });
    components.sort((a, b) => b.length - a.length);

    // Rows: list of node keys per visual row.
    const rows = [];
    components.forEach((comp) => {
        const inComp = new Set(comp);
        let roots = comp.filter((k) => parents.get(k).every((p) => !inComp.has(p)));
        if (roots.length === 0) {
            roots = [comp.reduce((best, k) => (byKey.get(k).relCount > byKey.get(best).relCount ? k : best), comp[0])];
        }
        // BFS levels following parent → child, then attach anything unreached
        // (e.g. reached only "upwards" through cycles) next to a neighbour.
        const level = new Map();
        const queue = [];
        roots.forEach((r) => { level.set(r, 0); queue.push(r); });
        while (queue.length) {
            const k = queue.shift();
            children.get(k).forEach((c) => {
                if (inComp.has(c) && !level.has(c)) {
                    level.set(c, level.get(k) + 1);
                    queue.push(c);
                }
            });
        }
        let changed = true;
        while (changed) {
            changed = false;
            comp.forEach((k) => {
                if (level.has(k)) return;
                const known = [...neighbours.get(k)].find((m) => level.has(m));
                if (known !== undefined) {
                    level.set(k, Math.max(0, level.get(known) - 1));
                    changed = true;
                }
            });
        }

        const maxLevel = Math.max(...comp.map((k) => level.get(k) ?? 0));
        const position = new Map();
        for (let lv = 0; lv <= maxLevel; lv += 1) {
            let members = comp.filter((k) => (level.get(k) ?? 0) === lv);
            // Barycentre ordering against already-placed neighbours reduces crossings.
            members = members
                .map((k, i) => {
                    const placed = [...neighbours.get(k)].filter((m) => position.has(m)).map((m) => position.get(m));
                    const bary = placed.length ? placed.reduce((s, v) => s + v, 0) / placed.length : i + 1000;
                    return { k, bary };
                })
                .sort((a, b) => a.bary - b.bary)
                .map((x) => x.k);
            for (let i = 0; i < members.length; i += MAX_COLS) {
                const chunk = members.slice(i, i + MAX_COLS);
                chunk.forEach((k, idx) => position.set(k, idx));
                rows.push(chunk);
            }
        }
    });
    for (let i = 0; i < isolated.length; i += MAX_COLS) rows.push(isolated.slice(i, i + MAX_COLS));

    // Pixel positions.
    const innerWidth = MAX_COLS * CARD_W + (MAX_COLS - 1) * H_GAP;
    const width = innerWidth + PAD * 2;
    const boxes = new Map();
    let y = PAD;
    rows.forEach((row) => {
        const rowWidth = row.length * CARD_W + (row.length - 1) * H_GAP;
        const startX = PAD + (innerWidth - rowWidth) / 2;
        let rowHeight = 0;
        row.forEach((k, i) => {
            const h = cardHeight(byKey.get(k), expandedSet.has(k));
            rowHeight = Math.max(rowHeight, h);
            boxes.set(k, { x: startX + i * (CARD_W + H_GAP), y, w: CARD_W, h });
        });
        y += rowHeight + V_GAP;
    });
    const height = Math.max(y - V_GAP + PAD, 320);
    return { boxes, width, height };
}

// ---------------------------------------------------------------- edges
function buildEdge(rel, boxes, index, total) {
    const p = boxes.get(rel.parent);
    const c = boxes.get(rel.child);
    if (!p || !c) return null;
    const spread = total > 1 ? ((index % 5) - 2) * 14 : 0;
    const childLabel = rel.one_to_one ? '1' : '∞';
    const sameRow = Math.abs(p.y - c.y) < 4;

    if (sameRow) {
        const leftToRight = p.x < c.x;
        const x1 = leftToRight ? p.x + p.w : p.x;
        const x2 = leftToRight ? c.x : c.x + c.w;
        const y1 = p.y + HEADER_H + BODY_PAD + ROW_H / 2 + spread * 0.5;
        const y2 = c.y + HEADER_H + BODY_PAD + ROW_H / 2 + spread * 0.5;
        const dx = (x2 - x1) / 2;
        const dir = leftToRight ? 1 : -1;
        return {
            d: `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`,
            mid: { x: (x1 + x2) / 2, y: (y1 + y2) / 2 },
            start: { x: x1, y: y1 },
            end: { x: x2, y: y2 },
            parentLabel: { x: x1 + 10 * dir, y: y1 - 8, text: '1' },
            childLabel: { x: x2 - 18 * dir, y: y2 - 8, text: childLabel },
        };
    }

    const parentAbove = p.y < c.y;
    const x1 = p.x + p.w / 2 + spread;
    const x2 = c.x + c.w / 2 + spread;
    const y1 = parentAbove ? p.y + p.h : p.y;
    const y2 = parentAbove ? c.y : c.y + c.h;
    const dy = (y2 - y1) / 2;
    const vdir = parentAbove ? 1 : -1;
    return {
        d: `M ${x1} ${y1} C ${x1} ${y1 + dy}, ${x2} ${y2 - dy}, ${x2} ${y2}`,
        mid: { x: (x1 + x2) / 2, y: (y1 + y2) / 2 },
        start: { x: x1, y: y1 },
        end: { x: x2, y: y2 },
        parentLabel: { x: x1 + 8, y: y1 + 16 * vdir + (vdir < 0 ? 0 : 0), text: '1' },
        childLabel: { x: x2 + 8, y: y2 - 8 * vdir, text: childLabel },
    };
}

const Diamond = ({ x, y, size = 5, color }) => (
    <path d={`M ${x} ${y - size} L ${x + size} ${y} L ${x} ${y + size} L ${x - size} ${y} Z`} fill={color} />
);

// ---------------------------------------------------------------- component
const RelationshipDiagram = ({ data }) => {
    const { nodes, rels } = useSchema(data);
    const [expanded, setExpanded] = useState(() => new Set());
    const [hovered, setHovered] = useState(null);
    const [zoom, setZoom] = useState(1);

    const layout = useMemo(() => computeLayout(nodes, rels, expanded), [nodes, rels, expanded]);

    const toggleExpanded = useCallback((key) => {
        setExpanded((prev) => {
            const next = new Set(prev);
            if (next.has(key)) next.delete(key);
            else next.add(key);
            return next;
        });
    }, []);

    if (!nodes.length) {
        return (
            <div className="card" style={{ padding: '2rem', textAlign: 'center', background: COLORS.canvas, color: COLORS.text, borderRadius: '16px', gridColumn: 'span 2', minHeight: '300px', display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
                <div style={{ fontSize: '3rem', marginBottom: '1rem' }}>🗄️</div>
                <h3 style={{ margin: '0 0 0.5rem 0' }}>Discovery in Progress</h3>
                <p style={{ color: COLORS.muted, fontSize: '0.875rem' }}>Waiting for database schema analysis to complete...</p>
            </div>
        );
    }

    const edges = rels
        .map((rel, i) => ({ rel, geom: buildEdge(rel, layout.boxes, i, rels.length) }))
        .filter((e) => e.geom);

    const isActive = (rel) => !hovered || rel.parent === hovered || rel.child === hovered;
    const zoomBy = (delta) => setZoom((z) => Math.min(1.6, Math.max(0.4, Math.round((z + delta) * 10) / 10)));

    return (
        <div className="card" style={{
            background: 'linear-gradient(180deg,#ffffff 0%,#f6f9fe 100%)',
            borderRadius: '22px',
            border: '1px solid #e3eaf5',
            boxShadow: 'inset 0 1px 0 #ffffff, 0 18px 40px -22px rgba(30,64,175,.25), 0 4px 12px -6px rgba(15,23,42,.06)',
            gridColumn: 'span 2',
            overflow: 'hidden',
            display: 'flex',
            flexDirection: 'column',
            minHeight: '600px',
            color: COLORS.text,
        }}>
            <style>{`
                .erd2-canvas::-webkit-scrollbar { width: 8px; height: 8px; }
                .erd2-canvas::-webkit-scrollbar-thumb { background: #cbd5e1; border-radius: 10px; }
                .erd2-canvas::-webkit-scrollbar-track { background: #eef3fa; }
                .erd2-card { transition: box-shadow .2s ease, transform .2s ease, opacity .2s ease; }
                .erd2-card:hover { transform: translateY(-3px); }
                .erd2-btn { background: linear-gradient(180deg,#ffffff,#f1f5f9); border: 1px solid #dbe4f0; color: #475569; border-radius: 9px; width: 30px; height: 30px; display: flex; align-items: center; justify-content: center; cursor: pointer; box-shadow: inset 0 1px 0 #fff, 0 3px 6px -3px rgba(15,23,42,.2); }
                .erd2-btn:hover { border-color: #93c5fd; color: #1d4ed8; }
                .erd2-more { background: transparent; border: none; color: #64748b; cursor: pointer; padding: 2px; border-radius: 6px; display: flex; }
                .erd2-more:hover { color: #1d4ed8; background: #eff6ff; }
                .erd2-more:focus-visible, .erd2-btn:focus-visible { outline: 2px solid #3b82f6; outline-offset: 2px; }
            `}</style>

            {/* Header */}
            <div style={{ padding: '1.1rem 1.5rem', display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid #e6edf7' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                    <div style={{ width: 42, height: 42, borderRadius: 13, background: 'linear-gradient(145deg,#93c5fd,#2563eb)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: 'inset 0 1px 0 rgba(255,255,255,.55), inset 0 -3px 6px rgba(0,0,0,.12), 0 8px 16px -6px rgba(37,99,235,.45)' }}>
                        <Layers size={18} color="#fff" />
                    </div>
                    <div>
                        <div style={{ fontSize: '1.1rem', fontWeight: 800, letterSpacing: '-0.01em' }}>Database Model</div>
                        <div style={{ fontSize: '0.75rem', color: COLORS.muted }}>
                            {nodes.length} tables • {rels.length} relationship{rels.length === 1 ? '' : 's'}
                        </div>
                    </div>
                </div>
                <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
                    <span style={{ display: 'flex', alignItems: 'center', gap: 4, fontSize: '0.7rem', color: COLORS.pk, fontWeight: 700 }}><Key size={11} /> PK</span>
                    <span style={{ display: 'flex', alignItems: 'center', gap: 4, fontSize: '0.7rem', color: COLORS.fk, fontWeight: 700, marginRight: 8 }}><Link size={11} /> FK</span>
                    <button type="button" className="erd2-btn" onClick={() => zoomBy(-0.1)} aria-label="Zoom out"><ZoomOut size={15} /></button>
                    <span style={{ fontSize: '0.75rem', color: COLORS.muted, minWidth: 38, textAlign: 'center' }}>{Math.round(zoom * 100)}%</span>
                    <button type="button" className="erd2-btn" onClick={() => zoomBy(0.1)} aria-label="Zoom in"><ZoomIn size={15} /></button>
                    <button type="button" className="erd2-btn" onClick={() => setZoom(1)} aria-label="Reset zoom"><Maximize2 size={14} /></button>
                </div>
            </div>

            {/* Canvas */}
            <div className="erd2-canvas" style={{
                flex: 1,
                overflow: 'auto',
                maxHeight: '75vh',
                backgroundColor: COLORS.canvas,
                backgroundImage: `radial-gradient(${COLORS.grid} 1px, transparent 1px)`,
                backgroundSize: '22px 22px',
            }}>
                <div style={{ width: layout.width * zoom, height: layout.height * zoom, margin: '0 auto', position: 'relative' }}>
                    <div style={{ width: layout.width, height: layout.height, position: 'absolute', top: 0, left: 0, transform: `scale(${zoom})`, transformOrigin: '0 0' }}>
                        <svg
                            width={layout.width}
                            height={layout.height}
                            aria-label="Table relationships"
                            style={{ position: 'absolute', inset: 0, pointerEvents: 'none', overflow: 'visible' }}
                        >
                            <defs>
                                <filter id="erd2-glow" x="-50%" y="-50%" width="200%" height="200%">
                                    <feGaussianBlur stdDeviation="2.5" result="blur" />
                                    <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
                                </filter>
                            </defs>
                            {edges.map(({ rel, geom }, i) => {
                                const active = isActive(rel);
                                const opacity = active ? 1 : 0.15;
                                return (
                                    <g key={`edge-${i}`} opacity={opacity} filter={hovered && active ? 'url(#erd2-glow)' : undefined}>
                                        <title>{`${rel.parent_table} (${(rel.parent_columns || []).join(', ')}) → ${rel.child_table} (${(rel.child_columns || []).join(', ')})`}</title>
                                        <path d={geom.d} fill="none" stroke={COLORS.edge} strokeWidth={hovered && active ? 2.2 : 1.6} />
                                        <circle cx={geom.start.x} cy={geom.start.y} r={3} fill={COLORS.edge} />
                                        <circle cx={geom.end.x} cy={geom.end.y} r={3} fill={COLORS.edge} />
                                        <Diamond x={geom.mid.x} y={geom.mid.y} color={COLORS.edge} />
                                        <text x={geom.parentLabel.x} y={geom.parentLabel.y} fill={COLORS.text} fontSize="13" fontWeight="700">{geom.parentLabel.text}</text>
                                        <text x={geom.childLabel.x} y={geom.childLabel.y} fill={COLORS.text} fontSize="15" fontWeight="700">{geom.childLabel.text}</text>
                                    </g>
                                );
                            })}
                        </svg>

                        {nodes.map((node) => {
                            const box = layout.boxes.get(node.key);
                            if (!box) return null;
                            const isExpanded = expanded.has(node.key);
                            const visibleCols = isExpanded ? node.columns : node.columns.slice(0, COLLAPSED_ROWS);
                            const hidden = node.columns.length - visibleCols.length;
                            const dimmed = hovered && hovered !== node.key && !rels.some((r) => (r.parent === hovered && r.child === node.key) || (r.child === hovered && r.parent === node.key));
                            return (
                                <div
                                    key={node.key}
                                    className="erd2-card"
                                    onMouseEnter={() => setHovered(node.key)}
                                    onMouseLeave={() => setHovered(null)}
                                    style={{
                                        position: 'absolute',
                                        left: box.x,
                                        top: box.y,
                                        width: box.w,
                                        height: box.h,
                                        background: COLORS.cardBg,
                                        border: `1px solid ${COLORS.cardBorder}`,
                                        borderRadius: 14,
                                        boxShadow: hovered === node.key ? COLORS.cardGlowActive : COLORS.cardGlow,
                                        backdropFilter: 'blur(6px)',
                                        overflow: 'hidden',
                                        display: 'flex',
                                        flexDirection: 'column',
                                        opacity: dimmed ? 0.45 : 1,
                                    }}
                                >
                                    {/* Card header */}
                                    <div style={{ height: HEADER_H, padding: '12px 14px 0', boxSizing: 'border-box', borderBottom: '1px solid #e6edf7', background: 'linear-gradient(180deg,#f8fbff,#ffffff)' }}>
                                        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
                                            <div style={{ display: 'flex', alignItems: 'center', gap: 8, minWidth: 0 }}>
                                                <div style={{ width: 26, height: 26, borderRadius: 8, background: 'linear-gradient(145deg,#93c5fd,#2563eb)', boxShadow: 'inset 0 1px 0 rgba(255,255,255,.5), 0 4px 8px -3px rgba(37,99,235,.5)', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
                                                    <Table2 size={13} color="#fff" />
                                                </div>
                                                <span title={node.name} style={{ fontWeight: 800, fontSize: '0.9rem', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{node.name}</span>
                                            </div>
                                            {node.columns.length > COLLAPSED_ROWS && (
                                                <button
                                                    type="button"
                                                    className="erd2-more"
                                                    onClick={() => toggleExpanded(node.key)}
                                                    aria-label={isExpanded ? `Collapse ${node.name}` : `Show all columns of ${node.name}`}
                                                    title={isExpanded ? 'Collapse' : 'Show all columns'}
                                                >
                                                    <MoreHorizontal size={16} />
                                                </button>
                                            )}
                                        </div>
                                        <span style={{
                                            display: 'inline-flex', alignItems: 'center', gap: 4, marginTop: 8,
                                            fontSize: '0.65rem', fontWeight: 700, padding: '2px 8px', borderRadius: 6,
                                            color: node.complexity.color, background: node.complexity.bg, border: `1px solid ${node.complexity.border}`,
                                        }}>
                                            ✓ {node.complexity.label}
                                        </span>
                                    </div>

                                    {/* Columns */}
                                    <div style={{ padding: `${BODY_PAD}px 0`, flex: 1 }}>
                                        {visibleCols.length === 0 && (
                                            <div style={{ height: ROW_H, padding: '0 14px', fontSize: '0.72rem', color: COLORS.muted, display: 'flex', alignItems: 'center' }}>No columns discovered</div>
                                        )}
                                        {visibleCols.map((col, ci) => (
                                            <div key={`${col.name}-${ci}`} style={{ height: ROW_H, padding: '0 14px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: '0.75rem' }}>
                                                <div style={{ display: 'flex', alignItems: 'center', gap: 8, minWidth: 0 }}>
                                                    {col.isPk ? <Key size={12} color={COLORS.pk} /> : col.isFk ? <Link size={12} color={COLORS.fk} /> : <span style={{ width: 12 }} />}
                                                    <span title={col.name} style={{ fontWeight: col.isPk ? 700 : 500, color: col.isPk ? '#0f172a' : '#334155', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{col.name}</span>
                                                </div>
                                                <span style={{ color: COLORS.muted, fontSize: '0.66rem', fontFamily: 'ui-monospace, monospace', whiteSpace: 'nowrap', marginLeft: 8 }}>{col.type}</span>
                                            </div>
                                        ))}
                                    </div>

                                    {/* Footer */}
                                    <div style={{ height: FOOTER_H, padding: '0 14px', borderTop: '1px solid #e6edf7', background: '#f8fafc', display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: '0.7rem', color: COLORS.muted }}>
                                        {hidden > 0 ? (
                                            <button type="button" className="erd2-more" style={{ fontStyle: 'italic', fontSize: '0.7rem' }} onClick={() => toggleExpanded(node.key)}>
                                                + {hidden} more columns
                                            </button>
                                        ) : <span />}
                                        <span style={{ fontWeight: 600, color: '#475569' }}>{node.columns.length} columns</span>
                                    </div>
                                </div>
                            );
                        })}
                    </div>
                </div>
            </div>
        </div>
    );
};

export default RelationshipDiagram;
