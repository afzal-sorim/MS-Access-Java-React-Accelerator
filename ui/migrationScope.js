/**
 * Migration scope helpers.
 * The Step 1 "Migration Scope" checkboxes (Frontend / Backend / Database)
 * decide which object categories, tabs and generated artefacts are shown
 * on every later wizard page.
 */

export const DEFAULT_SCOPE = { frontend: true, backend: true, database: true };

// Access object category -> scope area
const CATEGORY_SCOPE = {
    tables: 'database',
    'hidden tables': 'database',
    relationships: 'database',
    'data dictionary': 'database',
    'database health': 'database',
    queries: 'backend',
    modules: 'backend',
    vba: 'backend',
    macros: 'backend',
    dependencies: 'backend',
    externaldependencies: 'backend',
    'external dependencies': 'backend',
    forms: 'frontend',
    reports: 'frontend',
};

export function getScope(state) {
    return { ...DEFAULT_SCOPE, ...(state?.migrationScope || {}) };
}

/** Wizard config + scope flags sent to the backend so unselected layers are skipped. */
export function configWithScope(state) {
    const s = getScope(state);
    const selectedHiddenTables = (state?.reviewData?.tables || [])
        .filter((table) => table.isHidden && state?.selectedObjects?.has?.(table.id))
        .map((table) => table.name);
    return {
        ...(state?.config || {}),
        generate_frontend: !!s.frontend,
        generate_backend: !!s.backend,
        generate_database: !!s.database,
        frontend_framework: state?.config?.frontend_framework || 'react',
        include_hidden_tables: s.database ? selectedHiddenTables : [],
    };
}

export function isFullScope(scope) {
    return !!(scope.frontend && scope.backend && scope.database);
}

/** True when a category / tab label belongs to the selected scope. Unknown labels (Overview, etc.) are always shown. */
export function isInScope(scope, categoryOrLabel) {
    if (!categoryOrLabel) return true;
    const area = CATEGORY_SCOPE[String(categoryOrLabel).toLowerCase()];
    return area ? !!scope[area] : true;
}

/** Scope check for a generated file path (Step 5 / Step 6). */
export function isPathInScope(scope, path) {
    const p = String(path || '').replace(/\\/g, '/').toLowerCase();
    if (!p) return true;
    if (p.startsWith('database/') || p.endsWith('.sql') || p.includes('/db/migration')) return !!scope.database;
    if (p.startsWith('frontend/') || p.startsWith('ui/')) return !!scope.frontend;
    if (p.startsWith('backend/') || p.startsWith('src/main/java')) return !!scope.backend;
    return true;
}

export function scopeLabel(scope) {
    const parts = [];
    if (scope.frontend) parts.push('Frontend');
    if (scope.backend) parts.push('Backend');
    if (scope.database) parts.push('Database');
    return parts.join(' + ');
}
