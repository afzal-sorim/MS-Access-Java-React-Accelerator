import React from 'react';
import { Play } from 'lucide-react';
import ConversionIllustration from './ConversionIllustration';
import './ResultsBanner3D.css';

export default function StartNewConversion({ onStartNewConversion }) {
  return (
    <div className="r3d-right-col">
      <ConversionIllustration />
      <button
        type="button"
        className="r3d-cta-btn"
        onClick={onStartNewConversion}
      >
        <Play size={16} fill="#ffffff" strokeWidth={1.8} />
        <span>Start New Conversion</span>
      </button>
    </div>
  );
}
