// components/AgeChart.jsx
import React, { useState } from 'react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip as RechartsTooltip,
  Legend,
  ReferenceArea,
  CartesianGrid,
} from 'recharts';
import { STRATEGIES } from '../lib/constants';
import { formatSeconds } from '../lib/format';

export default function AgeChart({ timelineData, outage }) {
  const [showDataTable, setShowDataTable] = useState(false);

  if (!timelineData || !timelineData.length) {
    return null;
  }

  // Custom hover tooltip showing time and data age for all 3 strategies
  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      const timeInSec = label * 5;
      return (
        <div
          style={{
            backgroundColor: 'var(--card)',
            border: '1px solid var(--line)',
            borderRadius: 'var(--radius)',
            padding: '10px 14px',
            boxShadow: '0 4px 12px rgba(0, 0, 0, 0.15)',
            fontSize: '13px',
          }}
        >
          <p style={{ fontWeight: 600, marginBottom: '6px' }}>
            Tick {label} <span style={{ color: 'var(--muted)', fontWeight: 400 }}>({timeInSec} s into trip)</span>
          </p>
          {payload.map((entry) => (
            <div
              key={entry.dataKey}
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                gap: '16px',
                color: entry.color,
                fontWeight: 500,
                marginBottom: '2px',
              }}
            >
              <span>{entry.name}:</span>
              <span className="tabular-nums" style={{ fontWeight: 600 }}>{formatSeconds(entry.value)}</span>
            </div>
          ))}
        </div>
      );
    }
    return null;
  };

  return (
    <div className="card">
      <div className="card-title-group" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px' }}>
        <div>
          <h2>Data Age Over Time</h2>
          <p className="sim-banner">Freshness of vehicle tracking data at each tick in seconds (Bus 1).</p>
        </div>
        <button
          type="button"
          className="btn-secondary"
          onClick={() => setShowDataTable((prev) => !prev)}
          style={{ fontSize: '13px', minHeight: '32px', padding: '4px 10px' }}
        >
          {showDataTable ? 'Hide raw data' : 'Show data table'}
        </button>
      </div>

      <div style={{ width: '100%', height: 340, marginTop: '8px' }}>
        <ResponsiveContainer>
          <LineChart data={timelineData} margin={{ top: 10, right: 30, left: 10, bottom: 20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--line)" />
            <XAxis
              dataKey="tick"
              stroke="var(--muted)"
              tick={{ fontSize: 12, fill: 'var(--muted)' }}
              label={{ value: 'Journey Timeline (Ticks @ 5s/tick)', position: 'insideBottom', offset: -12, fill: 'var(--muted)', fontSize: 12 }}
            />
            <YAxis
              stroke="var(--muted)"
              tick={{ fontSize: 12, fill: 'var(--muted)' }}
              label={{ value: 'Data Age (seconds)', angle: -90, position: 'insideLeft', offset: 0, fill: 'var(--muted)', fontSize: 12 }}
            />
            <RechartsTooltip content={<CustomTooltip />} />
            <Legend verticalAlign="top" height={36} />

            {/* Shaded outage window */}
            {outage?.enabled && (
              <ReferenceArea
                x1={outage.startTick}
                x2={outage.endTick}
                fill="var(--danger)"
                fillOpacity={0.16}
                stroke="var(--danger)"
                strokeDasharray="3 3"
                label={{
                  value: 'Tunnel Outage (Blackout)',
                  fill: 'var(--danger)',
                  fontSize: 12,
                  position: 'insideTop',
                }}
              />
            )}

            <Line
              type="monotone"
              dataKey="none"
              name={STRATEGIES.none.name}
              stroke="var(--none)"
              dot={false}
              strokeWidth={2}
              isAnimationActive={false}
            />
            <Line
              type="monotone"
              dataKey="inorder"
              name={STRATEGIES.inorder.name}
              stroke="var(--inorder)"
              dot={false}
              strokeWidth={2}
              isAnimationActive={false}
            />
            <Line
              type="monotone"
              dataKey="selective"
              name={STRATEGIES.selective.name}
              stroke="var(--selective)"
              dot={false}
              strokeWidth={2.5}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Accessible Collapsible Raw Data Table */}
      {showDataTable && (
        <div style={{ marginTop: '16px', borderTop: '1px solid var(--line)', paddingTop: '16px' }}>
          <h3>Raw Timeline Data (First 25 Ticks)</h3>
          <div className="table-container" style={{ maxHeight: '240px', overflowY: 'auto', marginTop: '8px' }}>
            <table style={{ fontSize: '12px' }}>
              <thead>
                <tr style={{ color: 'var(--muted)', borderBottom: '1px solid var(--line)' }}>
                  <th>Tick</th>
                  <th>Time (s)</th>
                  <th>None Age (s)</th>
                  <th>In Order Age (s)</th>
                  <th>Selective Age (s)</th>
                </tr>
              </thead>
              <tbody>
                {timelineData.slice(0, 25).map((row) => (
                  <tr key={row.tick} style={{ borderBottom: '1px solid var(--line-light)' }}>
                    <td className="tabular-nums">{row.tick}</td>
                    <td className="tabular-nums">{row.tick * 5} s</td>
                    <td className="tabular-nums">{row.none} s</td>
                    <td className="tabular-nums">{row.inorder} s</td>
                    <td className="tabular-nums">{row.selective} s</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
