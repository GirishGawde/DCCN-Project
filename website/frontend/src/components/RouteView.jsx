// components/RouteView.jsx
import React from 'react';
import { STRATEGIES } from '../lib/constants';
import { formatSeconds } from '../lib/format';

export default function RouteView({ route, buses, strategy, ticks }) {
  if (!route) {
    return (
      <div className="card" style={{ height: '240px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <p className="sim-banner">No route selected</p>
      </div>
    );
  }

  const strat = STRATEGIES[strategy] || STRATEGIES.selective;
  const stops = route.stops || [];

  // Width & height of transit diagram
  const width = 800;
  const height = 190;
  const paddingX = 50;
  const lineY = 95;
  const usableWidth = width - 2 * paddingX;

  return (
    <div className="card">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px', flexWrap: 'wrap', gap: '8px' }}>
        <div>
          <h2>Transit Line: {route.name}</h2>
          <p className="sim-banner">Total Length: {route.lengthKm} km • Schematic SVG Transit Line</p>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span style={{ fontSize: '13px', color: 'var(--muted)' }}>Delivery Strategy:</span>
          <span
            style={{
              fontSize: '13px',
              fontWeight: 600,
              color: strat.color,
              background: 'var(--bg)',
              padding: '4px 10px',
              borderRadius: 'var(--radius)',
              border: `1px solid ${strat.color}`,
            }}
          >
            {strat.name}
          </span>
        </div>
      </div>

      <div
        className="table-container"
        style={{
          background: 'var(--bg)',
          borderRadius: 'var(--radius)',
          border: '1px solid var(--line)',
          padding: '16px 0',
        }}
      >
        <svg
          viewBox={`0 0 ${width} ${height}`}
          style={{ width: '100%', minWidth: '600px', height: 'auto', display: 'block' }}
          role="img"
          aria-label={`Route map showing ${stops.length} stops and ${buses?.length || 0} buses`}
        >
          <defs>
            {/* Transit Track Shadow / Border */}
            <filter id="busGlow" x="-20%" y="-20%" width="140%" height="140%">
              <feDropShadow dx="0" dy="2" stdDeviation="3" floodOpacity="0.2" />
            </filter>
          </defs>

          {/* Background Track Line */}
          <line
            x1={paddingX}
            y1={lineY}
            x2={width - paddingX}
            y2={lineY}
            stroke="var(--line)"
            strokeWidth="10"
            strokeLinecap="round"
          />

          {/* Active Track Highlight */}
          <line
            x1={paddingX}
            y1={lineY}
            x2={width - paddingX}
            y2={lineY}
            stroke={strat.color}
            strokeWidth="4"
            strokeLinecap="round"
            opacity="0.85"
          />

          {/* Stops along the line */}
          {stops.map((stop, idx) => {
            const x = paddingX + stop.pos * usableWidth;
            const isTop = idx % 2 === 0;
            const textY = isTop ? lineY - 26 : lineY + 32;

            return (
              <g key={stop.id || idx}>
                {/* Station Pillar / Marker */}
                <circle cx={x} cy={lineY} r="8" fill="var(--card)" stroke="var(--ink)" strokeWidth="3.5" />
                <circle cx={x} cy={lineY} r="3" fill="var(--ink)" />

                {/* Stop Name & Distance */}
                <text
                  x={x}
                  y={textY}
                  textAnchor="middle"
                  fill="var(--ink)"
                  fontSize="12"
                  fontWeight="600"
                >
                  {stop.name}
                </text>
                <text
                  x={x}
                  y={isTop ? textY - 12 : textY + 12}
                  textAnchor="middle"
                  fill="var(--muted)"
                  fontSize="10"
                >
                  {(stop.pos * route.lengthKm).toFixed(1)} km
                </text>
              </g>
            );
          })}

          {/* Moving Buses along the line */}
          {buses &&
            buses.map((bus) => {
              const clampedPos = Math.max(0, Math.min(1, bus.pos || 0));
              const x = paddingX + clampedPos * usableWidth;
              const y = lineY;

              const dataAgeS = bus.dataAgeS ?? 0;
              let statusLabel = 'Live';
              let badgeColor = 'var(--success)';
              let badgeBg = 'var(--success-bg)';

              if (dataAgeS > 35) {
                statusLabel = 'Offline';
                badgeColor = 'var(--danger)';
                badgeBg = 'var(--danger-bg)';
              } else if (dataAgeS > 15) {
                statusLabel = 'Delayed';
                badgeColor = 'var(--warning)';
                badgeBg = 'var(--warning-bg)';
              }

              return (
                <g key={bus.id} transform={`translate(${x}, ${y})`} filter="url(#busGlow)">
                  {/* Transit Vehicle Body */}
                  <rect
                    x="-32"
                    y="-48"
                    width="64"
                    height="32"
                    rx="6"
                    fill="var(--card)"
                    stroke={strat.color}
                    strokeWidth="2.5"
                  />

                  {/* Bus ID and Icon */}
                  <text
                    x="0"
                    y="-34"
                    textAnchor="middle"
                    fill="var(--ink)"
                    fontSize="11"
                    fontWeight="700"
                  >
                    🚌 Bus {bus.id}
                  </text>

                  {/* Data age label */}
                  <text
                    x="0"
                    y="-22"
                    textAnchor="middle"
                    fill="var(--muted)"
                    fontSize="10"
                    fontWeight="600"
                  >
                    {formatSeconds(dataAgeS)} old
                  </text>

                  {/* Status Badge (Live, Delayed, Offline) */}
                  <rect
                    x="-24"
                    y="-64"
                    width="48"
                    height="14"
                    rx="3"
                    fill={badgeBg}
                    stroke={badgeColor}
                    strokeWidth="1"
                  />
                  <text
                    x="0"
                    y="-53"
                    textAnchor="middle"
                    fill={badgeColor}
                    fontSize="9"
                    fontWeight="700"
                  >
                    {statusLabel}
                  </text>

                  {/* Pointer Pin to Track */}
                  <polygon
                    points="0,-16 -6,-10 6,-10"
                    fill={strat.color}
                  />
                </g>
              );
            })}
        </svg>
      </div>
    </div>
  );
}
