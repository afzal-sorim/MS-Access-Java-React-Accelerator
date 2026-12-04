import React from 'react';
import './ResultsBanner3D.css';

export default function PriorityFilter({
  filter,
  onFilterChange,
  totalCount = 0,
  highCount = 0,
  mediumCount = 0,
  lowCount = 0,
}) {
  return (
    <div className="r3d-filter-pills" role="tablist" aria-label="Filter intervention items">
      <button
        type="button"
        role="tab"
        aria-selected={filter === 'ALL'}
        className={`r3d-pill-btn ${filter === 'ALL' ? 'active' : ''}`}
        onClick={() => onFilterChange('ALL')}
      >
        All ({totalCount})
      </button>

      {highCount > 0 && (
        <button
          type="button"
          role="tab"
          aria-selected={filter === 'HIGH'}
          className={`r3d-pill-btn ${filter === 'HIGH' ? 'active' : ''}`}
          onClick={() => onFilterChange('HIGH')}
        >
          High Priority ({highCount})
        </button>
      )}

      {mediumCount > 0 && (
        <button
          type="button"
          role="tab"
          aria-selected={filter === 'MEDIUM'}
          className={`r3d-pill-btn ${filter === 'MEDIUM' ? 'active' : ''}`}
          onClick={() => onFilterChange('MEDIUM')}
        >
          Medium Priority ({mediumCount})
        </button>
      )}

      {lowCount > 0 && (
        <button
          type="button"
          role="tab"
          aria-selected={filter === 'LOW'}
          className={`r3d-pill-btn ${filter === 'LOW' ? 'active' : ''}`}
          onClick={() => onFilterChange('LOW')}
        >
          Low Priority ({lowCount})
        </button>
      )}
    </div>
  );
}
