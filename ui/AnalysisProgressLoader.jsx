import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Coffee, Timer } from 'lucide-react';
import './AnalysisProgressLoader.css';

export default function AnalysisProgressLoader({
  databaseName = 'Database.accdb',
  isComplete = false,
  onDurationRecorded = null,
}) {
  const [percentage, setPercentage] = useState(12);
  const [currentStepIdx, setCurrentStepIdx] = useState(0);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const elapsedSecondsRef = useRef(0);
  const onDurationRecordedRef = useRef(onDurationRecorded);

  const stages = useMemo(() => [
    { label: `Reading database binary catalog (${databaseName})...`, targetPct: 20 },
    { label: 'Extracting relational tables & schema definitions...', targetPct: 40 },
    { label: 'Parsing SQL queries & join expressions...', targetPct: 60 },
    { label: 'Analyzing UI forms & report layouts...', targetPct: 75 },
    { label: 'Inspecting VBA business logic & procedures...', targetPct: 88 },
    { label: 'Building dependency graph & finalizing discovery...', targetPct: 100 },
  ], [databaseName]);

  useEffect(() => {
    elapsedSecondsRef.current = elapsedSeconds;
  }, [elapsedSeconds]);

  useEffect(() => {
    onDurationRecordedRef.current = onDurationRecorded;
  }, [onDurationRecorded]);

  useEffect(() => () => {
    if (typeof onDurationRecordedRef.current === 'function' && elapsedSecondsRef.current > 0) {
      const secs = elapsedSecondsRef.current;
      const h = String(Math.floor(secs / 3600)).padStart(2, '0');
      const m = String(Math.floor((secs % 3600) / 60)).padStart(2, '0');
      const s = String(secs % 60).padStart(2, '0');
      onDurationRecordedRef.current(`${h}:${m}:${s}`);
    }
  }, []);

  useEffect(() => {
    const startTime = Date.now();
    const interval = setInterval(() => {
      const elapsedSec = Math.floor((Date.now() - startTime) / 1000);
      setElapsedSeconds(elapsedSec);

      if (isComplete) {
        setPercentage(100);
        setCurrentStepIdx(stages.length - 1);
        return;
      }

      const newPercentage = Math.min(95, Math.round(12 + 83 * (1 - Math.exp(-elapsedSec / 16))));
      setPercentage(newPercentage);

      let stepIndex = 0;
      for (let index = 0; index < stages.length; index += 1) {
        if (newPercentage >= stages[index].targetPct) stepIndex = index;
      }
      setCurrentStepIdx(stepIndex);
    }, 100);

    return () => clearInterval(interval);
  }, [isComplete, stages]);

  const minutes = String(Math.floor(elapsedSeconds / 60)).padStart(2, '0');
  const seconds = String(elapsedSeconds % 60).padStart(2, '0');

  return (
    <div className="a2j-analysis-loader-overlay">
      <section className="a2j-analysis-loader-card" aria-label="Database analysis progress">
        <div className="a2j-analysis-loader-orbit" aria-hidden="true">
          <span />
          <Coffee size={34} strokeWidth={1.6} />
        </div>
        <div className="a2j-analysis-loader-brand">
          <h1><span>access</span><strong>2Java</strong></h1>
          <i />
          <p>Migrate. Modernize. Future-ready.</p>
        </div>
        <div className="a2j-analysis-loader-progress">
          <div className="a2j-analysis-loader-progress-labels">
            <span>Stage {currentStepIdx + 1} of {stages.length}</span>
            <strong>{percentage}%</strong>
          </div>
          <div
            className="a2j-analysis-loader-track"
            role="progressbar"
            aria-valuenow={percentage}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-label="Analysis completion"
          >
            <div style={{ width: `${percentage}%` }} />
          </div>
        </div>
        <p className="a2j-analysis-loader-status" role="status" aria-live="polite">
          {stages[currentStepIdx]?.label}
        </p>
        <span className="a2j-analysis-loader-timer">
          <Timer size={14} aria-hidden="true" />
          {minutes}:{seconds}
        </span>
      </section>
    </div>
  );
}
