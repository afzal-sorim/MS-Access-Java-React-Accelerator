import React from 'react';
import './MigrationHero.css';

export default function MigrationHero() {
  return (
    <div className="mh-container" aria-label="MS Access to Java, React, and PostgreSQL Migration Illustration">
      {/* Decorative 3D Gradient Cubes (only these float) */}
      <div className="mh-cube mh-cube-1" aria-hidden="true" />
      <div className="mh-cube mh-cube-2" aria-hidden="true" />

      {/* Left/Center: Glowing Circular Ring + Checkmark + 3D Laptop */}
      <div className="mh-stage">
        {/* Circular Glowing Ring behind Laptop */}
        <div className="mh-glow-ring" aria-hidden="true" />

        {/* Glowing Success Checkmark above Laptop */}
        <div className="mh-check-badge" aria-hidden="true">
          <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round">
            <polyline points="20 6 9 17 4 12" />
          </svg>
        </div>

        {/* Fixed 3D Laptop */}
        <div className="mh-laptop">
          <div className="mh-laptop-lid">
            <div className="mh-laptop-screen">
              {/* Red MS Access Logo */}
              <div className="mh-app-tile mh-tile-access">
                <svg viewBox="0 0 24 24" width="24" height="24">
                  <path fill="#ffffff" d="M12,5.5 C16.4,5.5 20,6.5 20,7.8 V16.2 C20,17.5 16.4,18.5 12,18.5 V5.5 Z" opacity="0.9" />
                  <path fill="#b91c1c" d="M11.5,4L2.5,5.8V18.2L11.5,20V4Z" />
                  <path fill="#ffffff" d="M8.3,16L7.4,12.5H5.8L4.9,16H3.6L6,8.2H7.2L9.6,16H8.3ZM6,11.5H7.1L6.6,9.1L6,11.5Z" />
                </svg>
              </div>

              {/* Conversion Arrow */}
              <div className="mh-screen-arrow" aria-hidden="true">→</div>

              {/* Blue Code Icon */}
              <div className="mh-app-tile mh-tile-code">
                <span>&lt;/&gt;</span>
              </div>
            </div>
          </div>
          <div className="mh-laptop-base">
            <div className="mh-laptop-notch" />
          </div>
        </div>
      </div>

      {/* Smooth Glowing Curved Connecting Lines + Flowing Light Particles */}
      <svg className="mh-connectors" viewBox="0 0 120 220" preserveAspectRatio="none" aria-hidden="true">
        <defs>
          <linearGradient id="mhLineGrad" x1="0%" y1="50%" x2="100%" y2="50%">
            <stop offset="0%" stopColor="#60a5fa" stopOpacity="0.45" />
            <stop offset="100%" stopColor="#a78bfa" stopOpacity="0.9" />
          </linearGradient>
        </defs>
        {/* Top curve to Java */}
        <path id="mhPathTop" d="M 4 110 C 48 110, 56 36, 114 36" fill="none" stroke="url(#mhLineGrad)" strokeWidth="2.2" />
        {/* Middle curve to React */}
        <path id="mhPathMid" d="M 4 110 C 48 110, 64 110, 114 110" fill="none" stroke="url(#mhLineGrad)" strokeWidth="2.2" />
        {/* Bottom curve to PostgreSQL */}
        <path id="mhPathBot" d="M 4 110 C 48 110, 56 184, 114 184" fill="none" stroke="url(#mhLineGrad)" strokeWidth="2.2" />

        {/* Flowing Light Particles */}
        <circle r="3" fill="#ffffff" filter="drop-shadow(0 0 5px #38bdf8)">
          <animateMotion dur="2.6s" repeatCount="indefinite" path="M 4 110 C 48 110, 56 36, 114 36" />
        </circle>
        <circle r="3" fill="#ffffff" filter="drop-shadow(0 0 5px #38bdf8)">
          <animateMotion dur="2.6s" begin="0.85s" repeatCount="indefinite" path="M 4 110 C 48 110, 64 110, 114 110" />
        </circle>
        <circle r="3" fill="#ffffff" filter="drop-shadow(0 0 5px #38bdf8)">
          <animateMotion dur="2.6s" begin="1.7s" repeatCount="indefinite" path="M 4 110 C 48 110, 56 184, 114 184" />
        </circle>
      </svg>

      {/* Right: Vertical Stack of 3D Glass Tech Cards (Java, React, PostgreSQL) */}
      <div className="mh-tech-stack">
        {/* Java */}
        <div className="mh-tech-card" title="Java">
          <svg viewBox="0 0 24 24" width="26" height="26" fill="none">
            <path d="M8 17c2.5 1 6.5 1 9 0" stroke="#ea580c" strokeWidth="1.8" strokeLinecap="round" />
            <path d="M7 13h8v1.5c0 1.8-1.6 3-4 3s-4-1.2-4-3V13z" fill="#2563eb" />
            <path d="M15 13.5h1.5a1.5 1.5 0 0 1 0 3H15" stroke="#2563eb" strokeWidth="1.5" strokeLinecap="round" />
            <path d="M9.5 9.5c-.8-1 .8-2 0-3M12.5 9.5c-.8-1 .8-2 0-3" stroke="#ea580c" strokeWidth="1.5" strokeLinecap="round" />
          </svg>
          <span className="mh-tech-label mh-label-java">Java</span>
        </div>

        {/* React */}
        <div className="mh-tech-card" title="React">
          <svg viewBox="-11.5 -10.23174 23 20.46348" width="28" height="28">
            <circle cx="0" cy="0" r="2.05" fill="#06b6d4" />
            <g stroke="#06b6d4" strokeWidth="1.1" fill="none">
              <ellipse rx="11" ry="4.2" />
              <ellipse rx="11" ry="4.2" transform="rotate(60)" />
              <ellipse rx="11" ry="4.2" transform="rotate(120)" />
            </g>
          </svg>
        </div>

        {/* PostgreSQL */}
        <div className="mh-tech-card" title="PostgreSQL">
          <svg viewBox="0 0 128 128" width="28" height="28">
            <circle cx="64" cy="64" r="54" fill="#336791" />
            <path fill="#ffffff" d="M64 30c-18.8 0-34 15.2-34 34 0 13 7.3 24.3 18 30v7.5c0 3 2.5 5.5 5.5 5.5h21c3 0 5.5-2.5 5.5-5.5V94c10.7-5.7 18-17 18-30 0-18.8-15.2-34-34-34zm0 11c12.7 0 23 10.3 23 23s-10.3 23-23 23-23-10.3-23-23 10.3-23 23-23z" />
          </svg>
        </div>
      </div>
    </div>
  );
}
