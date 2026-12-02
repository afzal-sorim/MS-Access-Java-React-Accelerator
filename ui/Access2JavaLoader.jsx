import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  Blocks,
  Check,
  Circle,
  Cpu,
  Database,
  Layout,
  ShieldCheck,
  Sparkles,
  Table2,
  Timer,
} from 'lucide-react';
import './Access2JavaLoader.css';

const ANALYSIS_CARDS = [
  { title: 'Engine Init', icon: Sparkles },
  { title: 'Tables & Queries', icon: Database },
  { title: 'Relationships', icon: Table2 },
  { title: 'Forms & Reports', icon: Layout },
  { title: 'VBA & Macros', icon: Cpu },
  { title: 'Discovery', icon: ShieldCheck },
];
const PIPELINE_CARD_TITLES = ['Engine Init', 'Schema Mapping', 'SQL & JPA', 'Spring API', 'React UI', 'Build & Package'];

export default function Access2JavaLoader({ isVisible = true, ...props }) {
  if (!isVisible) return null;
  return <Access2JavaLoaderInner {...props} />;
}

function Access2JavaLoaderInner({
  databaseName = 'Database.accdb',
  fileSize,
  jobId,
  scannedData = null,
  isComplete = false,
  onDurationRecorded = null,
  customStages = null,
  estimatedTimeSeconds = null,
  progressPercent = null,
  statusText = null,
  elapsedLabel = null,
  durationHint = null,
  completionMessage = 'Analysis complete. Discovery results are ready.',
  logTitle = 'access2java-analysis.log',
  fullScreen = false,
}) {
  const [percentage, setPercentage] = useState(
    typeof progressPercent === 'number' ? progressPercent : estimatedTimeSeconds ? 0 : 12,
  );
  const [currentStepIdx, setCurrentStepIdx] = useState(0);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [logEntries, setLogEntries] = useState([]);
  const elapsedSecondsRef = useRef(0);
  const onDurationRecordedRef = useRef(onDurationRecorded);
  const progressPercentRef = useRef(progressPercent);
  const startTimeRef = useRef(Date.now());

  const dynamicStages = useMemo(() => [
    { label: `Reading database binary catalog (${databaseName})...`, category: 'Engine Bootstrap', targetPct: 20 },
    { label: 'Extracting relational tables & schema definitions...', category: 'Tables & Queries', targetPct: 40 },
    { label: 'Parsing SQL queries & join expressions...', category: 'Relationships & SQL', targetPct: 60 },
    { label: 'Analyzing UI forms & report layouts...', category: 'Forms & Reports', targetPct: 75 },
    { label: 'Inspecting VBA business logic & procedures...', category: 'VBA & Macros', targetPct: 88 },
    { label: 'Building dependency graph & finalizing discovery...', category: 'Discovery Summary', targetPct: 100 },
  ], [databaseName]);
  const activeStages = customStages || dynamicStages;
  const stageCards = customStages
    ? customStages.map((stage, index) => ({
        title: stage.shortTitle || PIPELINE_CARD_TITLES[index] || stage.label.split(/[&,.]/)[0].trim(),
        icon: ANALYSIS_CARDS[index % ANALYSIS_CARDS.length].icon,
      }))
    : ANALYSIS_CARDS;
  const activeStagesRef = useRef(activeStages);

  useEffect(() => {
    activeStagesRef.current = activeStages;
  }, [activeStages]);

  useEffect(() => {
    progressPercentRef.current = progressPercent;
  }, [progressPercent]);

  const discoveredObjectCount = useMemo(() => {
    if (!scannedData) return 0;
    return ['tables', 'queries', 'forms', 'reports', 'vba', 'macros', 'dependencies']
      .reduce((total, key) => {
        const category = scannedData[key];
        const count = Number(category?.count);
        return total + (Number.isFinite(count) && count > 0
          ? count
          : Array.isArray(category?.items) ? category.items.length : 0);
      }, 0);
  }, [scannedData]);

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
    const interval = setInterval(() => {
      const stages = activeStagesRef.current;
      const elapsedSec = Math.floor((Date.now() - startTimeRef.current) / 1000);
      setElapsedSeconds(elapsedSec);

      if (isComplete) {
        setPercentage(100);
        setCurrentStepIdx(stages.length - 1);
        return;
      }

      const progressValue = progressPercentRef.current !== null
        ? progressPercentRef.current
        : estimatedTimeSeconds
          ? Math.min(99, (elapsedSec / estimatedTimeSeconds) * 100)
          : 12 + 83 * (1 - Math.exp(-elapsedSec / 16));
      const newPercentage = Math.min(
        progressPercentRef.current !== null ? 99 : estimatedTimeSeconds ? 99 : 95,
        Math.max(0, Math.round(progressValue)),
      );
      setPercentage(newPercentage);

      let stepIndex = 0;
      for (let index = 0; index < stages.length; index += 1) {
        const target = stages[index].targetPct || ((index + 1) / stages.length * 100);
        if (newPercentage >= target) stepIndex = index;
      }
      setCurrentStepIdx(Math.min(stepIndex, stages.length - 1));
    }, 100);

    return () => clearInterval(interval);
  }, [isComplete, activeStages.length, estimatedTimeSeconds]);

  const currentStage = activeStages[currentStepIdx] || activeStages[0];

  useEffect(() => {
    if (!currentStage) return;
    const minutes = String(Math.floor(elapsedSeconds / 60)).padStart(2, '0');
    const seconds = String(elapsedSeconds % 60).padStart(2, '0');
    const tenths = Math.floor((Date.now() % 1000) / 100);
    const prefix = isComplete ? 'DONE' : customStages ? 'PIPELINE' : 'ANALYSIS';
    const message = isComplete
      ? completionMessage
      : statusText || currentStage.label;
    const id = `${prefix}-${currentStepIdx}-${isComplete}-${message}`;

    setLogEntries((entries) => {
      const nextEntry = `[${minutes}:${seconds}.${tenths}] [${prefix}] ${message}`;
      if (entries[entries.length - 1]?.id === id) return entries;
      return [...entries, { id, message: nextEntry }].slice(-4);
    });
  }, [currentStage, currentStepIdx, elapsedSeconds, isComplete, customStages, statusText, completionMessage]);

  const formatTimer = (secs) => {
    const mm = String(Math.floor(secs / 60)).padStart(2, '0');
    const ss = String(secs % 60).padStart(2, '0');
    return `${mm}:${ss}`;
  };

  const objectSummary = discoveredObjectCount > 0
    ? `${discoveredObjectCount} objects discovered`
    : customStages ? 'Modernization in progress' : 'Scanning Access objects';

  return (
    <div className={`a2j-loader-overlay${fullScreen ? ' a2j-loader-overlay-fullscreen' : ''}`}>
      <div className="a2j-loader-card">
        <header className="a2j-loader-header">
          <div className="a2j-loader-context">
            <span className="a2j-loader-pill a2j-loader-job-pill">
              <span className="a2j-loader-live-dot" />
              <span>{jobId ? 'Job' : 'Analysis'}</span>
              {jobId && <strong>{String(jobId).slice(0, 8)}</strong>}
            </span>
            <span className="a2j-loader-pill a2j-loader-file-pill">
              <Database size={14} aria-hidden="true" />
              <span className="a2j-loader-file-name">{databaseName}</span>
              {fileSize && <span className="a2j-loader-file-size">{fileSize}</span>}
            </span>
          </div>
          <span className="a2j-loader-pill a2j-loader-objects-pill">
            <Cpu size={14} aria-hidden="true" />
            {objectSummary}
          </span>
        </header>

        <div className="a2j-loader-brand">
          <div className="a2j-loader-flow" aria-hidden="true">
            <div className="a2j-loader-endpoint a2j-loader-source">
              <Database size={23} />
              <span className="a2j-loader-endpoint-tag">ACCESS</span>
              <small>Legacy DB</small>
            </div>
            <div className="a2j-loader-stream a2j-loader-stream-in"><i /><i /><i /></div>
            <div className="a2j-loader-orbit">
              <span className="a2j-loader-orbit-halo" />
              <svg viewBox="0 0 120 120" role="presentation">
                <circle cx="60" cy="60" r="54" className="a2j-loader-orbit-track" />
                <circle cx="60" cy="60" r="54" className="a2j-loader-orbit-arc" />
                <circle cx="60" cy="6" r="4" className="a2j-loader-orbit-node" />
                <circle cx="60" cy="60" r="38" className="a2j-loader-orbit-core" />
                <path d="M47 48h24v10a12 12 0 0 1-24 0V48Zm24 4h4a5 5 0 0 1 0 10h-4M45 75c8 3 22 3 30 0M49 79c6 2 16 2 22 0" className="a2j-loader-cup" />
                <path d="M54 43c-2-4 2-6 0-10m6 8c-2-4 2-6 0-10m6 12c-2-4 2-6 0-10" className="a2j-loader-steam" />
              </svg>
            </div>
            <div className="a2j-loader-stream a2j-loader-stream-out"><i /><i /><i /></div>
            <div className="a2j-loader-endpoint a2j-loader-target">
              <Blocks size={23} />
              <span className="a2j-loader-endpoint-tag">SPRING + UI</span>
              <small>Modern Stack</small>
            </div>
          </div>
          <div className="a2j-loader-wordmark">
            <h1><span>access</span><strong>2Java</strong></h1>
            <span className="a2j-loader-underline" />
            <p>Migrate. Modernize. Future-ready.</p>
          </div>
        </div>

        <section className="a2j-loader-progress-section" aria-label="Analysis progress">
          <div className="a2j-loader-progress-labels">
            <div>
              <span className="a2j-loader-stage-indicator">
                {isComplete ? `Completed · ${activeStages.length} of ${activeStages.length}` : `Stage ${currentStepIdx + 1} of ${activeStages.length}`}
              </span>
              <span className="a2j-loader-stage-category">{currentStage?.category || (isComplete ? 'Discovery ready' : 'Analyzing application')}</span>
            </div>
            <strong className="a2j-loader-percentage-indicator">{percentage}%</strong>
          </div>
          <div
            className="a2j-loader-progress-track"
            role="progressbar"
            aria-valuenow={percentage}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-label="Analysis completion"
          >
            <div className="a2j-loader-progress-fill" style={{ width: `${percentage}%` }}>
              <span />
            </div>
          </div>
          <div className={`a2j-loader-status-row${isComplete ? ' is-complete' : ''}`} role="status" aria-live="polite">
            <span className="a2j-loader-status-dot">{isComplete ? <Check size={10} /> : <Circle size={8} />}</span>
            <p>{isComplete ? completionMessage : statusText || currentStage?.label}</p>
            <span className="a2j-loader-timer-pill"><Timer size={14} aria-hidden="true" />{elapsedLabel || formatTimer(elapsedSeconds)}</span>
            {durationHint && <span className="a2j-loader-duration-hint">{durationHint}</span>}
          </div>
        </section>

        <section className="a2j-loader-stages" aria-label="Analysis stages">
          {stageCards.map((stage, index) => {
            const StageIcon = stage.icon;
            const isDone = isComplete || index < currentStepIdx;
            const isActive = !isComplete && index === currentStepIdx;
            const stageStart = index === 0
              ? 0
              : activeStages[index].targetPct || (index / activeStages.length * 100);
            const stageEnd = activeStages[index + 1]?.targetPct || ((index + 1) / activeStages.length * 100);
            const stageProgress = Math.min(100, Math.max(0, ((percentage - stageStart) / (stageEnd - stageStart)) * 100));
            return (
              <div
                className={`a2j-loader-stage-card${isDone ? ' is-done' : ''}${isActive ? ' is-active' : ''}`}
                key={`${stage.title}-${index}`}
                aria-current={isActive ? 'step' : undefined}
              >
                <span className="a2j-loader-stage-check">
                  {isDone ? <Check size={12} /> : <StageIcon size={12} />}
                </span>
                <span className="a2j-loader-stage-title">{stage.title}</span>
                <StageIcon className="a2j-loader-stage-icon" size={14} aria-hidden="true" />
                <span className="a2j-loader-stage-bar"><i style={{ width: isDone ? '100%' : isActive ? `${stageProgress}%` : '0%' }} /></span>
              </div>
            );
          })}
        </section>

        <section className="a2j-loader-console" aria-label="Live analysis activity">
          <div className="a2j-loader-console-header">
            <span className="a2j-loader-console-title">
              <i /><i /><i />
              <strong>{logTitle}</strong>
            </span>
            <span>{customStages ? `${percentage}% complete` : `${discoveredObjectCount} objects found`}</span>
          </div>
          <div className="a2j-loader-console-feed" aria-live="polite">
            {logEntries.map((entry) => <p key={entry.id}>{entry.message}</p>)}
          </div>
        </section>
      </div>
    </div>
  );
}
