import React from 'react';
import { User } from 'lucide-react';
import PriorityFilter from './PriorityFilter';
import InterventionAccordion from './InterventionAccordion';
import './ResultsBanner3D.css';

export default function HumanInterventionPanel({
  interventionItems = [],
  filteredInterventionItems = [],
  interventionFilter = 'ALL',
  onFilterChange,
  highCount = 0,
  medCount = 0,
  lowCount = 0,
  onPreviewFile,
  filesToRemove = [],
  removedFiles = [],
  onToggleRemove,
  isRemovingFiles = false,
  onRemoveFiles,
  onShowRemovedModal,
  onDownloadRemoved,
  onDownloadRefined,
}) {
  return (
    <div id="s6-human-intervention" className="r3d-glass-card">
      <div className="r3d-intervention-header">
        <div className="r3d-verif-lead">
          <div className="r3d-icon-person" aria-hidden="true">
            <User size={20} strokeWidth={2.2} />
          </div>
          <div>
            <div className="r3d-title-row">
              <h3 className="r3d-card-title">Human Intervention</h3>
              <span className="r3d-open-badge">{interventionItems.length} open</span>
            </div>
            <p className="r3d-card-subtitle">
              Focused tasks and review items remaining before production deployment.
            </p>
          </div>
        </div>

        <PriorityFilter
          filter={interventionFilter}
          onFilterChange={onFilterChange}
          totalCount={interventionItems.length}
          highCount={highCount}
          mediumCount={medCount}
          lowCount={lowCount}
        />
      </div>

      {(filesToRemove.length > 0 || removedFiles.length > 0) && (
        <div style={{ display: 'flex', gap: '8px', marginTop: '12px', flexWrap: 'wrap' }}>
          {filesToRemove.length > 0 && (
            <button
              type="button"
              onClick={onRemoveFiles}
              disabled={isRemovingFiles}
              style={{
                padding: '6px 12px',
                background: '#ef4444',
                color: '#ffffff',
                border: 'none',
                borderRadius: '8px',
                cursor: 'pointer',
                fontSize: '0.82rem',
                fontWeight: 600,
              }}
            >
              {isRemovingFiles ? 'Removing...' : `Remove Selected Files (${filesToRemove.length})`}
            </button>
          )}
          {removedFiles.length > 0 && (
            <>
              <button
                type="button"
                onClick={onShowRemovedModal}
                style={{
                  padding: '6px 12px',
                  background: '#e2e8f0',
                  color: '#334155',
                  border: 'none',
                  borderRadius: '8px',
                  cursor: 'pointer',
                  fontSize: '0.82rem',
                  fontWeight: 600,
                }}
              >
                View Removed Files ({removedFiles.length})
              </button>
              <button
                type="button"
                onClick={onDownloadRemoved}
                style={{
                  padding: '6px 12px',
                  background: '#e2e8f0',
                  color: '#334155',
                  border: 'none',
                  borderRadius: '8px',
                  cursor: 'pointer',
                  fontSize: '0.82rem',
                  fontWeight: 600,
                }}
              >
                Download Removed Files (ZIP)
              </button>
              <button
                type="button"
                onClick={onDownloadRefined}
                style={{
                  padding: '6px 12px',
                  background: '#4f46e5',
                  color: '#ffffff',
                  border: 'none',
                  borderRadius: '8px',
                  cursor: 'pointer',
                  fontSize: '0.82rem',
                  fontWeight: 600,
                }}
              >
                Refined Download Zip
              </button>
            </>
          )}
        </div>
      )}

      <div className="r3d-accordion-list">
        {filteredInterventionItems.length > 0 ? (
          filteredInterventionItems.map((item, idx) => (
            <InterventionAccordion
              key={item.id || idx}
              item={item}
              onPreviewFile={onPreviewFile}
              filesToRemove={filesToRemove}
              removedFiles={removedFiles}
              onToggleRemove={onToggleRemove}
            />
          ))
        ) : (
          <div style={{ fontSize: '13px', color: '#64748b', padding: '10px 4px' }}>
            No tasks in this priority category
          </div>
        )}
      </div>
    </div>
  );
}
