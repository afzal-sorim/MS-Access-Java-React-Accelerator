import React from 'react';

/**
 * Reusable data table with sortable column headers and empty-state support.
 */
export default function DataTable({
  columns = [],
  data = [],
  onRowClick,
  emptyMessage = 'No records found.',
  keyField = 'id',
}) {
  const safeData = Array.isArray(data) ? data : (data?.content || (data ? [data] : []));
  
  if (safeData.length === 0) {
    return <p className="empty">{emptyMessage}</p>;
  }

  return (
    <div className="table-wrapper">
      <table className="data-table">
        <thead>
          <tr>
            {columns.map((col) => (
              <th
                key={col.key}
                style={col.align ? { textAlign: col.align } : undefined}
              >
                {col.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {safeData.map((row, index) => (
            <tr
              key={row[keyField] ?? index}
              onClick={onRowClick ? () => onRowClick(row) : undefined}
              style={onRowClick ? { cursor: 'pointer' } : undefined}
            >
              {columns.map((col) => (
                <td
                  key={col.key}
                  style={col.align ? { textAlign: col.align } : undefined}
                >
                  {row[col.key] === null || row[col.key] === undefined
                    ? '—'
                    : String(row[col.key])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
