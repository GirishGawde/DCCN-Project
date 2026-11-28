// components/ReplayControls.jsx
import React from 'react';

export default function ReplayControls({
  isPlaying,
  currentTick,
  totalTicks,
  speed,
  onPlayPause,
  onSpeedChange,
  onSeek,
  onRestart,
}) {
  const currentSeconds = currentTick * 5;
  const totalSeconds = totalTicks * 5;

  return (
    <div
      className="card"
      style={{
        display: 'flex',
        flexDirection: 'column',
        gap: '12px',
      }}
    >
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: '12px',
        }}
      >
        {/* Playback action buttons */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <button
            type="button"
            className="btn-primary"
            onClick={onPlayPause}
            style={{ minWidth: '95px' }}
            aria-label={isPlaying ? 'Pause replay' : 'Play replay'}
          >
            <span>{isPlaying ? '⏸ Pause' : '▶ Play'}</span>
          </button>

          <button
            type="button"
            className="btn-secondary"
            onClick={onRestart}
            aria-label="Restart replay to tick 0"
          >
            <span>↺ Restart</span>
          </button>
        </div>

        {/* Speed Selector (1x, 2x, 4x) */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          <span style={{ fontSize: '13px', color: 'var(--muted)', fontWeight: 500 }}>Speed:</span>
          {[1, 2, 4].map((s) => (
            <button
              key={s}
              type="button"
              className={`preset-chip ${speed === s ? 'active' : ''}`}
              onClick={() => onSpeedChange(s)}
              style={{ minHeight: '32px', padding: '2px 10px', fontSize: '12px' }}
            >
              {s}x
            </button>
          ))}
        </div>

        {/* Time and Tick indicator */}
        <div style={{ fontSize: '14px', fontWeight: 600, color: 'var(--ink)' }}>
          <span className="tabular-nums">
            Tick {currentTick} of {totalTicks}
          </span>
          <span style={{ color: 'var(--muted)', fontWeight: 400, marginLeft: '8px' }}>
            ({currentSeconds} s / {totalSeconds} s)
          </span>
        </div>
      </div>

      {/* Scrubbing Timeline Slider with accessible range */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
        <input
          type="range"
          min="0"
          max={totalTicks}
          value={currentTick}
          onChange={(e) => onSeek(Number(e.target.value))}
          style={{ width: '100%', accentColor: 'var(--accent)' }}
          aria-label="Timeline scrubber tick slider"
        />
      </div>
    </div>
  );
}
