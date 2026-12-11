/**
 * Central Frontend Framework Registry for Access2Java Sandboxes.
 * Keeps React and Angular sandbox selection decoupled from UI components.
 */

export const FRAMEWORK_REGISTRY = {
    react: {
        id: 'react',
        label: 'React',
        versionLabel: 'React 19 + Vite',
        sandboxName: 'React Sandbox',
        badgeColor: '#2563EB',
        badgeBg: '#EFF6FF',
    },
    angular: {
        id: 'angular',
        label: 'Angular',
        versionLabel: 'Angular 19 Standalone',
        sandboxName: 'Angular Sandbox',
        badgeColor: '#DC2626',
        badgeBg: '#FEF2F2',
    },
};

/**
 * Resolve the target framework ('react' | 'angular') from job/wizard config
 * or generated frontend files. Defaults to 'react' for backward compatibility.
 */
export function detectFrontendFramework({ configFramework, jobFramework, files } = {}) {
    const explicit = String(configFramework || jobFramework || '').trim().toLowerCase();
    if (explicit === 'angular' || explicit === 'react') {
        return explicit;
    }
    if (files && typeof files === 'object') {
        const keys = Object.keys(files);
        if (keys.some((k) => k.endsWith('angular.json') || k.endsWith('app.config.ts'))) {
            return 'angular';
        }
        const pkgKey = keys.find((k) => k.endsWith('package.json'));
        if (pkgKey && typeof files[pkgKey] === 'string' && files[pkgKey].includes('@angular/core')) {
            return 'angular';
        }
    }
    return 'react';
}

export function getFrameworkMeta(frameworkId) {
    return FRAMEWORK_REGISTRY[frameworkId] || FRAMEWORK_REGISTRY.react;
}
