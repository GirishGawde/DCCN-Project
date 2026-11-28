// pages/ControlPage.jsx
import React, { useState, useEffect } from 'react';
import StatusBadge from '../components/StatusBadge';
import AlertList from '../components/AlertList';
import ErrorBanner from '../components/ErrorBanner';
import EmptyState from '../components/EmptyState';
import { useReplay } from '../hooks/useReplay';
import { getRunDetail, getAlerts } from '../api/client';
import { formatSeconds, formatPercent } from '../lib/format';

export default function ControlPage() {
  const replay = useReplay();
  const {
    runs,
    selectedRunId,
    setSelectedRunId,
    currentTick,
    totalTicks,
    isPlaying,
    toggle,
    reset,
    timeline,
  } = replay;

  const [runDetail, setRunDetail] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // When selected run changes, load run detail and alerts
  useEffect(() => {
    if (!selectedRunId) return;

    let cancelled = false;
    setLoading(true);
    setError(null);

    Promise.all([
      getRunDetail(selectedRunId),
      getAlerts(selectedRunId),
    ])
      .then(([detail, alts]) => {
        if (!cancelled) {
          setRunDetail(detail);
          setAlerts(alts || []);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err.message || `Failed to load details for run #${selectedRunId}`);
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [selectedRunId]);

  // Active alerts: alerts triggered at or before the current replay tick
  const activeAlerts = React.useMemo(() => {
    return alerts.filter((a) => a.tick <= currentTick);
  }, [alerts, currentTick]);

  // Derive Live Fleet Metrics at currentTick
  const fleetData = React.useMemo(() => {
    if (!runDetail?.buses) return [];
    const packetStatus = runDetail.packetStatus || {};
    const results = runDetail.results || {};
    const packets = runDetail.packets || {};

    return runDetail.buses.map((bus) => {
      const bId = String(bus.id);
      const selMetrics = results[bId]?.selective || {};
      const counts = packetStatus[bId] || {};
      const busPackets = packets[bId] || [];

      // Live packets lost/dropped up to currentTick
      const livePacketsLost = busPackets.length > 0
        ? busPackets.filter((p) => p.sentTick <= currentTick && (p.status === 'lost' || p.status === 'corrupted')).length
        : Math.round((counts.lost || 0) * Math.min(1, Math.max(0, currentTick / Math.max(1, (totalTicks || 120) - 1))));

      // Live delivery percentage up to currentTick
      const sentSoFar = busPackets.filter((p) => p.sentTick <= currentTick);
      const deliveredSoFar = sentSoFar.filter((p) => p.status === 'delivered').length;
      const liveDeliveryPct = sentSoFar.length > 0
        ? Math.round((deliveredSoFar / sentSoFar.length) * 100)
        : (selMetrics.deliveryPct ?? 100);

      // Live data age for this bus at the current replay tick
      const liveDataAge = timeline?.buses?.[bId]?.ageS?.[currentTick] ?? selMetrics.avgAgeS ?? 0;

      // Active alerts triggered so far for this vehicle
      const busAlerts = activeAlerts.filter((a) => a.busId === bus.id);
      const hasOffline = busAlerts.some((a) => a.type === 'offline');
      const hasHighLoss = busAlerts.some((a) => a.type === 'high_loss');
      const hasOutage = busAlerts.some((a) => a.type === 'outage');

      let status = 'online';
      if (hasOffline || liveDataAge >= 45) {
        status = 'offline';
      } else if (hasHighLoss || hasOutage || liveDataAge >= 20 || livePacketsLost > 10) {
        status = 'degraded';
      }

      return {
        id: bus.id,
        name: bus.name,
        status,
        lastUpdateAge: liveDataAge,
        deliveryPct: liveDeliveryPct,
        packetsLost: livePacketsLost,
        alertsCount: busAlerts.length,
      };
    });
  }, [runDetail, activeAlerts, timeline, currentTick, totalTicks]);

  // Fleet summary stats updating live with replay
  const totalBuses = fleetData.length;
  const onlineCount = fleetData.filter((b) => b.status === 'online').length;
  const degradedCount = fleetData.filter((b) => b.status === 'degraded').length;
  const offlineCount = fleetData.filter((b) => b.status === 'offline').length;
  const avgDataAge =
    totalBuses > 0
      ? (fleetData.reduce((acc, b) => acc + b.lastUpdateAge, 0) / totalBuses).toFixed(1)
      : 0;
  const totalPacketsLost = fleetData.reduce((acc, b) => acc + b.packetsLost, 0);

  return (
    <div className="page-container">
      <div style={{ marginBottom: '20px' }}>
        <h1>Control Dashboard</h1>
        <p className="sim-banner">
          Transit Dispatch & Link Health Monitoring Console (Simulated Data).
        </p>
      </div>

      <ErrorBanner message={error} onRetry={() => setError(null)} />

      {/* Live Replay Status & Scrubber Banner */}
      {selectedRunId && (
        <div
          className="card"
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '12px',
            padding: '12px 18px',
            marginBottom: '16px',
            borderLeft: isPlaying ? '4px solid var(--success)' : '4px solid var(--muted)',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span
              style={{
                display: 'inline-block',
                width: '10px',
                height: '10px',
                borderRadius: '50%',
                backgroundColor: isPlaying ? 'var(--success)' : 'var(--muted)',
                boxShadow: isPlaying ? '0 0 8px var(--success)' : 'none',
              }}
            />
            <div>
              <span style={{ fontWeight: 600, fontSize: '14px' }}>
                {isPlaying ? 'Live Background Replay Running' : 'Live Replay Paused'}
              </span>
              <span style={{ fontSize: '13px', color: 'var(--muted)', marginLeft: '8px' }}>
                Tick {currentTick} / {totalTicks} ({currentTick * 5} s into trip)
              </span>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <button
              type="button"
              className={isPlaying ? 'btn-secondary' : 'btn-primary'}
              onClick={toggle}
              style={{ minHeight: '32px', padding: '2px 12px', fontSize: '13px' }}
            >
              {isPlaying ? '⏸ Pause' : '▶ Play'}
            </button>
            <button
              type="button"
              className="btn-secondary"
              onClick={reset}
              style={{ minHeight: '32px', padding: '2px 10px', fontSize: '13px' }}
            >
              ↺ Reset
            </button>
          </div>
        </div>
      )}

      {/* Run Selector */}
      {runs.length > 0 && (
        <div className="card" style={{ padding: '14px 18px', display: 'flex', alignItems: 'center', gap: '12px' }}>
          <label htmlFor="ctrlRunSelect" style={{ fontSize: '14px', fontWeight: 600 }}>
            Inspecting Trip Run:
          </label>
          <select
            id="ctrlRunSelect"
            value={selectedRunId || ''}
            onChange={(e) => setSelectedRunId(Number(e.target.value))}
            style={{
              padding: '6px 12px',
              borderRadius: 'var(--radius)',
              border: '1px solid var(--line)',
              background: 'var(--card)',
              color: 'var(--ink)',
            }}
          >
            {runs.map((r) => (
              <option key={r.id} value={r.id}>
                Run #{r.id} ({r.link?.loss ?? 0}% loss, {r.route?.name || 'Route 1'})
              </option>
            ))}
          </select>
        </div>
      )}

      {loading && (
        <div className="card" style={{ textAlign: 'center', padding: '36px' }}>
          <p>Loading fleet metrics and link status...</p>
        </div>
      )}

      {!loading && runs.length === 0 && (
        <EmptyState
          message="No active runs to monitor. Execute a trip simulation in the Lab first."
          actionText="Go to Simulation Lab"
          to="/lab"
        />
      )}

      {!loading && runDetail && (
        <>
          {/* Summary Cards with Large Numbers and Small Captions */}
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
              gap: '16px',
              marginBottom: '20px',
            }}
          >
            {/* Card 1: Online */}
            <div className="card" style={{ padding: '16px', marginBottom: 0 }}>
              <div style={{ fontSize: '13px', color: 'var(--muted)', fontWeight: 500 }}>Buses Online</div>
              <div className="tabular-nums" style={{ fontSize: '28px', fontWeight: 700, color: 'var(--success)', marginTop: '4px' }}>
                {onlineCount} <span style={{ fontSize: '16px', fontWeight: 400, color: 'var(--muted)' }}>/ {totalBuses}</span>
              </div>
              <div style={{ fontSize: '12px', color: 'var(--muted)', marginTop: '4px' }}>Active GPS link</div>
            </div>

            {/* Card 2: Degraded / Offline */}
            <div className="card" style={{ padding: '16px', marginBottom: 0 }}>
              <div style={{ fontSize: '13px', color: 'var(--muted)', fontWeight: 500 }}>Offline / Degraded</div>
              <div className="tabular-nums" style={{ fontSize: '28px', fontWeight: 700, color: offlineCount > 0 ? 'var(--danger)' : 'var(--warning)', marginTop: '4px' }}>
                {offlineCount + degradedCount}
              </div>
              <div style={{ fontSize: '12px', color: 'var(--muted)', marginTop: '4px' }}>{offlineCount} offline, {degradedCount} degraded</div>
            </div>

            {/* Card 3: Avg Data Age */}
            <div className="card" style={{ padding: '16px', marginBottom: 0 }}>
              <div style={{ fontSize: '13px', color: 'var(--muted)', fontWeight: 500 }}>Live Data Age</div>
              <div className="tabular-nums" style={{ fontSize: '28px', fontWeight: 700, color: 'var(--ink)', marginTop: '4px' }}>
                {avgDataAge} <span style={{ fontSize: '16px', fontWeight: 400 }}>s</span>
              </div>
              <div style={{ fontSize: '12px', color: 'var(--muted)', marginTop: '4px' }}>Fleet mean at tick {currentTick}</div>
            </div>

            {/* Card 4: Packets Lost */}
            <div className="card" style={{ padding: '16px', marginBottom: 0 }}>
              <div style={{ fontSize: '13px', color: 'var(--muted)', fontWeight: 500 }}>Packets Dropped</div>
              <div className="tabular-nums" style={{ fontSize: '28px', fontWeight: 700, color: 'var(--danger)', marginTop: '4px' }}>
                {totalPacketsLost}
              </div>
              <div style={{ fontSize: '12px', color: 'var(--muted)', marginTop: '4px' }}>Wireless channel losses up to tick {currentTick}</div>
            </div>
          </div>

          {/* Fleet Status Table */}
          <div className="card">
            <div className="card-title-group">
              <h2>Fleet Telemetry Status</h2>
              <p className="sim-banner">Live vehicle connection states, telemetry freshness, and alert tallies at tick {currentTick}.</p>
            </div>

            <div className="table-container">
              <table aria-label="Fleet Telemetry Status Table">
                <thead>
                  <tr style={{ borderBottom: '2px solid var(--line)', color: 'var(--muted)', fontSize: '13px' }}>
                    <th>Vehicle</th>
                    <th>Link Status</th>
                    <th>Live Data Age</th>
                    <th>Delivery %</th>
                    <th>Packets Lost</th>
                    <th>Active Alerts</th>
                  </tr>
                </thead>
                <tbody>
                  {fleetData.map((b) => (
                    <tr key={b.id} style={{ borderBottom: '1px solid var(--line)' }}>
                      <td style={{ fontWeight: 600 }}>
                        🚌 {b.name} (ID: {b.id})
                      </td>
                      <td>
                        <StatusBadge status={b.status} />
                      </td>
                      <td className="tabular-nums">{formatSeconds(b.lastUpdateAge)}</td>
                      <td className="tabular-nums">{formatPercent(b.deliveryPct)}</td>
                      <td className="tabular-nums" style={{ color: b.packetsLost > 0 ? 'var(--danger)' : 'inherit' }}>
                        {b.packetsLost}
                      </td>
                      <td>
                        {b.alertsCount > 0 ? (
                          <span
                            style={{
                              background: 'var(--danger-bg)',
                              color: 'var(--danger)',
                              padding: '2px 8px',
                              borderRadius: '10px',
                              fontSize: '12px',
                              fontWeight: 600,
                            }}
                          >
                            {b.alertsCount} alert{b.alertsCount > 1 ? 's' : ''}
                          </span>
                        ) : (
                          <span style={{ color: 'var(--muted)', fontSize: '13px' }}>Normal</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Active Alerts List */}
          <AlertList alerts={activeAlerts} />
        </>
      )}
    </div>
  );
}
