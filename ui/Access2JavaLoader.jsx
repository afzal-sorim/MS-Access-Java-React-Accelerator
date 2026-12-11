import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Clock } from 'lucide-react';

const getDefaultStages = (frontendFramework) => {
  const isAngular = String(frontendFramework || '').trim().toLowerCase() === 'angular';
  return [
    { num: 1, title: 'Engine Init', description: 'Initializing code generation engine...', minPct: 0, maxPct: 15 },
    { num: 2, title: 'Access AST', description: 'Parsing Access database objects and VBA AST...', minPct: 15, maxPct: 33 },
    { num: 3, title: 'Spring API', description: 'Generating Spring Boot backend controllers & services...', minPct: 33, maxPct: 52 },
    { num: 4, title: isAngular ? 'Angular UI' : 'React UI', description: isAngular ? 'Generating Angular 19 standalone components & routing...' : 'Generating React 19 pages, forms & components...', minPct: 52, maxPct: 72 },
    { num: 5, title: 'SQL & JPA', description: 'Generating PostgreSQL database schema & JPA entities...', minPct: 72, maxPct: 90 },
    { num: 6, title: 'Verification', description: 'Validating build & running strict type checks...', minPct: 90, maxPct: 100 },
  ];
};

export default function Access2JavaLoader({ isVisible = true, ...props }) {
  if (!isVisible) return null;
  return <Access2JavaLoaderInner {...props} />;
}

function Access2JavaLoaderInner({
  databaseName = 'Database.accdb',
  jobId = '5a30d050',
  isComplete = false,
  customStages = null,
  frontendFramework = 'react',
  progressPercent = null,
  statusText = null,
  elapsedLabel = null,
  completionMessage = 'Modernization complete. Solution Explorer is ready.',
  fullScreen = false,
}) {
  const [percentage, setPercentage] = useState(
    typeof progressPercent === 'number' && progressPercent > 0 ? progressPercent : 1
  );
  const [currentStepIdx, setCurrentStepIdx] = useState(0);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const startTimeRef = useRef(Date.now());

  const stageItems = useMemo(() => {
    if (customStages) {
      return customStages.map((st, i) => ({
        num: i + 1,
        title: st.shortTitle || st.label.split(/[&,.]/)[0].trim(),
        minPct: (i / customStages.length) * 100,
        maxPct: ((i + 1) / customStages.length) * 100,
        description: st.label,
      }));
    }
    const defs = getDefaultStages(frontendFramework);
    return defs.map((st, i) => ({
      num: i + 1,
      title: st.title,
      minPct: st.minPct,
      maxPct: st.maxPct,
      description: st.description,
    }));
  }, [customStages, frontendFramework]);

  useEffect(() => {
    if (isComplete) {
      setPercentage(100);
      setCurrentStepIdx(stageItems.length - 1);
    } else if (typeof progressPercent === 'number' && progressPercent > 0) {
      setPercentage(Math.min(100, Math.max(1, Math.round(progressPercent))));
    } else {
      setPercentage(85);
    }
  }, [isComplete, progressPercent, stageItems.length]);

  useEffect(() => {
    let idx = 0;
    for (let i = 0; i < stageItems.length; i++) {
      if (percentage >= stageItems[i].minPct) idx = i;
    }
    setCurrentStepIdx(Math.min(idx, stageItems.length - 1));
  }, [percentage, stageItems]);

  const currentStage = stageItems[currentStepIdx] || stageItems[0];
  const pct = Math.min(100, Math.max(0, Math.round(percentage)));

  // Semicircle arc geometry (radius = 120, circumference of semicircle = pi * 120)
  const radius = 120;
  const arcLength = Math.PI * radius;
  const dashOffset = arcLength * (1 - pct / 100);

  // Morph opacities tied to 0% -> 100%
  const dbOpacity = Math.max(0, 1 - pct / 55);
  const orbitOpacity = pct > 10 && pct < 92 ? Math.sin(((pct - 10) / 82) * Math.PI) : 0;
  const cupOpacity = Math.min(1, Math.max(0, (pct - 45) / 50));

  return (
    <div
      style={{
        width: '100%',
        minHeight: fullScreen ? '100vh' : 'calc(100vh - 130px)',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'space-between',
        background:
          'radial-gradient(circle at 15% 15%, rgba(249, 115, 22, 0.08) 0%, transparent 40%), radial-gradient(circle at 85% 20%, rgba(6, 182, 212, 0.1) 0%, transparent 45%), linear-gradient(180deg, #f8fafc 0%, #f1f5f9 100%)',
        borderRadius: fullScreen ? '0' : '22px',
        border: fullScreen ? 'none' : '1px solid #e2e8f0',
        padding: '1.75rem 2.25rem',
        boxSizing: 'border-box',
        fontFamily: 'Inter, system-ui, -apple-system, sans-serif',
        boxShadow: '0 20px 50px rgba(15, 23, 42, 0.06)',
      }}
    >
      <style>{`
        @keyframes a2jOrbitSpin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
        @keyframes a2jSteamRise {
          0% { transform: translateY(4px); opacity: 0.25; }
          50% { transform: translateY(-3px); opacity: 0.95; }
          100% { transform: translateY(-8px); opacity: 0.15; }
        }
      `}</style>

      {/* 1. Card Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <span
            style={{
              fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace',
              fontSize: '11px',
              fontWeight: 700,
              letterSpacing: '0.14em',
              textTransform: 'uppercase',
              color: '#64748B',
            }}
          >
            PIPELINE TELEMETRY
          </span>
          <span style={{ fontSize: '0.78rem', fontWeight: 600, color: '#475569' }}>
            • {databaseName} ({String(jobId).slice(0, 8)})
          </span>
        </div>

        <span
          style={{
            padding: '0.35rem 0.9rem',
            borderRadius: '9999px',
            background: '#EEF2FF',
            border: '1px solid #C7D2FE',
            color: '#4F46E5',
            fontSize: '0.78rem',
            fontWeight: 700,
          }}
        >
          {isComplete ? `Stage ${stageItems.length} of ${stageItems.length}` : `Stage ${currentStepIdx + 1} of ${stageItems.length}`}
        </span>
      </div>

      {/* 2 & 3. Semicircle Radial Progress Gauge + Center Morphing Icon */}
      <div
        style={{
          flex: '1 1 auto',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          padding: '1rem 0',
        }}
      >
        <div style={{ position: 'relative', width: '100%', maxWidth: '360px' }}>
          <svg viewBox="0 0 300 175" style={{ width: '100%', height: 'auto', overflow: 'visible' }}>
            <defs>
              <linearGradient id="a2jArcGrad" x1="0%" y1="100%" x2="100%" y2="100%">
                <stop offset="0%" stopColor="#F97316" />
                <stop offset="50%" stopColor="#4F46E5" />
                <stop offset="100%" stopColor="#06B6D4" />
              </linearGradient>
              <radialGradient id="a2jCenterGlow" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stopColor="#EEF2FF" stopOpacity="0.95" />
                <stop offset="65%" stopColor="#E0E7FF" stopOpacity="0.35" />
                <stop offset="100%" stopColor="#FFFFFF" stopOpacity="0" />
              </radialGradient>
            </defs>

            {/* Soft radial-glow circular backdrop */}
            <circle cx="150" cy="128" r="70" fill="url(#a2jCenterGlow)" />

            {/* Background Track */}
            <path
              d="M 30 148 A 120 120 0 0 1 270 148"
              fill="none"
              stroke="#E2E8F0"
              strokeWidth="14"
              strokeLinecap="round"
            />

            {/* Active Progress Arc */}
            <path
              d="M 30 148 A 120 120 0 0 1 270 148"
              fill="none"
              stroke="url(#a2jArcGrad)"
              strokeWidth="14"
              strokeLinecap="round"
              strokeDasharray={arcLength}
              strokeDashoffset={dashOffset}
              style={{ transition: 'stroke-dashoffset 0.6s cubic-bezier(0.4, 0, 0.2, 1)' }}
            />

            {/* Endpoint Labels */}
            <text x="30" y="170" textAnchor="middle" fill="#F97316" fontSize="12" fontWeight="800" fontFamily="monospace">
              0%
            </text>
            <text x="270" y="170" textAnchor="middle" fill="#0891B2" fontSize="12" fontWeight="800" fontFamily="monospace">
              100%
            </text>

            {/* Center Morphing Icon Group */}
            <g transform="translate(150, 122)">
              {/* Orbital Transformation Ring (peaks around 50%) */}
              <g style={{ opacity: orbitOpacity, transition: 'opacity 0.6s ease' }}>
                <g style={{ transformOrigin: '0px 0px', animation: 'a2jOrbitSpin 6s linear infinite' }}>
                  <ellipse cx="0" cy="0" rx="44" ry="18" fill="none" stroke="#4F46E5" strokeWidth="2" strokeDasharray="8 6" />
                  <circle cx="44" cy="0" r="3.5" fill="#06B6D4" />
                  <circle cx="-44" cy="0" r="3.5" fill="#F97316" />
                </g>
              </g>

              {/* 0%: Stacked 3-tier Amber/Orange MS Access DB Cylinder */}
              <g style={{ opacity: dbOpacity, transition: 'opacity 0.6s ease' }}>
                <ellipse cx="0" cy="-16" rx="22" ry="7" fill="#F59E0B" />
                <path d="M-22 -16 v10 c0 3.8 9.8 7 22 7 s22 -3.2 22 -7 v-10" fill="#F97316" />
                <ellipse cx="0" cy="-6" rx="22" ry="7" fill="#FBBF24" />
                <path d="M-22 -2 v10 c0 3.8 9.8 7 22 7 s22 -3.2 22 -7 v-10" fill="#EA580C" />
                <ellipse cx="0" cy="8" rx="22" ry="7" fill="#F59E0B" />
                <path d="M-22 12 v10 c0 3.8 9.8 7 22 7 s22 -3.2 22 -7 v-10" fill="#C2410C" />
              </g>

              {/* 100%: Royal-Blue Java Coffee Cup + Two-Tone Saucer + 3 Wavy Steam Lines */}
              <g style={{ opacity: cupOpacity, transition: 'opacity 0.6s ease' }}>
                {/* 3 Gently Rising Wavy Steam Lines */}
                <path
                  d="M-10 -22 Q-14 -30 -8 -36 T-10 -46"
                  fill="none"
                  stroke="#F97316"
                  strokeWidth="2.4"
                  strokeLinecap="round"
                  style={{ animation: 'a2jSteamRise 4s ease-in-out infinite' }}
                />
                <path
                  d="M0 -24 Q4 -32 -2 -38 T0 -48"
                  fill="none"
                  stroke="#06B6D4"
                  strokeWidth="2.4"
                  strokeLinecap="round"
                  style={{ animation: 'a2jSteamRise 4s ease-in-out 0.7s infinite' }}
                />
                <path
                  d="M10 -22 Q14 -30 8 -36 T10 -46"
                  fill="none"
                  stroke="#64748B"
                  strokeWidth="2.4"
                  strokeLinecap="round"
                  style={{ animation: 'a2jSteamRise 4s ease-in-out 1.4s infinite' }}
                />

                {/* Cup Body & Right Handle */}
                <path d="M-18 -14 H18 V4 C18 14 10 20 0 20 C-10 20 -18 14 -18 4 Z" fill="#2563EB" />
                <path d="M18 -10 H24 C28 -10 30 -6 30 -2 C30 2 28 6 24 6 H18" fill="none" stroke="#2563EB" strokeWidth="4" strokeLinecap="round" />

                {/* Two-Tone Cyan & Orange Saucer */}
                <ellipse cx="0" cy="23" rx="28" ry="5" fill="#06B6D4" />
                <ellipse cx="0" cy="25" rx="22" ry="3.5" fill="#F97316" />
              </g>
            </g>
          </svg>
        </div>

        {/* Status Message */}
        <p style={{ margin: '0.75rem 0 1rem 0', fontSize: '0.95rem', fontWeight: 600, color: '#334155', textAlign: 'center' }}>
          {isComplete ? completionMessage : (statusText || currentStage.description)}
        </p>

        {/* 4. Bottom Telemetry Pill Row */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.75rem', marginBottom: '1.5rem' }}>
          <span
            style={{
              padding: '0.38rem 0.95rem',
              borderRadius: '9999px',
              background: '#EEF2FF',
              border: '1px solid #C7D2FE',
              color: '#4F46E5',
              fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace',
              fontSize: '0.85rem',
              fontWeight: 700,
              fontVariantNumeric: 'tabular-nums',
            }}
          >
            {pct}%
          </span>
        </div>

        {/* 5. Animated Stage Stepper Cards (enabled as the curve progresses) */}
        <div
          style={{
            width: '100%',
            maxWidth: '760px',
            display: 'grid',
            gridTemplateColumns: `repeat(${Math.min(stageItems.length, 6)}, minmax(0, 1fr))`,
            gap: '0.6rem',
          }}
        >
          {stageItems.map((st, idx) => {
            const isDone = isComplete || pct >= st.maxPct;
            const isActive = !isComplete && !isDone && pct >= st.minPct;
            return (
              <div
                key={st.num}
                style={{
                  padding: '0.65rem 0.45rem',
                  borderRadius: '14px',
                  textAlign: 'center',
                  background: isActive
                    ? 'linear-gradient(135deg, #4F46E5, #7C3AED)'
                    : isDone
                    ? '#EEF2FF'
                    : '#FFFFFF',
                  border: isActive
                    ? '1px solid #6366F1'
                    : isDone
                    ? '1px solid #C7D2FE'
                    : '1px solid #E2E8F0',
                  color: isActive ? '#FFFFFF' : isDone ? '#4338CA' : '#64748B',
                  boxShadow: isActive
                    ? '0 10px 22px rgba(79, 70, 229, 0.3)'
                    : isDone
                    ? '0 4px 12px rgba(79, 70, 229, 0.1)'
                    : '0 2px 6px rgba(15, 23, 42, 0.03)',
                  transform: isActive ? 'translateY(-3px) scale(1.03)' : 'translateY(0) scale(1)',
                  opacity: isActive || isDone ? 1 : 0.65,
                  transition: 'all 0.4s cubic-bezier(0.22, 1, 0.36, 1)',
                }}
              >
                <div style={{ fontSize: '0.7rem', fontWeight: 800, marginBottom: '0.15rem', opacity: isActive ? 0.95 : 0.8 }}>
                  {isDone ? '✓' : `0${st.num}`}
                </div>
                <div style={{ fontSize: '0.74rem', fontWeight: 700, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                  {st.title}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
