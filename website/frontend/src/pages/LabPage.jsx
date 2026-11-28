// pages/LabPage.jsx
import React, { useState } from 'react';
import LinkControls from '../components/LinkControls';
import StrategyTable from '../components/StrategyTable';
import AgeChart from '../components/AgeChart';
import StatusBadge from '../components/StatusBadge';
import ErrorBanner from '../components/ErrorBanner';
import EmptyState from '../components/EmptyState';
import { createRun, getTimeline, getRunDetail } from '../api/client';
import { STATUS_KEYS } from '../lib/constants';

// In-memory dismissal flag for first-time help (does not touch localStorage)
let hasDismissedHelp = false;

export default function LabPage() {
  const [params, setParams] = useState({
    routeId: 1,
    buses: 2,
    ticks: 120,
    seed: 42,
    link: {
      loss: 10,
      delayTicks: 2,
      jitterTicks: 3,
      corrupt: 2,
      duplicate: 1,
      outage: {
        enabled: false,
        startTick: 40,
        endTick: 60,
      },
    },
  });

  const [showHelp, setShowHelp] = useState(!hasDismissedHelp);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [runData, setRunData] = useState(null);
  const [timelineData, setTimelineData] = useState(null);
  const [packetStatus, setPacketStatus] = useState(null);

  const handleDismissHelp = () => {
    hasDismissedHelp = true;
    setShowHelp(false);
  };

  const handleRun = async () => {
    setLoading(true);
    setError(null);

    try {
      // 1. Create Run
      const res = await createRun(params);
      setRunData(res);

      // 2. Fetch run detail to get packet status counts
      const detail = await getRunDetail(res.id);
      setPacketStatus(detail.packetStatus);

      // 3. Fetch timelines for all three strategies
      const [tlNone, tlInorder, tlSelective] = await Promise.all([
        getTimeline(res.id, 'none'),
        getTimeline(res.id, 'inorder'),
        getTimeline(res.id, 'selective'),
      ]);

      // Combine age data for Bus 1 into chart data format
      const combined = [];
      const totalTicks = tlSelective.ticks || 120;
      const bId = '1';

      for (let t = 0; t < totalTicks; t++) {
        combined.push({
          tick: t,
          none: tlNone?.buses?.[bId]?.ageS?.[t] ?? 0,
          inorder: tlInorder?.buses?.[bId]?.ageS?.[t] ?? 0,
          selective: tlSelective?.buses?.[bId]?.ageS?.[t] ?? 0,
        });
      }

      setTimelineData(combined);
    } catch (err) {
      setError(err.message || 'Simulation execution failed');
    } finally {
      setLoading(false);
    }
  };

  // Compute short dynamic result headline from returned numbers
  const resultHeadline = React.useMemo(() => {
    if (!runData?.summary) return null;
    const { selective, inorder, none } = runData.summary;
    if (!selective || !inorder) return null;

    const diffAge = Math.round((inorder.avgAgeS - selective.avgAgeS) * 10) / 10;
    if (diffAge > 0) {
      return `Selective recovery kept vehicle tracking ${diffAge} s fresher than strict in-order delivery.`;
    } else if (diffAge === 0) {
      return `Under zero or minimal loss, all strategies delivered near-identical fresh positions.`;
    } else {
      return `Selective strategy achieved ${selective.deliveryPct}% delivery with minimal ${selective.overhead}x transmission overhead.`;
    }
  }, [runData]);

  return (
    <div className="page-container">
      <div style={{ marginBottom: '20px' }}>
        <h1>Simulation Lab</h1>
        <p className="sim-banner">
          Evaluate and compare transport protocols under diverse channel impairments (Simulated Data).
        </p>
      </div>

      {/* First-time help banner (in-memory dismissible) */}
      {showHelp && (
        <div className="first-time-help" role="region" aria-label="First-time guidance">
          <div>
            <strong>How to use:</strong> Pick a link condition preset or adjust the sliders, run a trip, and compare how the three strategies keep the bus position fresh.
          </div>
          <button
            type="button"
            className="btn-dismiss"
            onClick={handleDismissHelp}
            aria-label="Dismiss help"
            title="Dismiss"
          >
            ×
          </button>
        </div>
      )}

      <ErrorBanner message={error} onRetry={handleRun} />

      <LinkControls
        params={params}
        onChange={setParams}
        onRun={handleRun}
        loading={loading}
      />

      {loading && (
        <div className="card" style={{ textAlign: 'center', padding: '40px' }}>
          <div style={{ fontSize: '28px', marginBottom: '12px' }}>⏳</div>
          <h2 style={{ marginBottom: '6px' }}>Simulating Channel & Protocols...</h2>
          <p className="sim-banner">Running deterministic link models, CRC checks, and selective gap recoveries.</p>
        </div>
      )}

      {!loading && !runData && !error && (
        <EmptyState
          message="No active simulation results. Configure parameters above and click 'Run Trip Simulation'."
          actionText="Run Trip (Default Settings)"
          onAction={handleRun}
        />
      )}

      {!loading && runData && (
        <>
          {/* Dynamic headline calculated from returned numbers */}
          {resultHeadline && (
            <div className="result-headline" role="status">
              <span style={{ fontSize: '18px' }}>✓</span>
              <span>{resultHeadline}</span>
            </div>
          )}

          <StrategyTable summary={runData.summary} />

          {/* Packet Status Counts for Selective Strategy */}
          {packetStatus && (
            <div className="card">
              <h2>Packet Status Breakdown (Selective Strategy)</h2>
              <p className="sim-banner" style={{ marginBottom: '16px' }}>
                Outcome classification for all packets transmitted in this trip (Simulated Data).
              </p>

              {Object.entries(packetStatus).map(([bId, counts]) => (
                <div key={bId} style={{ marginBottom: '14px' }}>
                  <div style={{ fontWeight: 600, fontSize: '14px', marginBottom: '8px' }}>
                    Vehicle Bus {bId} (Total {Object.values(counts).reduce((a, b) => a + b, 0)} Packets Sent)
                  </div>
                  <div
                    style={{
                      display: 'grid',
                      gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))',
                      gap: '10px',
                    }}
                  >
                    {Object.entries(STATUS_KEYS).map(([key, info]) => {
                      const count = counts[key] || 0;
                      return (
                        <div
                          key={key}
                          style={{
                            padding: '10px 12px',
                            background: info.bg,
                            border: `1px solid ${info.color}`,
                            borderRadius: 'var(--radius)',
                            textAlign: 'center',
                          }}
                        >
                          <div style={{ fontSize: '12px', color: 'var(--ink-secondary)', fontWeight: 500 }}>
                            {info.label}
                          </div>
                          <div
                            className="tabular-nums"
                            style={{ fontSize: '18px', fontWeight: 700, color: info.color, marginTop: '2px' }}
                          >
                            {count}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              ))}
            </div>
          )}

          <AgeChart timelineData={timelineData} outage={params.link.outage} />
        </>
      )}
    </div>
  );
}
