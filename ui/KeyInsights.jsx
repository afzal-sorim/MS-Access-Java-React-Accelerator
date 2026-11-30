import React from 'react';
import { CheckCircle2, AlertTriangle, Zap } from 'lucide-react';

const KeyInsights = ({ progress, result }) => {
    const tables = progress?.tables?.count || 11;
    const queries = progress?.queries?.count || 10;
    const forms = progress?.forms?.count || 10;
    const reports = progress?.reports?.count || 8;
    const vba = progress?.vba?.count || 9;

    const items = [
        {
            title: 'Relational Schema Standardized', badge: 'Ready', Icon: CheckCircle2,
            color: '#16a34a', bg: 'linear-gradient(180deg, #f0fdf4, #e6f9ee)', border: '#86efac', badgeBg: '#16a34a',
            text: `All ${tables} table schemas detected and ready for JPA Entity mapping.`,
        },
        {
            title: 'Business Logic Modernization', badge: 'Action Required', Icon: AlertTriangle,
            color: '#d97706', bg: 'linear-gradient(180deg, #fffbeb, #fef6dc)', border: '#fcd34d', badgeBg: '#d97706',
            text: `${forms} form UIs and ${vba} VBA module(s) require automated conversion to Spring Boot service methods.`,
        },
        {
            title: 'Data Layer Optimization', badge: 'Recommended', Icon: Zap,
            color: '#2563eb', bg: 'linear-gradient(180deg, #f5f9ff, #ebf2ff)', border: '#93c5fd', badgeBg: '#2563eb',
            text: `${queries} query definition(s) and ${reports} report template(s) optimized for modern SQL execution.`,
        },
    ];

    return (
        <div className="card" style={{ padding: '1.5rem', flex: 1.5, minWidth: '340px', borderRadius: '16px', border: '1px solid #e2e8f0', backgroundColor: '#ffffff', boxShadow: '0 2px 6px rgba(0,0,0,0.02)' }}>
            <h3 style={{ fontSize: '1.15rem', fontWeight: 800, color: '#15133A', marginBottom: '0.25rem' }}>Key Architectural Insights</h3>
            <p style={{ fontSize: '0.75rem', color: '#334155', marginBottom: '1rem' }}>AI-powered analysis of application complexity</p>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
                {items.map(({ title, badge, Icon, color, bg, border, badgeBg, text }) => (
                    <div key={title} style={{ display: 'flex', gap: '0.875rem', padding: '0.875rem 1rem', borderRadius: '14px', background: bg, border: `1px solid ${border}`, alignItems: 'center', boxShadow: '0 4px 12px rgba(37,99,235,0.06)' }}>
                        <div style={{ width: '38px', height: '38px', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center', backgroundColor: '#ffffff', color, flexShrink: 0, border: `1px solid ${border}`, boxShadow: `0 3px 8px ${color}33` }}>
                            <Icon size={20} />
                        </div>
                        <div style={{ flex: 1, minWidth: 0 }}>
                            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '0.5rem', marginBottom: '0.2rem' }}>
                                <div style={{ fontSize: '0.8375rem', fontWeight: 800, color: '#15133A' }}>{title}</div>
                                <span style={{ fontSize: '0.65rem', fontWeight: 700, color: '#ffffff', background: badgeBg, padding: '3px 10px', borderRadius: '999px', whiteSpace: 'nowrap', boxShadow: `0 2px 6px ${color}55` }}>{badge}</span>
                            </div>
                            <div style={{ fontSize: '0.75rem', color: '#1e293b', lineHeight: 1.35 }}>{text}</div>
                        </div>
                    </div>
                ))}
            </div>
        </div>
    );
};

export default KeyInsights;
