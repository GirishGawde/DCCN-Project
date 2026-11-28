// components/LinkControls.jsx
import React from 'react';
import Tooltip from './Tooltip';
import { GLOSSARY } from '../lib/constants';

const PRESETS = [
  {
    id: 'good',
    name: 'Good signal',
    description: 'Clear suburban line-of-sight',
    params: { loss: 0, delayTicks: 1, jitterTicks: 1, corrupt: 0, duplicate: 0, outageEnabled: false },
  },
  {
    id: 'weak',
    name: 'Weak signal',
    description: 'Moderate urban attenuation',
    params: { loss: 10, delayTicks: 2, jitterTicks: 3, corrupt: 2, duplicate: 1, outageEnabled: false },
  },
  {
    id: 'tunnel',
    name: 'Tunnel outage',
    description: '20-tick full blackout window',
    params: { loss: 10, delayTicks: 2, jitterTicks: 3, corrupt: 1, duplicate: 1, outageEnabled: true, startTick: 40, endTick: 60 },
  },
  {
    id: 'poor',
    name: 'Very poor',
    description: 'Severe 30% loss with tunnel outage',
    params: { loss: 30, delayTicks: 2, jitterTicks: 4, corrupt: 3, duplicate: 2, outageEnabled: true, startTick: 40, endTick: 60 },
  },
];

export default function LinkControls({ params, onChange, onRun, loading }) {
  const handlePreset = (preset) => {
    onChange({
      ...params,
      link: {
        ...params.link,
        loss: preset.params.loss,
        delayTicks: preset.params.delayTicks,
        jitterTicks: preset.params.jitterTicks,
        corrupt: preset.params.corrupt,
        duplicate: preset.params.duplicate,
        outage: {
          ...params.link.outage,
          enabled: preset.params.outageEnabled,
          startTick: preset.params.startTick ?? params.link.outage.startTick,
          endTick: preset.params.endTick ?? params.link.outage.endTick,
        },
      },
    });
  };

  const handleLinkChange = (field, value) => {
    onChange({
      ...params,
      link: {
        ...params.link,
        [field]: value,
      },
    });
  };

  const handleOutageChange = (field, value) => {
    onChange({
      ...params,
      link: {
        ...params.link,
        outage: {
          ...params.link.outage,
          [field]: value,
        },
      },
    });
  };

  return (
    <div className="card">
      <div className="card-title-group" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px' }}>
        <div>
          <h2>Wireless Link Conditions</h2>
          <p className="sim-banner">Fine-tune transmission channel impairments or choose a quick preset.</p>
        </div>
      </div>

      {/* Preset Buttons */}
      <div className="preset-bar" role="group" aria-label="Quick channel presets">
        <span style={{ fontSize: '13px', fontWeight: 600, color: 'var(--muted)', marginRight: '4px' }}>
          Presets:
        </span>
        {PRESETS.map((p) => {
          const isActive =
            params.link.loss === p.params.loss &&
            params.link.outage.enabled === p.params.outageEnabled;

          return (
            <button
              key={p.id}
              type="button"
              className={`preset-chip ${isActive ? 'active' : ''}`}
              onClick={() => handlePreset(p)}
              title={p.description}
            >
              {p.name}
            </button>
          );
        })}
      </div>

      {/* Sliders Grid */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(230px, 1fr))',
          gap: '16px',
          marginBottom: '20px',
        }}
      >
        {/* Loss */}
        <div style={{ background: 'var(--bg)', padding: '12px', borderRadius: 'var(--radius)' }}>
          <label style={{ display: 'flex', justifyContent: 'space-between', fontSize: '14px', fontWeight: 500, marginBottom: '6px' }}>
            <span>
              Loss Rate <Tooltip text={GLOSSARY.loss} />
            </span>
            <span style={{ fontWeight: 600, fontVariantNumeric: 'tabular-nums' }}>{params.link.loss} %</span>
          </label>
          <input
            type="range"
            min="0"
            max="60"
            value={params.link.loss}
            onChange={(e) => handleLinkChange('loss', Number(e.target.value))}
            style={{ width: '100%', accentColor: 'var(--accent)' }}
            aria-label="Loss Rate percentage"
          />
        </div>

        {/* Delay */}
        <div style={{ background: 'var(--bg)', padding: '12px', borderRadius: 'var(--radius)' }}>
          <label style={{ display: 'flex', justifyContent: 'space-between', fontSize: '14px', fontWeight: 500, marginBottom: '6px' }}>
            <span>
              Base Delay <Tooltip text={GLOSSARY.delay} />
            </span>
            <span style={{ fontWeight: 600, fontVariantNumeric: 'tabular-nums' }}>
              {params.link.delayTicks} ticks ({params.link.delayTicks * 5} s)
            </span>
          </label>
          <input
            type="range"
            min="0"
            max="10"
            value={params.link.delayTicks}
            onChange={(e) => handleLinkChange('delayTicks', Number(e.target.value))}
            style={{ width: '100%', accentColor: 'var(--accent)' }}
            aria-label="Base Delay ticks"
          />
        </div>

        {/* Jitter */}
        <div style={{ background: 'var(--bg)', padding: '12px', borderRadius: 'var(--radius)' }}>
          <label style={{ display: 'flex', justifyContent: 'space-between', fontSize: '14px', fontWeight: 500, marginBottom: '6px' }}>
            <span>
              Delay Jitter <Tooltip text={GLOSSARY.jitter} />
            </span>
            <span style={{ fontWeight: 600, fontVariantNumeric: 'tabular-nums' }}>
              0–{params.link.jitterTicks} ticks (0–{params.link.jitterTicks * 5} s)
            </span>
          </label>
          <input
            type="range"
            min="0"
            max="10"
            value={params.link.jitterTicks}
            onChange={(e) => handleLinkChange('jitterTicks', Number(e.target.value))}
            style={{ width: '100%', accentColor: 'var(--accent)' }}
            aria-label="Delay Jitter ticks"
          />
        </div>

        {/* Corruption */}
        <div style={{ background: 'var(--bg)', padding: '12px', borderRadius: 'var(--radius)' }}>
          <label style={{ display: 'flex', justifyContent: 'space-between', fontSize: '14px', fontWeight: 500, marginBottom: '6px' }}>
            <span>
              Corruption Rate <Tooltip text={GLOSSARY.corruption} />
            </span>
            <span style={{ fontWeight: 600, fontVariantNumeric: 'tabular-nums' }}>{params.link.corrupt} %</span>
          </label>
          <input
            type="range"
            min="0"
            max="30"
            value={params.link.corrupt}
            onChange={(e) => handleLinkChange('corrupt', Number(e.target.value))}
            style={{ width: '100%', accentColor: 'var(--accent)' }}
            aria-label="Corruption Rate percentage"
          />
        </div>

        {/* Duplicate */}
        <div style={{ background: 'var(--bg)', padding: '12px', borderRadius: 'var(--radius)' }}>
          <label style={{ display: 'flex', justifyContent: 'space-between', fontSize: '14px', fontWeight: 500, marginBottom: '6px' }}>
            <span>
              Duplicate Rate <Tooltip text={GLOSSARY.duplicate} />
            </span>
            <span style={{ fontWeight: 600, fontVariantNumeric: 'tabular-nums' }}>{params.link.duplicate} %</span>
          </label>
          <input
            type="range"
            min="0"
            max="20"
            value={params.link.duplicate}
            onChange={(e) => handleLinkChange('duplicate', Number(e.target.value))}
            style={{ width: '100%', accentColor: 'var(--accent)' }}
            aria-label="Duplicate Rate percentage"
          />
        </div>
      </div>

      {/* Outage Toggle and Window */}
      <div
        style={{
          border: '1px solid var(--line)',
          borderRadius: 'var(--radius)',
          padding: '14px 16px',
          marginBottom: '20px',
          background: params.link.outage.enabled ? 'var(--danger-bg)' : 'transparent',
          transition: 'background-color 0.2s ease',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px' }}>
          <label style={{ display: 'flex', alignItems: 'center', gap: '10px', cursor: 'pointer', fontWeight: 600 }}>
            <input
              type="checkbox"
              checked={params.link.outage.enabled}
              onChange={(e) => handleOutageChange('enabled', e.target.checked)}
              style={{ width: '18px', height: '18px', accentColor: 'var(--danger)' }}
            />
            <span>Tunnel Blackout Outage Window <Tooltip text={GLOSSARY.outage} /></span>
          </label>
          <span style={{ fontSize: '13px', color: 'var(--muted)' }}>
            {params.link.outage.enabled ? 'Complete signal loss during window' : 'Disabled'}
          </span>
        </div>

        {params.link.outage.enabled && (
          <div style={{ display: 'flex', gap: '16px', marginTop: '12px', flexWrap: 'wrap' }}>
            <div style={{ flex: 1, minWidth: '160px' }}>
              <label style={{ display: 'block', fontSize: '13px', marginBottom: '4px' }}>
                Start Tick: <strong>{params.link.outage.startTick}</strong> ({params.link.outage.startTick * 5} s)
              </label>
              <input
                type="range"
                min="0"
                max={params.ticks - 10}
                value={params.link.outage.startTick}
                onChange={(e) => handleOutageChange('startTick', Number(e.target.value))}
                style={{ width: '100%' }}
              />
            </div>
            <div style={{ flex: 1, minWidth: '160px' }}>
              <label style={{ display: 'block', fontSize: '13px', marginBottom: '4px' }}>
                End Tick: <strong>{params.link.outage.endTick}</strong> ({params.link.outage.endTick * 5} s)
              </label>
              <input
                type="range"
                min={params.link.outage.startTick + 1}
                max={params.ticks}
                value={params.link.outage.endTick}
                onChange={(e) => handleOutageChange('endTick', Number(e.target.value))}
                style={{ width: '100%' }}
              />
            </div>
          </div>
        )}
      </div>

      {/* Prominent Run Button */}
      <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
        <button
          type="button"
          className="btn-primary"
          onClick={onRun}
          disabled={loading}
          style={{ minWidth: '180px', padding: '12px 24px', fontSize: '15px' }}
        >
          {loading ? (
            <>
              <span className="spinner" aria-hidden="true">⏳</span>
              <span>Running Simulation...</span>
            </>
          ) : (
            <>
              <span>▶ Run Trip Simulation</span>
            </>
          )}
        </button>
      </div>
    </div>
  );
}
