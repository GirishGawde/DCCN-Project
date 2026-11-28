// components/StopBoard.jsx
import React from 'react';
import { formatMss } from '../lib/format';

export default function StopBoard({ stops, tick, routeStops }) {
  // Sort rows by stop order along route, then by bus ID
  const sortedStops = React.useMemo(() => {
    if (!stops || stops.length === 0) return [];

    const stopOrderMap = new Map();
    if (routeStops && Array.isArray(routeStops)) {
      routeStops.forEach((s, idx) => {
        stopOrderMap.set(s.id, idx);
        stopOrderMap.set(s.name, idx);
      });
    }

    return [...stops].sort((a, b) => {
      // 1. Stop order along route
      const orderA = stopOrderMap.has(a.stopId)
        ? stopOrderMap.get(a.stopId)
        : stopOrderMap.has(a.name)
        ? stopOrderMap.get(a.name)
        : (a.stopId ?? 0);

      const orderB = stopOrderMap.has(b.stopId)
        ? stopOrderMap.get(b.stopId)
        : stopOrderMap.has(b.name)
        ? stopOrderMap.get(b.name)
        : (b.stopId ?? 0);

      if (orderA !== orderB) {
        return orderA - orderB;
      }

      // 2. Bus ID order
      return (Number(a.busId) || 0) - (Number(b.busId) || 0);
    });
  }, [stops, routeStops]);

  return (
    <div className="card">
      <div className="card-title-group">
        <h2>Stop Arrival Board</h2>
        <p className="sim-banner">
          Passenger station display: Actual vs. Estimated arrival times at tick {tick} (Simulated Data).
        </p>
      </div>

      {sortedStops.length === 0 ? (
        <div style={{ padding: '24px', textAlign: 'center', color: 'var(--muted)', fontSize: '14px' }}>
          All buses have passed upcoming stops for this trip.
        </div>
      ) : (
        <div className="table-container">
          <table aria-label="Stop Arrival Board Table">
            <thead>
              <tr style={{ borderBottom: '2px solid var(--line)', color: 'var(--muted)', fontSize: '13px' }}>
                <th>Stop</th>
                <th>Bus</th>
                <th>Actual</th>
                <th>Predicted</th>
                <th>Difference</th>
              </tr>
            </thead>
            <tbody>
              {sortedStops.map((s, idx) => {
                const diff =
                  s.predictedS !== undefined && s.actualS !== undefined
                    ? s.predictedS - s.actualS
                    : null;
                const absDiff = diff !== null ? Math.abs(diff) : null;
                const isLate = diff !== null && diff > 15;
                const isEarly = diff !== null && diff < -15;

                let diffDisplay = '-';
                if (diff !== null) {
                  if (diff === 0) {
                    diffDisplay = '0:00 on time';
                  } else if (diff > 0) {
                    diffDisplay = `+${formatMss(diff)} late`;
                  } else {
                    diffDisplay = `-${formatMss(absDiff)} early`;
                  }
                }

                return (
                  <tr key={`${s.stopId}-${s.busId}-${idx}`} style={{ borderBottom: '1px solid var(--line)' }}>
                    <td style={{ fontWeight: 600 }}>{s.name}</td>
                    <td>
                      <span
                        style={{
                          background: 'var(--bg-subtle)',
                          padding: '4px 8px',
                          borderRadius: 'var(--radius-sm)',
                          fontSize: '12px',
                          fontWeight: 600,
                        }}
                      >
                        Bus {s.busId}
                      </span>
                    </td>
                    <td className="tabular-nums">{formatMss(s.actualS)}</td>
                    <td
                      className="tabular-nums"
                      style={{
                        fontWeight: 600,
                        color: isLate ? 'var(--danger)' : isEarly ? 'var(--selective)' : 'inherit',
                      }}
                    >
                      {formatMss(s.predictedS)}
                    </td>
                    <td className="tabular-nums">
                      <span
                        style={{
                          color: isLate ? 'var(--danger)' : isEarly ? 'var(--selective)' : 'var(--muted)',
                          fontWeight: isLate || isEarly ? 600 : 400,
                        }}
                      >
                        {diffDisplay}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
