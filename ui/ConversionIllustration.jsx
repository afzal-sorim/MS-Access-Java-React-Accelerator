import React from 'react';
import './ResultsBanner3D.css';

/**
 * Tactile 3D clay/glassmorphic illustration:
 * Floating purple laptop with glowing </> symbol, slow-rotating 3D purple gear,
 * metallic blue database cylinder, on a rounded light-purple platform.
 */
export default function ConversionIllustration() {
  return (
    <div className="r3d-illustration-stage" aria-hidden="true">
      <svg
        viewBox="0 0 280 185"
        width="260"
        height="175"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <defs>
          <linearGradient id="r3dPlatTop" x1="40" y1="115" x2="240" y2="165" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#f5f3ff" />
            <stop offset="100%" stopColor="#ddd6fe" />
          </linearGradient>
          <linearGradient id="r3dPlatSide" x1="40" y1="150" x2="240" y2="175" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#c4b5fd" />
            <stop offset="100%" stopColor="#a78bfa" />
          </linearGradient>
          <linearGradient id="r3dLaptopScreen" x1="90" y1="25" x2="190" y2="105" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#6366f1" />
            <stop offset="100%" stopColor="#7c3aed" />
          </linearGradient>
          <linearGradient id="r3dGearGrad" x1="30" y1="55" x2="80" y2="115" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#c4b5fd" />
            <stop offset="100%" stopColor="#7c3aed" />
          </linearGradient>
          <linearGradient id="r3dDbGrad" x1="205" y1="50" x2="250" y2="120" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#60a5fa" />
            <stop offset="100%" stopColor="#2563eb" />
          </linearGradient>
          <filter id="r3dSoftShadow" x="-15%" y="-15%" width="130%" height="140%">
            <feDropShadow dx="0" dy="10" stdDeviation="8" floodColor="#5b21b6" floodOpacity="0.18" />
          </filter>
        </defs>

        {/* Subtle ambient particles */}
        <circle cx="32" cy="38" r="3" fill="#c4b5fd" opacity="0.6" />
        <circle cx="246" cy="34" r="2.5" fill="#93c5fd" opacity="0.7" />
        <circle cx="255" cy="96" r="2" fill="#a78bfa" opacity="0.55" />

        {/* Rounded Light-Purple 3D Platform */}
        <g filter="url(#r3dSoftShadow)">
          <rect x="34" y="114" width="212" height="52" rx="22" fill="url(#r3dPlatSide)" />
          <rect
            x="34"
            y="106"
            width="212"
            height="50"
            rx="22"
            fill="url(#r3dPlatTop)"
            stroke="#ffffff"
            strokeWidth="1.5"
          />
        </g>

        {/* 3D Purple Gear (Left) */}
        <g transform="translate(36, 56)" filter="url(#r3dSoftShadow)">
          <g className="r3d-anim-gear">
            <path
              d="M26 4L31 10.5L39 9L40.5 17L48 20L45 27.5L49 34.5L42 39L41 47L33 46L27 52L21 46L13 47L12 39L5 34.5L9 27.5L6 20L13.5 17L15 9L23 10.5L26 4Z"
              fill="url(#r3dGearGrad)"
              stroke="#ede9fe"
              strokeWidth="1.2"
            />
            <circle cx="27" cy="28" r="9.5" fill="#f5f3ff" />
          </g>
        </g>

        {/* Sleek Open Laptop (Center) */}
        <g className="r3d-anim-float" filter="url(#r3dSoftShadow)">
          <rect
            x="86"
            y="22"
            width="108"
            height="76"
            rx="10"
            fill="#e2e8f0"
            stroke="#ffffff"
            strokeWidth="1.5"
          />
          <rect x="92" y="28" width="96" height="64" rx="6" fill="url(#r3dLaptopScreen)" />
          <text
            x="140"
            y="69"
            textAnchor="middle"
            fill="#ffffff"
            fontFamily="Inter, monospace"
            fontSize="28"
            fontWeight="800"
          >
            &lt;/&gt;
          </text>
          <path
            d="M76 98H204L214 122C215 125 212 128 208 128H72C68 128 65 125 66 122L76 98Z"
            fill="#f8fafc"
            stroke="#cbd5e1"
            strokeWidth="1.2"
          />
          <rect x="122" y="114" width="36" height="6" rx="3" fill="#cbd5e1" />
        </g>

        {/* Stacked Blue Database Cylinder (Right) */}
        <g className="r3d-anim-float" transform="translate(202, 54)" filter="url(#r3dSoftShadow)">
          <path d="M4 42V56C4 61 14 65 26 65C38 65 48 61 48 56V42" fill="url(#r3dDbGrad)" />
          <ellipse cx="26" cy="42" rx="22" ry="8" fill="#60a5fa" />
          <path d="M4 26V40C4 45 14 49 26 49C38 49 48 45 48 40V26" fill="url(#r3dDbGrad)" />
          <ellipse cx="26" cy="26" rx="22" ry="8" fill="#93c5fd" />
          <path d="M4 10V24C4 29 14 33 26 33C38 33 48 29 48 24V10" fill="url(#r3dDbGrad)" />
          <ellipse cx="26" cy="10" rx="22" ry="8" fill="#bfdbfe" stroke="#ffffff" strokeWidth="1" />
        </g>
      </svg>
    </div>
  );
}
