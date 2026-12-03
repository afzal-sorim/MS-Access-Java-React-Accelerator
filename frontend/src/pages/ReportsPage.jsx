import React, { useState, useEffect, useCallback } from 'react';
import { getReportList, runReport, reportDownloadUrl } from '../services/reportService';

/**
 * Reports page: choose a report, supply its parameters, view results and
 * export to CSV/PDF.
 *
 * Report metadata (columns, parameters) comes from the backend, so this page
 * stays correct if a report's shape changes.
 */
export default function ReportsPage() {
    const [reports, setReports] = useState([]);
    const [selected, setSelected] = useState('');
    const [params, setParams] = useState({});
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState(null);

    useEffect(() => {
        getReportList()
            .then((list) => {
                setReports(list);
                if (list.length > 0) {
                    setSelected(list[0].endpoint);
                }
            })
            .catch((err) => setError(err.message));
    }, []);

    const definition = reports.find((r) => r.endpoint === selected) || null;

    // Reset parameters and results whenever the chosen report changes.
    useEffect(() => {
        setParams({});
        setData(null);
        setError(null);
    }, [selected]);

    const missingRequired = (definition?.parameters || [])
        .filter((p) => p.required && !String(params[p.name] ?? '').trim())
        .map((p) => p.name);

    const run = useCallback(async (event) => {
        event.preventDefault();
        if (!definition) return;
        setLoading(true);
        setError(null);
        try {
            setData(await runReport(definition.endpoint, params));
        } catch (err) {
            setError(err.message);
            setData(null);
        } finally {
            setLoading(false);
        }
    }, [definition, params]);

    const download = (format) => {
        if (!definition) return;
        window.open(reportDownloadUrl(definition.endpoint, format, params), '_blank');
    };

    const inputType = (javaType) => {
        if (javaType === 'Long' || javaType === 'Integer'
            || javaType === 'Double' || javaType === 'Float'
            || javaType === 'java.math.BigDecimal') return 'number';
        if (javaType === 'java.time.LocalDateTime') return 'date';
        if (javaType === 'Boolean') return 'checkbox';
        return 'text';
    };

    return (
        <div className="reports-page">
            <h1>Reports</h1>

            {error && <div className="error" role="alert">{error}</div>}

            <div className="form-group">
                <label htmlFor="report-select">Report</label>
                <select
                    id="report-select"
                    value={selected}
                    onChange={(e) => setSelected(e.target.value)}
                >
                    {reports.map((r) => (
                        <option key={r.endpoint} value={r.endpoint}>{r.title}</option>
                    ))}
                </select>
            </div>

            {definition && (
                <form onSubmit={run}>
                    {definition.parameters.map((p) => (
                        <div className="form-group" key={p.name}>
                            <label htmlFor={p.name}>
                                {p.accessName}{p.required ? ' *' : ''}
                            </label>
                            <input
                                id={p.name}
                                name={p.name}
                                type={inputType(p.javaType)}
                                value={params[p.name] || ''}
                                required={p.required}
                                onChange={(e) => setParams((prev) => ({
                                    ...prev,
                                    [p.name]: e.target.type === 'checkbox'
                                        ? e.target.checked
                                        : e.target.value,
                                }))}
                            />
                        </div>
                    ))}

                    <div className="form-actions">
                        <button type="submit" disabled={loading || missingRequired.length > 0} className="btn">
                            {loading ? 'Running...' : 'Run Report'}
                        </button>
                        <button
                            type="button"
                            onClick={() => download('csv')}
                            disabled={loading || missingRequired.length > 0}
                            className="btn btn-secondary"
                        >
                            Download CSV
                        </button>
                        <button type="button" onClick={() => download('pdf')} disabled={loading}>
                            Download PDF
                        </button>
                    </div>

                    {(definition.notes || []).length > 0 && (
                        <ul className="report-notes">
                            {definition.notes.map((note, i) => <li key={i}>{note}</li>)}
                        </ul>
                    )}
                </form>
            )}

            {data && (
                <>
                    <p>{data.rowCount} row{data.rowCount === 1 ? '' : 's'}</p>
                    <table className="data-table">
                        <thead>
                            <tr>
                                {data.columns.map((c) => (
                                    <th key={c.key} style={{ textAlign: c.align }}>
                                        {c.label}
                                    </th>
                                ))}
                            </tr>
                        </thead>
                        <tbody>
                            {data.rows.map((row, i) => (
                                <tr key={i}>
                                    {data.columns.map((c) => (
                                        <td key={c.key} style={{ textAlign: c.align }}>
                                            {row[c.key] === null || row[c.key] === undefined
                                                ? '' : String(row[c.key])}
                                        </td>
                                    ))}
                                </tr>
                            ))}
                        </tbody>
                    </table>
                    {data.rowCount === 0 && (
                        <p className="empty">No data for the selected criteria.</p>
                    )}
                </>
            )}
        </div>
    );
}
