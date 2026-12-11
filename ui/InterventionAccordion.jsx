import React, { useState } from 'react';
import { ChevronDown } from 'lucide-react';
import './ResultsBanner3D.css';

export default function InterventionAccordion({
  item,
  onPreviewFile,
  filesToRemove = [],
  removedFiles = [],
  onToggleRemove,
}) {
  const [expanded, setExpanded] = useState(false);

  const severity = (item.severity || 'medium').toLowerCase();
  const variant = severity === 'high' ? 'high' : severity === 'low' ? 'low' : 'medium';

  const priorityLabel =
    item.priorityTag ||
    `${variant.toUpperCase()} PRIORITY${item.category ? ` — ${item.category.toUpperCase()}` : ''}`;

  return (
    <div className={`r3d-accordion-item r3d-accordion-item--${variant}`}>
      <button
        type="button"
        className="r3d-accordion-trigger"
        aria-expanded={expanded}
        onClick={() => setExpanded((prev) => !prev)}
      >
        <div className="r3d-accordion-left">
          <span className={`r3d-status-dot r3d-status-dot--${variant}`} aria-hidden="true" />
          <div style={{ minWidth: 0, flex: 1 }}>
            <div className={`r3d-priority-label r3d-priority-label--${variant}`}>
              {priorityLabel}
            </div>
            <div className="r3d-item-summary">{item.name}</div>
          </div>
        </div>
        <span className={`r3d-chevron-circle ${expanded ? 'rotated' : ''}`} aria-hidden="true">
          <ChevronDown size={15} strokeWidth={2.2} />
        </span>
      </button>

      {expanded && (
        <div className="r3d-accordion-body">
          {item.impact && <p style={{ margin: '0 0 8px' }}>{item.impact}</p>}

          {item.affectedObjects && item.affectedObjects.length > 0 && (
            <div style={{ marginBottom: '8px' }}>
              <strong style={{ color: '#0f172a', fontSize: '12px' }}>
                Affected Components ({item.affectedObjects.length}):
              </strong>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '4px' }}>
                {item.affectedObjects.map((obj, idx) => (
                  <span
                    key={idx}
                    style={{
                      fontSize: '11.5px',
                      padding: '2px 8px',
                      borderRadius: '6px',
                      background: 'rgba(255,255,255,0.85)',
                      border: '1px solid #e2e8f0',
                      color: '#334155',
                      fontFamily: 'monospace',
                    }}
                  >
                    {obj}
                  </span>
                ))}
              </div>
            </div>
          )}

          {(item.recommendation || item.resolution) && (
            <div style={{ marginBottom: '8px' }}>
              <strong style={{ color: '#0f172a', fontSize: '12px' }}>Recommended Resolution: </strong>
              <span>{item.recommendation || item.resolution}</span>
            </div>
          )}

          {item.files && item.files.length > 0 && onPreviewFile && (
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '6px' }}>
              {item.files.map((file, idx) => {
                const isRemoved = removedFiles.includes(file);
                const isMarked = filesToRemove.includes(file);
                return (
                  <div key={idx} style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
                    <button
                      type="button"
                      onClick={() => onPreviewFile(file)}
                      style={{
                        fontSize: '11.5px',
                        padding: '3px 8px',
                        borderRadius: '6px',
                        border: '1px solid #cbd5e1',
                        background: '#ffffff',
                        color: '#4338ca',
                        cursor: 'pointer',
                        textDecoration: isRemoved ? 'line-through' : 'none',
                      }}
                    >
                      {file}
                    </button>
                    {onToggleRemove && !isRemoved && (
                      <button
                        type="button"
                        onClick={() => onToggleRemove(file)}
                        title={isMarked ? 'Unmark for removal' : 'Mark for removal'}
                        style={{
                          fontSize: '11px',
                          padding: '2px 6px',
                          borderRadius: '6px',
                          border: '1px solid #fecaca',
                          background: isMarked ? '#ef4444' : '#fff',
                          color: isMarked ? '#fff' : '#dc2626',
                          cursor: 'pointer',
                        }}
                      >
                        {isMarked ? 'Selected' : 'Remove'}
                      </button>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
