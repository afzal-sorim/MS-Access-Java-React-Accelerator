import React from 'react';
import VerificationPanel from './VerificationPanel';
import './ResultsBanner3D.css';

export default function FunctionalVerificationCard({ jobId }) {
  if (!jobId) return null;
  return (
    <div className="r3d-glass-card" style={{ padding: 0, overflow: 'hidden' }}>
      <VerificationPanel jobId={jobId} />
    </div>
  );
}
