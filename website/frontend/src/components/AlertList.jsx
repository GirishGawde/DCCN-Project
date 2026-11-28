// components/AlertList.jsx
import React from 'react';

export default function AlertList({ alerts }) {
  if (!alerts || alerts.length === 0) {
    return (
      <div className="card">
        <h2>Network Alerts</h2>
        <p className="sim-banner" style={{ marginBottom: '12px' }}>
          Real-time incident notifications from network packet analysis (Simulated Data).
        </p>
        <div style={{ padding: '24px', textAlign: 'center', color: 'var(--muted)', fontSize: '14px' }}>
          No active alerts detected. All buses and transmission links operating within nominal limits.
        </div>
      </div>
    );
  }

  const getTypeStyle = (type) => {
    switch (type) {
      case 'offline':
        return { bg: 'var(--danger)', label: 'OFFLINE' };
      case 'high_loss':
        return { bg: 'var(--none)', label: 'HIGH LOSS' };
      case 'outage':
        return { bg: '#8b5cf6', label: 'OUTAGE' };
      default:
        return { bg: 'var(--muted)', label: type.toUpperCase() };
    }
  };

  return (
    <div className="card">
      <h2>Network Alerts</h2>
      <p className="sim-banner" style={{ marginBottom: '16px' }}>
        Incident notifications generated from packet transmission analysis (Simulated Data).
      </p>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
        {alerts.map((alert) => {
          const typeStyle = getTypeStyle(alert.type);
          return (
            <div
              key={alert.id}
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '10px 14px',
                background: 'var(--bg)',
                borderRadius: 'var(--radius)',
                border: '1px solid var(--line)',
                fontSize: '13px',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <span
                  style={{
                    backgroundColor: typeStyle.bg,
                    color: '#fff',
                    padding: '2px 8px',
                    borderRadius: '4px',
                    fontSize: '11px',
                    fontWeight: 700,
                    letterSpacing: '0.5px',
                  }}
                >
                  {typeStyle.label}
                </span>
                <span style={{ fontWeight: 600 }}>
                  {alert.message ? alert.message.replace(/\bBus Bus\b/g, 'Bus') : ''}
                </span>
              </div>

              <div style={{ color: 'var(--muted)', fontVariantNumeric: 'tabular-nums', fontSize: '12px' }}>
                Tick {alert.tick} ({alert.tick * 5}s)
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
