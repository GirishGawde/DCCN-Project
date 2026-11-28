// pages/LivePage.jsx
import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import RouteView from '../components/RouteView';
import StopBoard from '../components/StopBoard';
import ReplayControls from '../components/ReplayControls';
import ErrorBanner from '../components/ErrorBanner';
import EmptyState from '../components/EmptyState';
import { useReplay } from '../hooks/useReplay';
import { getRoutes, getBoard } from '../api/client';
import { STRATEGIES } from '../lib/constants';

export default function LivePage() {
  const [searchParams] = useSearchParams();
  const runIdFromUrl = searchParams.get('runId');

  const replay = useReplay();
  const {
    runs,
    selectedRunId,
    setSelectedRunId,
    strategy,
    setStrategy,
    timeline,
    timelineLoading,
    totalTicks,
    currentTick,
  } = replay;

  const [routes, setRoutes] = useState([]);
  const [error, setError] = useState(null);
  const [boardStops, setBoardStops] = useState([]);

  // If runIdFromUrl is provided, switch to that run
  useEffect(() => {
    if (runIdFromUrl && Number(runIdFromUrl) !== selectedRunId) {
      setSelectedRunId(Number(runIdFromUrl));
    }
  }, [runIdFromUrl]);

  // Load route points and stops
  useEffect(() => {
    let cancelled = false;
    getRoutes()
      .then((rts) => {
        if (!cancelled) setRoutes(rts || []);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message || 'Failed to load routes');
      });
    return () => {
      cancelled = true;
    };
  }, []);

  // Fetch stop arrival board on tick, run, or strategy change
  useEffect(() => {
    if (!selectedRunId) return;

    let cancelled = false;
    getBoard(selectedRunId, currentTick, strategy)
      .then((bd) => {
        if (!cancelled) {
          setBoardStops(bd.stops || []);
        }
      })
      .catch(() => {});

    return () => {
      cancelled = true;
    };
  }, [selectedRunId, currentTick, strategy]);

  // Selected route and live bus positions
  const currentRoute = routes[0] || null;
  const currentBuses = React.useMemo(() => {
    if (!timeline?.buses) return [];
    return Object.entries(timeline.buses).map(([busIdStr, busData]) => {
      const shownSeq = busData.shown?.[currentTick];
      const dataAgeS = busData.ageS?.[currentTick] ?? 0;
      const progress = shownSeq !== null && shownSeq !== undefined ? shownSeq / (totalTicks - 1) : 0;

      return {
        id: Number(busIdStr),
        pos: progress,
        shownSeq,
        dataAgeS,
      };
    });
  }, [timeline, currentTick, totalTicks]);

  return (
    <div className="page-container">
      <div style={{ marginBottom: '18px' }}>
        <h1>Live Transit Tracker</h1>
        <p className="sim-banner">
          Visualizing real-time vehicle positioning under different DCCN transport strategies (Simulated Data).
        </p>
      </div>

      <ErrorBanner message={error} onRetry={() => setError(null)} />

      {/* Control selectors bar */}
      <div
        className="card"
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: '16px',
          padding: '16px',
        }}
      >
        {/* Run Selector */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <label htmlFor="runSelect" style={{ fontSize: '14px', fontWeight: 600 }}>
            Trip Run:
          </label>
          <select
            id="runSelect"
            value={selectedRunId || ''}
            onChange={(e) => setSelectedRunId(Number(e.target.value))}
            style={{
              padding: '8px 12px',
              borderRadius: 'var(--radius)',
              border: '1px solid var(--line)',
              background: 'var(--card)',
              color: 'var(--ink)',
              minHeight: '40px',
            }}
          >
            {runs.map((r) => (
              <option key={r.id} value={r.id}>
                Run #{r.id} ({r.link?.loss ?? 0}% loss, {r.route?.name || 'Route 1'})
              </option>
            ))}
          </select>
        </div>

        {/* Strategy Switch */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
          <span style={{ fontSize: '14px', fontWeight: 600 }}>Strategy:</span>
          {Object.entries(STRATEGIES).map(([key, info]) => {
            const isSelected = strategy === key;
            return (
              <button
                key={key}
                type="button"
                className={`preset-chip ${isSelected ? 'active' : ''}`}
                onClick={() => setStrategy(key)}
                style={{
                  color: isSelected ? info.color : 'inherit',
                  borderColor: isSelected ? info.color : 'var(--line)',
                }}
              >
                <span
                  style={{
                    display: 'inline-block',
                    width: '8px',
                    height: '8px',
                    borderRadius: '50%',
                    backgroundColor: info.color,
                    marginRight: '6px',
                  }}
                />
                {info.shortName}
              </button>
            );
          })}
        </div>
      </div>

      {timelineLoading && (
        <div className="card" style={{ textAlign: 'center', padding: '36px' }}>
          <p>Loading transit tracking feed...</p>
        </div>
      )}

      {!timelineLoading && runs.length === 0 && (
        <EmptyState
          message="No trip simulations found in database. Run a trip in the Simulation Lab to inspect live playback."
          actionText="Open Simulation Lab"
          to="/lab"
        />
      )}

      {!timelineLoading && runs.length > 0 && (
        <>
          {/* Replay Scrubbing Controls */}
          <ReplayControls
            isPlaying={replay.isPlaying}
            currentTick={replay.currentTick}
            totalTicks={totalTicks}
            speed={replay.speed}
            onPlayPause={replay.toggle}
            onSpeedChange={replay.setSpeed}
            onSeek={replay.seek}
            onRestart={replay.reset}
          />

          {/* Schematic SVG Transit Line */}
          <RouteView
            route={currentRoute}
            buses={currentBuses}
            strategy={strategy}
            ticks={totalTicks}
          />

          {/* Passenger Arrival Board */}
          <StopBoard stops={boardStops} tick={replay.currentTick} routeStops={currentRoute?.stops} />

          <p className="sim-banner" style={{ textAlign: 'center', marginTop: '12px' }}>
            Showing run #{selectedRunId}, tick {replay.currentTick} of {totalTicks} ({replay.currentTick * 5} s into trip). All telematics data simulated.
          </p>
        </>
      )}
    </div>
  );
}
