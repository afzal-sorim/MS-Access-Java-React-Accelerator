import React, { useRef, useCallback, useState, useEffect } from 'react';
import { useWizard } from './WizardContext';
import { formatFileSize } from './helpers';
import {
    getLocalAccessCapability,
    listLocalAccessSources,
    validateLocalPath,
} from './apiClient';

/* ════════════════════════════════════════════════════════════════
   CSS ANIMATIONS
   ════════════════════════════════════════════════════════════════ */
const ANIM_STYLE = `
@keyframes floatDocA {
  0%,100% { transform: rotate(-12deg) translateY(0px); }
  50%      { transform: rotate(-10deg) translateY(-8px); }
}
@keyframes floatDocB {
  0%,100% { transform: rotate(11deg) translateY(0px); }
  50%      { transform: rotate(9deg) translateY(-6px); }
}
@keyframes floatDocC {
  0%,100% { transform: rotate(-3deg) translateY(0px); }
  50%      { transform: rotate(-1deg) translateY(-10px); }
}
@keyframes pulseDot {
  0%,100% { opacity:0.35; transform:scale(1); }
  50%      { opacity:0.85; transform:scale(1.5); }
}
@keyframes rotatePlus {
  0%,100% { opacity:0.45; transform:rotate(0deg) scale(1); }
  50%      { opacity:1; transform:rotate(45deg) scale(1.3); }
}
@keyframes folderGlow {
  0%,100% { filter: drop-shadow(0 10px 22px rgba(55,48,163,0.45)) drop-shadow(0 2px 8px rgba(79,70,229,0.25)); }
  50%      { filter: drop-shadow(0 14px 32px rgba(79,70,229,0.60)) drop-shadow(0 2px 8px rgba(55,48,163,0.35)); }
}
@keyframes cloudArrow {
  0%,100% { transform: translateY(0px); }
  35%      { transform: translateY(-6px); }
  65%      { transform: translateY(-4px); }
}
@keyframes floatIllustration {
  0%, 100% { transform: translateY(0px); }
  50%      { transform: translateY(-10px); }
}
@keyframes pulseBrowse {
  0%, 100% { filter: brightness(1); transform: scale(1); }
  50%      { filter: brightness(1.2) saturate(1.2); transform: scale(1.03); }
}
.dz-doc-a { animation: floatDocA 3.2s ease-in-out infinite; transform-origin: 100px 90px; }
.dz-doc-b { animation: floatDocB 2.9s ease-in-out infinite 0.5s; transform-origin: 215px 88px; }
.dz-doc-c { animation: floatDocC 3.7s ease-in-out infinite 0.9s; transform-origin: 160px 82px; }
.dz-dot1  { animation: pulseDot 2.1s ease-in-out infinite; }
.dz-dot2  { animation: pulseDot 2.1s ease-in-out infinite 0.55s; }
.dz-dot3  { animation: pulseDot 2.1s ease-in-out infinite 1.1s; }
.dz-dot4  { animation: pulseDot 2.1s ease-in-out infinite 1.65s; }
.dz-plus1 { animation: rotatePlus 2.5s ease-in-out infinite; transform-box: fill-box; transform-origin: center; }
.dz-plus2 { animation: rotatePlus 2.5s ease-in-out infinite 0.85s; transform-box: fill-box; transform-origin: center; }
.dz-plus3 { animation: rotatePlus 2.5s ease-in-out infinite 1.7s; transform-box: fill-box; transform-origin: center; }
.dz-folder { animation: folderGlow 3s ease-in-out infinite; }
.dz-cloud-arrow { animation: cloudArrow 1.7s ease-in-out infinite; }
.dz-illustration-container { animation: floatIllustration 4s ease-in-out infinite; }
.browse-pulse { animation: pulseBrowse 2s ease-in-out infinite; display: inline-block; }

/* ── Glass layout (connect page) ── */
.s1-glass { background: rgba(255,255,255,0.72); backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
  border: 1px solid rgba(147,197,253,0.55); border-radius: 22px; box-shadow: 0 10px 30px rgba(37,99,235,0.08); }
.s1-grid { display: grid; grid-template-columns: minmax(0,1.35fr) minmax(0,1fr); gap: 1.25rem; align-items: stretch; }
@media (max-width: 980px) { .s1-grid { grid-template-columns: 1fr; } }
.s1-card-title { display:flex; align-items:center; gap:.6rem; font-weight:800; font-size:1rem; color:#0B2A5B; margin-bottom:.9rem; }
.s1-badge { width:30px; height:30px; border-radius:50%; display:flex; align-items:center; justify-content:center;
  background: linear-gradient(135deg,#E0F2FE,#BAE6FD); color:#0284C7; box-shadow: inset 0 0 0 1px #7DD3FC; }
.s1-drop { border: 2px dashed #93C5FD; border-radius: 18px; padding: 1.75rem 1.5rem 1.5rem; text-align:center;
  background: linear-gradient(180deg, rgba(239,246,255,0.8), rgba(255,255,255,0.6)); cursor:pointer; transition: all .25s ease; }
.s1-drop:hover, .s1-drop.drag { border-color:#0EA5E9; background:#E0F2FE; box-shadow: 0 10px 26px rgba(14,165,233,0.15); }
.s1-browse { display:inline-flex; align-items:center; gap:.5rem; padding:.7rem 2.2rem; border-radius:12px; border:none;
  font-weight:700; font-size:.95rem; color:#fff; cursor:pointer; background: linear-gradient(135deg,#0EA5E9,#2563EB);
  box-shadow: 0 8px 20px rgba(37,99,235,0.35); }
.s1-chip { padding:.3rem .8rem; border-radius:999px; font-size:.78rem; font-weight:700; color:#0B2A5B;
  background:#fff; border:1px solid #BFDBFE; box-shadow: 0 2px 6px rgba(37,99,235,0.06); }
.s1-tile { position:relative; flex:1; min-width:96px; padding:1rem .5rem .85rem; border-radius:16px; cursor:pointer; text-align:center;
  background:#fff; border:1.5px solid #DBEAFE; transition: all .2s ease; user-select:none; }
.s1-tile:hover { transform: translateY(-2px); box-shadow: 0 8px 18px rgba(37,99,235,0.12); }
.s1-tile.on { border-color:#38BDF8; background: linear-gradient(180deg,#F0F9FF,#E0F2FE); box-shadow: 0 0 0 3px rgba(56,189,248,0.25); }
.s1-tile .chk { position:absolute; top:-8px; right:-8px; width:22px; height:22px; border-radius:50%; background:#0EA5E9; color:#fff;
  display:flex; align-items:center; justify-content:center; font-size:13px; font-weight:800; box-shadow:0 2px 6px rgba(14,165,233,.45); }
.s1-seg { flex:1; display:flex; align-items:center; justify-content:center; gap:.45rem; padding:.6rem .5rem; border-radius:12px;
  font-size:.82rem; font-weight:700; cursor:pointer; border:1.5px solid #DBEAFE; background:#fff; color:#1E3A8A; }
.s1-seg.on { background: linear-gradient(135deg,#E0F2FE,#BAE6FD); border-color:#7DD3FC; color:#075985; }
.s1-pkg { flex:1; min-width:0; padding:.85rem .6rem; border-radius:14px; background:#fff; border:1.5px solid #DBEAFE; text-align:center; cursor:pointer; }
.s1-pkg.empty { border-style:dashed; color:#64748B; }
.s1-pkg:hover { border-color:#38BDF8; }
.s1-link { width:28px; height:28px; border-radius:50%; flex-shrink:0; background: linear-gradient(135deg,#0EA5E9,#2563EB); color:#fff;
  display:flex; align-items:center; justify-content:center; box-shadow:0 4px 10px rgba(37,99,235,.35); }
.s1-mode { display:inline-flex; align-items:center; gap:.5rem; padding:.55rem 1.2rem; border-radius:12px; font-weight:700; font-size:.85rem; cursor:pointer;
  border:1.5px solid #BFDBFE; background:#fff; color:#1E3A8A; }
.s1-mode.on { border-color:transparent; color:#fff; background: linear-gradient(135deg,#0EA5E9,#2563EB); box-shadow:0 6px 16px rgba(37,99,235,.3); }
`;

const DbUploadIllustration = () => (
    <svg width="110" height="100" viewBox="0 0 110 100" fill="none" className="dz-illustration-container" aria-hidden="true">
        <defs>
            <linearGradient id="dbg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#60A5FA"/><stop offset="1" stopColor="#2563EB"/></linearGradient>
            <linearGradient id="upg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#38BDF8"/><stop offset="1" stopColor="#0284C7"/></linearGradient>
        </defs>
        {[62, 42, 22].map((y, i) => (
            <g key={i}>
                <rect x="14" y={y} width="62" height="22" rx="4" fill="url(#dbg)" opacity={1 - i * 0.08}/>
                <ellipse cx="45" cy={y} rx="31" ry="9" fill="#93C5FD"/>
            </g>
        ))}
        <ellipse cx="45" cy="22" rx="31" ry="9" fill="#BFDBFE"/>
        <circle cx="80" cy="66" r="19" fill="url(#upg)" stroke="#fff" strokeWidth="3"/>
        <path d="M80 75V58M72 65l8-8 8 8" stroke="#fff" strokeWidth="3.2" strokeLinecap="round" strokeLinejoin="round" className="dz-cloud-arrow"/>
    </svg>
);

const ScopeIcon = ({ kind }) => {
    const c = '#2563EB';
    if (kind === 'frontend') return (
        <svg width="34" height="30" viewBox="0 0 34 30"><rect x="2" y="3" width="30" height="24" rx="4" fill="#DBEAFE" stroke={c} strokeWidth="2"/><rect x="2" y="3" width="30" height="7" rx="3" fill={c}/><circle cx="7" cy="6.5" r="1.3" fill="#fff"/><circle cx="11" cy="6.5" r="1.3" fill="#fff"/></svg>);
    if (kind === 'backend') return (
        <svg width="30" height="32" viewBox="0 0 30 32">{[2, 12, 22].map(y => <g key={y}><rect x="2" y={y} width="26" height="8" rx="2" fill={c}/><circle cx="23" cy={y + 4} r="1.4" fill="#BFDBFE"/><rect x="6" y={y + 3} width="9" height="2" rx="1" fill="#BFDBFE"/></g>)}</svg>);
    return (
        <svg width="28" height="32" viewBox="0 0 28 32"><ellipse cx="14" cy="6" rx="12" ry="4.5" fill="#60A5FA"/><path d="M2 6v20c0 2.5 5.4 4.5 12 4.5S26 28.5 26 26V6" fill={c}/><path d="M2 13c0 2.5 5.4 4.5 12 4.5S26 15.5 26 13M2 20c0 2.5 5.4 4.5 12 4.5S26 22.5 26 20" stroke="#BFDBFE" strokeWidth="1.5" fill="none"/></svg>);
};

const FileGlyph = () => (
    <svg width="18" height="22" viewBox="0 0 18 22"><path d="M2 2h9l5 5v13H2z" fill="#DBEAFE" stroke="#2563EB" strokeWidth="1.6" strokeLinejoin="round"/><path d="M5 12h8M5 15h6" stroke="#2563EB" strokeWidth="1.4" strokeLinecap="round"/></svg>
);

/* ════════════════════════════════════════════════════════════════
   DROPZONE ILLUSTRATION
   Exact replica of reference: open gradient folder, white cloud
   icon, fanned doc pages behind, sparkle decoratives, ground ellipse
   ════════════════════════════════════════════════════════════════ */
const DropzoneIllustration = () => (
    <>
        <style>{ANIM_STYLE}</style>
        <svg
            width="320" height="160"
            viewBox="0 0 320 160"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
            style={{ display: 'block', margin: '0 auto 24px', overflow: 'visible' }}
            aria-hidden="true"
        >
            <defs>
                {/* Main folder gradient: violet → purple-magenta */}
                <linearGradient id="folderBodyGrad" x1="0.1" y1="0" x2="0.9" y2="1">
                    <stop offset="0%"   stopColor="#3730A3"/>
                    <stop offset="50%"  stopColor="#4338CA"/>
                    <stop offset="100%" stopColor="#4F46E5"/>
                </linearGradient>
                {/* Front flap gradient: slightly brighter for 3D depth */}
                <linearGradient id="folderFrontGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%"   stopColor="#6366F1"/>
                    <stop offset="100%" stopColor="#4F46E5"/>
                </linearGradient>
                {/* Folder tab: slightly deeper */}
                <linearGradient id="folderTabGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%"   stopColor="#312E81"/>
                    <stop offset="100%" stopColor="#3730A3"/>
                </linearGradient>
                {/* Top shine strip */}
                <linearGradient id="folderShineGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%"   stopColor="#ffffff" stopOpacity="0.25"/>
                    <stop offset="100%" stopColor="#ffffff" stopOpacity="0"/>
                </linearGradient>
                {/* Ground ellipse */}
                <radialGradient id="gnd" cx="50%" cy="50%" r="50%">
                    <stop offset="0%"   stopColor="#818CF8" stopOpacity="0.22"/>
                    <stop offset="100%" stopColor="#818CF8" stopOpacity="0"/>
                </radialGradient>
                {/* Folder drop-shadow */}
                <filter id="folderShadow" x="-40%" y="-40%" width="180%" height="180%">
                    <feDropShadow dx="0" dy="10" stdDeviation="14" floodColor="#3730A3" floodOpacity="0.42"/>
                </filter>
                {/* Doc soft shadow */}
                <filter id="docShadow" x="-30%" y="-30%" width="160%" height="160%">
                    <feDropShadow dx="0" dy="4" stdDeviation="7" floodColor="#4F46E5" floodOpacity="0.13"/>
                </filter>
            </defs>

            <g className="dz-illustration-container">
                {/* ── Animated plus signs ── */}
                <g className="dz-plus1" transform="translate(0, -5)">
                    <line x1="33" y1="30" x2="33" y2="40" stroke="#818CF8" strokeWidth="2.2" strokeLinecap="round"/>
                    <line x1="28" y1="35" x2="38" y2="35" stroke="#818CF8" strokeWidth="2.2" strokeLinecap="round"/>
                </g>
                <g className="dz-plus2" transform="translate(0, -10)">
                    <line x1="217" y1="42" x2="217" y2="50" stroke="#A5B4FC" strokeWidth="2" strokeLinecap="round"/>
                    <line x1="213" y1="46" x2="221" y2="46" stroke="#A5B4FC" strokeWidth="2" strokeLinecap="round"/>
                </g>
                <g className="dz-plus3" transform="translate(0, -15)">
                    <line x1="50" y1="118" x2="50" y2="126" stroke="#A5B4FC" strokeWidth="1.8" strokeLinecap="round"/>
                    <line x1="46" y1="122" x2="54" y2="122" stroke="#A5B4FC" strokeWidth="1.8" strokeLinecap="round"/>
                </g>

                {/* ── Doc 1 – back-left (white card with lines) ── */}
                <g className="dz-doc1" filter="url(#docShadow)" transform="translate(0, -12)">
                    <rect x="52" y="28" width="58" height="74" rx="8" fill="white" opacity="0.92"/>
                    {/* doc lines */}
                    <rect x="63" y="44" width="36" height="4" rx="2" fill="#E0E7FF"/>
                    <rect x="63" y="53" width="28" height="4" rx="2" fill="#EEF2FF"/>
                    <rect x="63" y="62" width="32" height="4" rx="2" fill="#EEF2FF"/>
                    <rect x="63" y="71" width="24" height="4" rx="2" fill="#F5F3FF"/>
                    {/* doc corner fold */}
                    <path d="M98 28 L110 40 L98 40 Z" fill="#EEF2FF"/>
                </g>

                {/* ── Doc 2 – back-right (slightly lighter) ── */}
                <g className="dz-doc2" filter="url(#docShadow)" transform="translate(0, -12)">
                    <rect x="152" y="22" width="56" height="70" rx="8" fill="white" opacity="0.88"/>
                    <rect x="162" y="38" width="34" height="4" rx="2" fill="#EEF2FF"/>
                    <rect x="162" y="47" width="26" height="4" rx="2" fill="#EEF2FF"/>
                    <rect x="162" y="56" width="30" height="4" rx="2" fill="#EEF2FF"/>
                    <rect x="162" y="65" width="22" height="4" rx="2" fill="#F5F3FF"/>
                    <path d="M196 22 L208 34 L196 34 Z" fill="#EEF2FF"/>
                </g>

                {/* ── Doc 3 – center top (small, slightly behind folder) ── */}
                <g className="dz-doc3" filter="url(#docShadow)" transform="translate(0, -4)">
                    <rect x="108" y="14" width="46" height="58" rx="7" fill="white" opacity="0.80"/>
                    <rect x="117" y="28" width="28" height="3.5" rx="1.75" fill="#E0E7FF"/>
                    <rect x="117" y="36" width="20" height="3.5" rx="1.75" fill="#E0E7FF"/>
                    <rect x="117" y="44" width="24" height="3.5" rx="1.75" fill="#E0E7FF"/>
                    <path d="M142 14 L154 26 L142 26 Z" fill="#EEF2FF"/>
                </g>

                {/* ── Open Folder ── */}
                <g className="dz-folder-wrap" filter="url(#folderShadow)" transform="translate(0, -5)">
                    {/* Folder body (main) */}
                    <rect x="72" y="82" width="116" height="72" rx="10" fill="url(#folderBodyGrad)"/>
                    {/* Folder tab (top-left) */}
                    <path d="M72 82 L72 72 Q72 68 76 68 L106 68 Q110 68 112 72 L118 82 Z" fill="url(#folderTabGrad)"/>
                    {/* Inner folder depth (open look) */}
                    <rect x="78" y="88" width="104" height="60" rx="7" fill="#4F46E5" opacity="0.35"/>
                    {/* Front Flap (angled for 3D effect) */}
                    <path
                        d="M72 105 L188 105 L184 149 Q182 153 178 153 L82 153 Q78 153 76 149 Z"
                        fill="url(#folderFrontGrad)"
                        stroke="#6366F1" strokeWidth="1"
                    />
                    {/* Shine overlay */}
                    <rect x="72" y="82" width="116" height="36" rx="10" fill="url(#folderShineGrad)"/>

                    {/* Cloud upload icon inside folder */}
                    <g className="dz-upload-arrow">
                        {/* Cloud shape */}
                        <path
                            d="M116 112 Q112 112 110 108 Q107 101 113 97 Q113 91 119 90 Q123 85 130 87 Q136 82 141 87 Q148 87 148 94 Q154 95 153 102 Q153 108 147 108 Z"
                            fill="white" opacity="0.95"
                        />
                        {/* Up arrow */}
                        <polyline
                            points="124,118 130,112 136,118"
                            stroke="white" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" fill="none"
                        />
                        <line x1="130" y1="112" x2="130" y2="124" stroke="white" strokeWidth="2.5" strokeLinecap="round"/>
                    </g>
                </g>
            </g>
        </svg>
    </>
);

/* ════════════════════════════════════════════════════════════════
   INPUT MODE ICONS  – exactly matching the reference screenshots
   ════════════════════════════════════════════════════════════════ */

/* Single page doc with corner fold */
const FileModeIcon = () => (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8L14 2Z" fill="#EEF2FF" stroke="#3730A3" strokeWidth="1.5" strokeLinejoin="round"/>
        <polyline points="14 2 14 8 20 8" stroke="#3730A3" strokeWidth="1.5" strokeLinejoin="round"/>
        <line x1="8" y1="13" x2="16" y2="13" stroke="#3730A3" strokeWidth="1.5" strokeLinecap="round"/>
        <line x1="8" y1="17" x2="14" y2="17" stroke="#3730A3" strokeWidth="1.5" strokeLinecap="round"/>
    </svg>
);

/* 6-dot grid (2x3) – split application */
const GridModeIcon = () => (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <rect x="3" y="3" width="7" height="7" rx="1.5" fill="#EEF2FF" stroke="#3730A3" strokeWidth="1.5"/>
        <rect x="14" y="3" width="7" height="7" rx="1.5" fill="#EEF2FF" stroke="#3730A3" strokeWidth="1.5"/>
        <rect x="3" y="14" width="7" height="7" rx="1.5" fill="#EEF2FF" stroke="#3730A3" strokeWidth="1.5"/>
        <rect x="14" y="14" width="7" height="7" rx="1.5" fill="#EEF2FF" stroke="#3730A3" strokeWidth="1.5"/>
    </svg>
);

/* Stacked layers – access project package */
const LayersModeIcon = () => (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        {/* Bottom layer */}
        <path d="M2 17L12 22L22 17" stroke="#3730A3" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" fill="#EEF2FF"/>
        {/* Middle layer */}
        <path d="M2 12L12 17L22 12" stroke="#3730A3" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" fill="#E0D0FA"/>
        {/* Top layer */}
        <polygon points="12 2 2 7 12 12 22 7 12 2" fill="#D4BAFF" stroke="#3730A3" strokeWidth="1.5" strokeLinejoin="round"/>
    </svg>
);

/* Upload tray / source export */
const PackageModeIcon = () => (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        {/* Tray base */}
        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" stroke="#3730A3" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" fill="#EEF2FF"/>
        {/* Up arrow */}
        <polyline points="17 8 12 3 7 8" stroke="#3730A3" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
        <line x1="12" y1="3" x2="12" y2="15" stroke="#3730A3" strokeWidth="1.5" strokeLinecap="round"/>
    </svg>
);

/* ── Utility icons ── */
const UploadBtnIcon = () => (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
        <polyline points="16 16 12 12 8 16"/><line x1="12" y1="12" x2="12" y2="21"/>
        <path d="M20.39 18.39A5 5 0 0 0 18 9h-1.26A8 8 0 1 0 3 16.3"/>
    </svg>
);
const DesktopBtnIcon = () => (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <rect x="2" y="3" width="20" height="14" rx="2" ry="2"/>
        <line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/>
    </svg>
);
const CheckCircleIcon = () => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>
    </svg>
);
const XIcon = () => (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round">
        <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
    </svg>
);

/* ── Accepted Access file types ── */
const EXTENSION_FORMATS = {
    '.accdb': 'Access 2007-2016+ (.accdb)',
    '.mdb':   'Access 97-2003 (.mdb)',
    '.accdr': 'Access runtime front-end (.accdr)',
    '.accde': 'Access compiled front-end (.accde)',
    '.mde':   'Access compiled front-end (.mde)',
    '.accdc': 'Access signed package (.accdc)',
    '.accda': 'Access add-in (.accda)',
};
const VALID_EXTENSIONS = Object.keys(EXTENSION_FORMATS);

/* ── Standalone VBA source files (migrated without MS Access) ── */
const VBA_FORMATS = {
    '.bas': 'VBA standard module (.bas)',
    '.cls': 'VBA class module (.cls)',
    '.frm': 'VBA form module (.frm)',
    '.vba': 'VBA source (.vba)',
    '.txt': 'VBA source text (.txt)',
    '.zip': 'Zip of VBA files (.zip)',
};
const VBA_EXTENSIONS = Object.keys(VBA_FORMATS);
const vbaExtensionOf = (file) => {
    const name = (file?.name || '').toLowerCase();
    return VBA_EXTENSIONS.find(ext => name.endsWith(ext)) || null;
};
const FILE_ACCEPT = [...VALID_EXTENSIONS, ...VBA_EXTENSIONS].join(',');

const extensionOf = (file) => {
    const name = (file?.name || '').toLowerCase();
    return VALID_EXTENSIONS.find(ext => name.endsWith(ext)) || null;
};

const describeFile = (file) => {
    const extension = extensionOf(file);
    return {
        name: file.name,
        size: file.size,
        formattedSize: formatFileSize(file.size),
        extension,
        format: EXTENSION_FORMATS[extension],
        lastModified: new Date(file.lastModified).toLocaleDateString(),
    };
};

/**
 * Step 1: Select Access Application
 * Per spec section 47 – drag/drop .accdb/.mdb; two input modes: upload vs local.
 * Visual design matches AccessMigra reference image with animated illustration.
 */
export default function Step1SelectApplication() {
    const { state, actions } = useWizard();
    const { sourceMode, selectedFile, fileMetadata, companionFile, companionMetadata, localSource } = state;
    const fileInputRef = useRef(null);
    const companionInputRef = useRef(null);
    const [isDragging, setIsDragging] = useState(false);
    const [fileError, setFileError] = useState(null);

    const [capability, setCapability]   = useState(null);
    const [sources, setSources]         = useState({ open: [], recent: [], errors: [] });
    const [loadingSources, setLoadingSources] = useState(false);
    const [manualPath, setManualPath]   = useState('');
    const [localError, setLocalError]   = useState(null);
    const [validating, setValidating]   = useState(false);

    /* ── file handling ── */
    const INVALID_FILE_MESSAGE =
        `Please select a valid Microsoft Access file (${VALID_EXTENSIONS.join(', ')}) or VBA source files (${VBA_EXTENSIONS.join(', ')})`;

    const setPrimary = useCallback((file) => {
        actions.setFile(file);
        actions.setFileMetadata(describeFile(file));
    }, [actions]);

    /* Accepts one file, both halves of a split application, or many VBA files. */
    const handleFilesSelect = useCallback((fileList) => {
        const all = Array.from(fileList || []);
        if (all.length === 0) return;

        // VBA source upload: any number of .bas/.cls/.frm/.txt/.vba/.zip files.
        if (all.every(f => vbaExtensionOf(f))) {
            setFileError(null);
            const primary = all[0];
            primary.vbaBundle = all;
            const totalSize = all.reduce((s, f) => s + (f.size || 0), 0);
            actions.setFile(primary);
            actions.setFileMetadata({
                name: all.length === 1 ? primary.name : `${all.length} VBA files`,
                size: totalSize,
                formattedSize: formatFileSize(totalSize),
                extension: vbaExtensionOf(primary),
                format: all.length === 1 ? VBA_FORMATS[vbaExtensionOf(primary)]
                    : `VBA sources: ${all.map(f => f.name).join(', ')}`,
                lastModified: new Date(primary.lastModified).toLocaleDateString(),
                isVba: true,
            });
            if (companionFile) actions.setCompanionFile(null, null);
            return;
        }

        const files = all.slice(0, 2);
        if (files.some(f => !extensionOf(f))) {
            setFileError(INVALID_FILE_MESSAGE);
            return;
        }
        setFileError(null);

        if (files.length === 1) {
            setPrimary(files[0]);
            return;
        }
        // Order does not matter: the backend works out which half is the data file.
        setPrimary(files[0]);
        actions.setCompanionFile(files[1], describeFile(files[1]));
    }, [actions, setPrimary, INVALID_FILE_MESSAGE, companionFile]);

    /* The second half, added after the first file is already selected. */
    const handleCompanionSelect = useCallback((fileList) => {
        const file = Array.from(fileList || [])[0];
        if (!file) return;
        if (!extensionOf(file)) {
            setFileError(INVALID_FILE_MESSAGE);
            return;
        }
        setFileError(null);
        actions.setCompanionFile(file, describeFile(file));
    }, [actions, INVALID_FILE_MESSAGE]);

    const handleDragOver  = useCallback(e => { e.preventDefault(); e.stopPropagation(); setIsDragging(true); }, []);
    const handleDragLeave = useCallback(e => { e.preventDefault(); e.stopPropagation(); setIsDragging(false); }, []);
    const handleDrop      = useCallback(e => {
        e.preventDefault(); e.stopPropagation(); setIsDragging(false);
        handleFilesSelect(e.dataTransfer.files);
    }, [handleFilesSelect]);
    const handleFileInputChange = useCallback(e => handleFilesSelect(e.target.files), [handleFilesSelect]);
    const handleCompanionInputChange = useCallback(e => {
        handleCompanionSelect(e.target.files);
        if (companionInputRef.current) companionInputRef.current.value = '';
    }, [handleCompanionSelect]);
    const handleRemoveFile = useCallback(() => {
        actions.clearFile(); setFileError(null);
        if (fileInputRef.current) fileInputRef.current.value = '';
        if (companionInputRef.current) companionInputRef.current.value = '';
    }, [actions]);
    const handleRemoveCompanion = useCallback(() => {
        actions.clearCompanionFile();
        if (companionInputRef.current) companionInputRef.current.value = '';
    }, [actions]);

    /* ── local-mode ── */
    useEffect(() => {
        let cancelled = false;
        getLocalAccessCapability()
            .then(r  => { if (!cancelled) setCapability(r); })
            .catch(e => { if (!cancelled) setCapability({ available: false, reason: e.message }); });
        return () => { cancelled = true; };
    }, []);

    const refreshSources = useCallback(async () => {
        setLoadingSources(true); setLocalError(null);
        try   { setSources(await listLocalAccessSources()); }
        catch (e) { setLocalError(e.message); }
        finally   { setLoadingSources(false); }
    }, []);

    useEffect(() => {
        if (sourceMode === 'local' && capability !== null) refreshSources();
    }, [sourceMode, capability, refreshSources]);

    const selectLocalPath = useCallback(async (path) => {
        setValidating(true); setLocalError(null);
        try   { const info = await validateLocalPath(path); actions.setLocalSource(info); setManualPath(info.path); }
        catch (e) { setLocalError(e.message); actions.setLocalSource(null); }
        finally   { setValidating(false); }
    }, [actions]);

    const handleModeChange = useCallback((mode) => {
        if (mode === sourceMode) return;
        setFileError(null); setLocalError(null);
        actions.setSourceMode(mode);
        if (fileInputRef.current) fileInputRef.current.value = '';
        if (companionInputRef.current) companionInputRef.current.value = '';
    }, [sourceMode, actions]);

    const renderSourceRow = (source, key) => (
        <button key={key} className="btn btn-secondary" onClick={() => selectLocalPath(source.path)} disabled={validating}
            style={{ display:'flex', alignItems:'center', gap:'0.75rem', width:'100%', textAlign:'left', justifyContent:'flex-start', padding:'0.75rem', marginBottom:'0.5rem', border: localSource?.path === source.path ? '2px solid var(--color-success)' : '1.5px solid #C7D2FE' }}>
            <span style={{ fontSize:'1.5rem' }}>{source.extension === '.accdb' ? '🗃️' : '📄'}</span>
            <span style={{ flex:1, minWidth:0 }}>
                <span style={{ display:'block', fontWeight:600, fontSize:'0.9375rem' }}>{source.name}</span>
                <span style={{ display:'block', fontSize:'0.75rem', color:'#6B6B8A', overflow:'hidden', textOverflow:'ellipsis', whiteSpace:'nowrap' }}>{source.path}</span>
            </span>
            {source.formatted_size && <span style={{ fontSize:'0.75rem', color:'#6B6B8A' }}>{source.formatted_size}</span>}
        </button>
    );

    /* ── button styles ── */
    const btnPrimary = {
        display:'inline-flex', alignItems:'center', gap:'0.5rem',
        padding:'0.6rem 1.35rem', borderRadius:10,
        fontWeight:700, fontSize:'0.875rem', border:'none',
        background:'linear-gradient(135deg,#3730A3 0%,#4F46E5 100%)',
        color:'#fff', boxShadow:'0 4px 14px rgba(55,48,163,0.28)', cursor:'pointer',
        transition:'all 0.15s ease',
    };
    const btnSecondary = {
        display:'inline-flex', alignItems:'center', gap:'0.5rem',
        padding:'0.6rem 1.35rem', borderRadius:10,
        fontWeight:700, fontSize:'0.875rem',
        background:'#fff', color:'#15133A',
        border:'1.5px solid #C7D2FE', cursor:'pointer',
        transition:'all 0.15s ease',
    };

    const scope = state.migrationScope || {};
    const [appType, setAppType] = useState(companionFile ? 'split' : 'single');
    useEffect(() => { if (companionFile) setAppType('split'); }, [companionFile]);

    const toggleScope = (key) => {
        const checked = !!scope[key];
        if (checked && Object.values(scope).filter(Boolean).length === 1) return; // keep at least one
        actions.setMigrationScope({ [key]: !checked });
    };

    const renderScopePanel = () => (
        <div className="s1-glass" style={{ padding:'1.25rem' }}>
            <div className="s1-card-title" style={{ marginBottom:'.2rem' }}>
                <span className="s1-badge" style={{ background:'linear-gradient(135deg,#38BDF8,#2563EB)', color:'#fff', boxShadow:'none' }}>
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2"><path d="M12 2l9 5v10l-9 5-9-5V7z"/><path d="M12 22V12M3 7l9 5 9-5"/></svg>
                </span>
                Migration Scope
            </div>
            <p style={{ fontSize:'.8rem', color:'#475569', margin:'0 0 1rem 2.6rem' }}>Select the components to migrate.</p>

            <div style={{ display:'flex', gap:'.75rem' }}>
                {[['frontend','Frontend'],['backend','Backend'],['database','Database']].map(([key,label]) => {
                    const on = !!scope[key];
                    return (
                        <div key={key} role="checkbox" aria-checked={on} tabIndex={0}
                            className={`s1-tile${on ? ' on' : ''}`}
                            onClick={() => toggleScope(key)}
                            onKeyDown={e => (e.key === 'Enter' || e.key === ' ') && (e.preventDefault(), toggleScope(key))}>
                            {on && <span className="chk">✓</span>}
                            <div style={{ height:34, display:'flex', alignItems:'center', justifyContent:'center' }}><ScopeIcon kind={key}/></div>
                            <div style={{ marginTop:'.5rem', fontSize:'.85rem', fontWeight:700, color:'#0B2A5B' }}>{label}</div>
                        </div>
                    );
                })}
            </div>

            {scope.frontend && (
                <div style={{ marginTop: '1.25rem', padding: '1rem', background: '#F8FAFC', borderRadius: '10px', border: '1px solid #E2E8F0' }}>
                    <div style={{ fontSize: '.85rem', fontWeight: 700, color: '#0B2A5B', marginBottom: '.75rem' }}>Choose Frontend Framework</div>
                    <div style={{ display: 'flex', gap: '.75rem' }}>
                        {[
                            { id: 'react', label: 'React', desc: 'React 19 + Vite' },
                            { id: 'angular', label: 'Angular', desc: 'Angular 19 Standalone' }
                        ].map(fw => {
                            const isSelected = (state.config?.frontend_framework || 'react') === fw.id;
                            return (
                                <div key={fw.id}
                                     onClick={() => actions.updateConfig({ ...(state.config || {}), frontend_framework: fw.id })}
                                     style={{
                                         flex: 1, padding: '.9rem 1rem', borderRadius: '8px', cursor: 'pointer',
                                         border: isSelected ? '2px solid #2563EB' : '1px solid #CBD5E1',
                                         background: isSelected ? '#EFF6FF' : '#FFFFFF',
                                         transition: 'all 0.15s ease', position: 'relative'
                                     }}>
                                    {isSelected && <span style={{ position: 'absolute', top: 8, right: 8, width: 18, height: 18, background: '#2563EB', color: '#fff', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '10px', fontWeight: 700 }}>✓</span>}
                                    <div style={{ fontSize: '.9rem', fontWeight: 700, color: '#0B2A5B' }}>{fw.label}</div>
                                    <div style={{ fontSize: '.75rem', color: '#64748B', marginTop: '.2rem' }}>{fw.desc}</div>
                                </div>
                            );
                        })}
                    </div>
                </div>
            )}

            {sourceMode === 'upload' && (
                <>
                    <div style={{ height:1, background:'#DBEAFE', margin:'1.1rem 0' }}/>
                    <div style={{ display:'flex', gap:'.6rem', marginBottom:'.9rem' }}>
                        <button type="button" className={`s1-seg${appType === 'split' ? ' on' : ''}`} onClick={() => setAppType('split')}>
                            <svg width="15" height="15" viewBox="0 0 16 16"><rect x="1" y="2" width="6" height="12" rx="1.5" fill="currentColor"/><rect x="9" y="2" width="6" height="12" rx="1.5" fill="currentColor" opacity=".55"/></svg>
                            Split Application
                        </button>
                        <button type="button" className={`s1-seg${appType === 'single' ? ' on' : ''}`}
                            onClick={() => { setAppType('single'); if (companionFile) handleRemoveCompanion(); }}>
                            <svg width="15" height="15" viewBox="0 0 16 16">{[[1,1],[9,1],[1,9],[9,9]].map(([x,y]) => <rect key={`${x}${y}`} x={x} y={y} width="6" height="6" rx="1.3" fill="currentColor"/>)}</svg>
                            Single Application
                        </button>
                    </div>

                    {appType === 'split' ? (
                        <div style={{ display:'flex', alignItems:'center', gap:'.4rem' }}>
                            <div className={`s1-pkg${selectedFile ? '' : ' empty'}`} onClick={() => fileInputRef.current?.click()}>
                                <FileGlyph/>
                                <div style={{ fontSize:'.8rem', fontWeight:700, color:'#0B2A5B', marginTop:'.3rem' }}>Frontend Package</div>
                                <div style={{ fontSize:'.72rem', color:'#64748B', overflow:'hidden', textOverflow:'ellipsis', whiteSpace:'nowrap' }}>{fileMetadata?.name || 'Click to select'}</div>
                                {fileMetadata && <div style={{ fontSize:'.72rem', color:'#64748B' }}>{fileMetadata.formattedSize}</div>}
                            </div>
                            <span className="s1-link">
                                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round"><path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/></svg>
                            </span>
                            <div className={`s1-pkg${companionFile ? '' : ' empty'}`}
                                onClick={() => (selectedFile ? companionInputRef : fileInputRef).current?.click()}>
                                <FileGlyph/>
                                <div style={{ fontSize:'.8rem', fontWeight:700, color:'#0B2A5B', marginTop:'.3rem' }}>Backend Package</div>
                                <div style={{ fontSize:'.72rem', color:'#64748B', overflow:'hidden', textOverflow:'ellipsis', whiteSpace:'nowrap' }}>{companionMetadata?.name || 'Click to select'}</div>
                                {companionMetadata && <div style={{ fontSize:'.72rem', color:'#64748B' }}>{companionMetadata.formattedSize}</div>}
                            </div>
                        </div>
                    ) : (
                        <p style={{ fontSize:'.78rem', color:'#475569', margin:0 }}>
                            One <strong>.accdb / .mdb</strong> file, or VBA sources. Linked back-end tables are detected automatically.
                        </p>
                    )}
                </>
            )}
        </div>
    );

    return (
        <div className="step1-select-application" style={{ width: '100%' }}>
            <style>{ANIM_STYLE}</style>
            {/* ── Header ── */}
            <div className="step1-header" style={{ marginBottom:'1.1rem', paddingBottom:'.9rem', borderBottom:'1px solid #BFDBFE' }}>
                <h2 style={{ fontSize:'1.85rem', fontWeight:800, color:'#0B2A5B', letterSpacing:'-0.02em', lineHeight:1.15, margin:0 }}>
                    Select Access Application
                </h2>
                <p style={{ fontSize:'.9rem', color:'#1D4ED8', marginTop:'.4rem', marginBottom:0 }}>
                    Upload your application package and choose the migration scope.
                </p>
            </div>

            {/* ── Mode buttons ── */}
            <div className="step1-mode-buttons" style={{ display:'flex', gap:'0.75rem', marginBottom:'1.25rem', flexWrap:'wrap' }}>
                <button className={`s1-mode${sourceMode==='upload' ? ' on' : ''}`} onClick={() => handleModeChange('upload')}>
                    <UploadBtnIcon /> Upload a file
                </button>
                <button className={`s1-mode${sourceMode==='local' ? ' on' : ''}`} onClick={() => handleModeChange('local')}
                    title={capability && !capability.available ? capability.reason : undefined}>
                    <DesktopBtnIcon /> Direct from local MS Access
                </button>
            </div>

            {sourceMode === 'local' && <div style={{ marginBottom:'1.25rem' }}>{renderScopePanel()}</div>}

            {/* ══════════ UPLOAD MODE ══════════ */}
            {sourceMode === 'upload' && (
                <div className="s1-grid">
                  <div className="s1-glass" style={{ padding:'1.25rem' }}>
                    <div className="s1-card-title">
                        <span className="s1-badge">
                            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round"><path d="M20 16.5A4.5 4.5 0 0 0 17.5 8h-1.3A7 7 0 1 0 4 14.9"/><path d="M12 12v9M8.5 15.5 12 12l3.5 3.5"/></svg>
                        </span>
                        Upload Application Package
                    </div>
                    <input ref={fileInputRef} type="file" accept={FILE_ACCEPT} multiple onChange={handleFileInputChange} style={{ display:'none' }} />
                    <input ref={companionInputRef} type="file" accept={FILE_ACCEPT} onChange={handleCompanionInputChange} style={{ display:'none' }} />
                    {fileError && <div className="alert alert-danger" style={{ marginBottom:'1rem' }}>{fileError}</div>}

                    {!selectedFile ? (
                        <>
                            <div
                                className={`s1-drop${isDragging ? ' drag' : ''}`}
                                onDragOver={handleDragOver} onDragLeave={handleDragLeave} onDrop={handleDrop}
                                onClick={() => fileInputRef.current?.click()}
                                role="button" tabIndex={0}
                                onKeyDown={e => e.key==='Enter' && fileInputRef.current?.click()}
                            >
                                <DbUploadIllustration />
                                <p style={{ fontSize:'1.1rem', fontWeight:800, color:'#0B2A5B', margin:'.6rem 0 .2rem' }}>
                                    Drag and Drop Your File Here
                                </p>
                                <p style={{ fontSize:'.85rem', color:'#64748B', margin:'0 0 .9rem' }}>or</p>
                                <button type="button" className="s1-browse" onClick={e => { e.stopPropagation(); fileInputRef.current?.click(); }}>
                                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinejoin="round"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg>
                                    Browse
                                </button>
                                <p style={{ fontSize:'.75rem', color:'#64748B', margin:'1rem 0 0' }}>
                                    Split application? Select <strong style={{ color:'#0B2A5B' }}>both</strong> files — they are merged automatically.
                                </p>
                            </div>
                            <div style={{ display:'flex', flexWrap:'wrap', gap:'.5rem', justifyContent:'center', marginTop:'1rem' }}>
                                {[...VALID_EXTENSIONS, '.bas', '.cls', '.frm', '.zip'].map(ext => (
                                    <span key={ext} className="s1-chip">{ext}</span>
                                ))}
                            </div>
                        </>
                    ) : (
                        /* ── File selected ── */
                        <div className="step1-selected-file" style={{ background:'#F8FAFC', border:'1.5px solid var(--color-success)', borderRadius:16, padding:'1.5rem' }}>
                            <div style={{ display:'flex', alignItems:'flex-start', justifyContent:'space-between', gap:'1rem', flexWrap:'wrap' }}>
                                <div style={{ display:'flex', alignItems:'center', gap:'1rem' }}>
                                    <div style={{ width:52, height:52, borderRadius:12, background:'linear-gradient(135deg,#3730A3 0%,#4F46E5 100%)', display:'flex', alignItems:'center', justifyContent:'center', flexShrink:0 }}>
                                        <span style={{ color:'white', display:'flex', alignItems:'center', width:24, height:24 }}><CheckCircleIcon/></span>
                                    </div>
                                    <div>
                                        <h3 style={{ fontSize:'1rem', fontWeight:700, color:'#15133A' }}>{fileMetadata?.name}</h3>
                                        <p style={{ color:'#6B6B8A', fontSize:'0.85rem', marginTop:2 }}>{fileMetadata?.formattedSize} • {fileMetadata?.format}</p>
                                    </div>
                                </div>
                                <button onClick={handleRemoveFile} style={{ display:'inline-flex', alignItems:'center', gap:'0.375rem', padding:'0.375rem 0.875rem', borderRadius:8, fontSize:'0.8rem', fontWeight:600, background:'#fff', border:'1.5px solid #C7D2FE', color:'#15133A', cursor:'pointer' }}>
                                    <XIcon/> Remove
                                </button>
                            </div>
                            {fileMetadata && (
                                <div className="grid grid-3" style={{ marginTop:'1.5rem', paddingTop:'1.5rem', borderTop:'1px solid #C7D2FE' }}>
                                    <div className="stat-card"><div className="stat-card-value">{fileMetadata.formattedSize}</div><div className="stat-card-label">File Size</div></div>
                                    <div className="stat-card"><div className="stat-card-value">{fileMetadata.format.split(' ')[0]}</div><div className="stat-card-label">Access Format</div></div>
                                    <div className="stat-card"><div className="stat-card-value">{fileMetadata.lastModified}</div><div className="stat-card-label">Last Modified</div></div>
                                </div>
                            )}

                            {/* ── Second half of a split application ── */}
                            {companionFile ? (
                                <div style={{ marginTop:'1.25rem', padding:'0.875rem 1rem', background:'#fff', border:'1.5px solid #C7D2FE', borderRadius:12, display:'flex', alignItems:'center', justifyContent:'space-between', gap:'1rem', flexWrap:'wrap' }}>
                                    <div>
                                        <div style={{ fontSize:'0.72rem', fontWeight:700, color:'#4F46E5', letterSpacing:'0.04em' }}>SECOND FILE (merged with the first)</div>
                                        <div style={{ fontSize:'0.9rem', fontWeight:700, color:'#15133A' }}>{companionMetadata?.name}</div>
                                        <div style={{ fontSize:'0.8rem', color:'#6B6B8A' }}>{companionMetadata?.formattedSize} • {companionMetadata?.format}</div>
                                    </div>
                                    <button onClick={handleRemoveCompanion} style={{ display:'inline-flex', alignItems:'center', gap:'0.375rem', padding:'0.375rem 0.875rem', borderRadius:8, fontSize:'0.8rem', fontWeight:600, background:'#fff', border:'1.5px solid #C7D2FE', color:'#15133A', cursor:'pointer' }}>
                                        <XIcon/> Remove
                                    </button>
                                </div>
                            ) : (
                                <button onClick={() => companionInputRef.current?.click()}
                                    style={{ marginTop:'1.25rem', width:'100%', padding:'0.75rem 1rem', borderRadius:12, border:'1.5px dashed #A5B4FC', background:'#fff', color:'#4F46E5', fontSize:'0.85rem', fontWeight:700, cursor:'pointer' }}>
                                    + Add the other half of a split application (front-end or back-end)
                                </button>
                            )}

                            <div className="alert alert-info" style={{ marginTop:'1.5rem', marginBottom:0 }}>
                                <strong>Note:</strong> {companionFile
                                    ? 'Both files are uploaded together; MS Access on the server detects which one holds the data and imports the other half into it before conversion.'
                                    : 'For split databases, add the second file as well — or select a single file whose linked backend tables the converter auto-detects.'}
                            </div>
                        </div>
                    )}
                  </div>
                  {renderScopePanel()}
                </div>
            )}

            {/* ══════════ LOCAL DIRECT MODE ══════════ */}
            {sourceMode === 'local' && (
                <>
                    {capability === null && (
                        <div className="alert alert-info" style={{ marginBottom:'1.5rem' }}>
                            <div style={{ display:'flex', alignItems:'center', gap:'0.75rem' }}>
                                <div className="spinner" style={{ width:20, height:20, borderWidth:2 }}/><span>Checking for MS Access on the converter machine...</span>
                            </div>
                        </div>
                    )}
                    {capability && !capability.available && (
                        <div className="alert alert-warning" style={{ marginBottom:'1.5rem' }}>
                            <strong>MS Access COM automation not detected.</strong>
                            <div style={{ marginTop:'0.5rem', fontSize:'0.875rem' }}>{capability.reason}</div>
                            <div style={{ marginTop:'0.5rem', fontSize:'0.875rem' }}>You can still pick a database below, but extraction will fail unless MS Access is available.</div>
                        </div>
                    )}
                    {capability?.available && (
                        <div className="alert alert-success" style={{ marginBottom:'1.5rem' }}>
                            <strong>MS Access detected</strong>
                            {capability.access_version && ` (version ${capability.access_version})`}
                            {capability.access_running ? ' — currently running.' : ' — installed and available.'}
                        </div>
                    )}
                    {localError && <div className="alert alert-danger" style={{ marginBottom:'1.5rem' }}>{localError}</div>}
                    {sources.errors?.map((e,i) => <div key={i} className="alert alert-warning" style={{ marginBottom:'1rem' }}>{e}</div>)}

                    {capability !== null && (
                        <>
                            {sources.open?.length > 0 && (
                                <div style={{ marginBottom:'1.5rem' }}>
                                    <h4 style={{ fontSize:'0.875rem', fontWeight:600, marginBottom:'0.75rem', color:'#15133A' }}>Currently open in MS Access</h4>
                                    {sources.open.map((s,i) => renderSourceRow(s,`open-${i}`))}
                                </div>
                            )}
                            <div style={{ marginBottom:'1.5rem' }}>
                                <div style={{ display:'flex', alignItems:'center', justifyContent:'space-between', marginBottom:'0.75rem' }}>
                                    <h4 style={{ fontSize:'0.875rem', fontWeight:600, color:'#15133A' }}>Recently opened in MS Access</h4>
                                    <button className="btn btn-secondary btn-sm" onClick={refreshSources} disabled={loadingSources}>{loadingSources ? 'Refreshing...' : '↻ Refresh'}</button>
                                </div>
                                {loadingSources && sources.recent.length === 0
                                    ? <p style={{ fontSize:'0.8125rem', color:'#6B6B8A' }}>Looking for databases...</p>
                                    : sources.recent?.length > 0
                                        ? sources.recent.map((s,i) => renderSourceRow(s,`recent-${i}`))
                                        : <p style={{ fontSize:'0.8125rem', color:'#6B6B8A' }}>No recent databases found. Enter a full path below instead.</p>
                                }
                            </div>
                            <div style={{ marginBottom:'1.5rem' }}>
                                <h4 style={{ fontSize:'0.875rem', fontWeight:600, marginBottom:'0.75rem', color:'#15133A' }}>Or enter a full path on the converter machine</h4>
                                <div style={{ display:'flex', gap:'0.5rem', flexWrap:'wrap' }}>
                                    <input type="text" className="form-control" placeholder="C:\path\to\YourDatabase.accdb" value={manualPath}
                                        onChange={e => setManualPath(e.target.value)}
                                        onKeyDown={e => { if (e.key==='Enter' && manualPath.trim()) selectLocalPath(manualPath.trim()); }}
                                        style={{ flex:1, minWidth:260 }}/>
                                    <button className="btn btn-primary" onClick={() => selectLocalPath(manualPath.trim())} disabled={validating || !manualPath.trim()}>
                                        {validating ? 'Checking...' : 'Validate'}
                                    </button>
                                </div>
                            </div>
                        </>
                    )}

                    {localSource && (
                        <div style={{ background:'#F8FAFC', border:'1.5px solid var(--color-success)', borderRadius:16, padding:'1.5rem' }}>
                            <div style={{ display:'flex', alignItems:'flex-start', justifyContent:'space-between', gap:'1rem', flexWrap:'wrap' }}>
                                <div style={{ display:'flex', alignItems:'center', gap:'1rem' }}>
                                    <div style={{ fontSize:'3rem' }}>{localSource.extension==='.accdb' ? '🗃️' : '📄'}</div>
                                    <div style={{ minWidth:0 }}>
                                        <h3 style={{ fontSize:'1rem', fontWeight:700, color:'#15133A' }}>{localSource.name}</h3>
                                        <p style={{ color:'#6B6B8A', fontSize:'0.85rem', marginTop:2 }}>{localSource.formatted_size} • {localSource.format}</p>
                                        <p style={{ color:'#6B6B8A', fontSize:'0.75rem', wordBreak:'break-all', marginTop:2 }}>{localSource.path}</p>
                                    </div>
                                </div>
                                <button onClick={() => { actions.setLocalSource(null); setLocalError(null); }}
                                    style={{ display:'inline-flex', alignItems:'center', gap:'0.375rem', padding:'0.375rem 0.875rem', borderRadius:8, fontSize:'0.8rem', fontWeight:600, background:'#fff', border:'1.5px solid #C7D2FE', color:'#15133A', cursor:'pointer' }}>
                                    <XIcon/> Remove
                                </button>
                            </div>
                            <div className="grid grid-3" style={{ marginTop:'1.5rem', paddingTop:'1.5rem', borderTop:'1px solid #C7D2FE' }}>
                                <div className="stat-card"><div className="stat-card-value">{localSource.formatted_size}</div><div className="stat-card-label">File Size</div></div>
                                <div className="stat-card"><div className="stat-card-value">{localSource.format.split(' ')[0]}</div><div className="stat-card-label">Access Format</div></div>
                                <div className="stat-card"><div className="stat-card-value">{localSource.last_modified?.split(' ')[0]}</div><div className="stat-card-label">Last Modified</div></div>
                            </div>
                            {localSource.warnings?.map((w,i) => <div key={i} className="alert alert-warning" style={{ marginTop:'1rem' }}>{w}</div>)}
                            <div className="alert alert-info" style={{ marginTop:'1rem', marginBottom:0 }}>
                                <strong>Your database is not modified.</strong> The converter copies it into its own workspace and reads the copy.
                            </div>
                        </div>
                    )}
                </>
            )}
        </div>
    );
}
