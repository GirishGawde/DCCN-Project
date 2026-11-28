// pages/HistoryPage.jsx
import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import StrategyTable from '../components/StrategyTable';
import AgeChart from '../components/AgeChart';
import StatusBadge from '../components/StatusBadge';
import ErrorBanner from '../components/ErrorBanner';
import EmptyState from '../components/EmptyState';
import { getRuns, getRunDetail, deleteRun, getTimeline } from '../api/client';
import { formatSeconds, formatPercent, formatDateTime } from '../lib/format';
import { STATUS_KEYS } from '../lib/constants';

export default function HistoryPage() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [runs, setRuns] = useState([]);
  const [selectedRun, setSelectedRun] = useState(null);
  const [timelineData, setTimelineData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState(null);

  // Load history list
  const loadRuns = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getRuns(50);
      setRuns(data || []);
    } catch (err) {
      setError(err.message || 'Failed to load historical runs');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRuns();
  }, []);

  // When `id` URL param changes or is present, fetch run detail & timelines
  useEffect(() => {
    if (!id) {
      setSelectedRun(null);
      setTimelineData(null);
      return;
    }

    let cancelled = false;
    const fetchDetail = async () => {
      setLoading(true);
      setError(null);
      try {
        const detail = await getRunDetail(id);
        if (cancelled) return;

        const [tlNone, tlInorder, tlSelective] = await Promise.all([
          getTimeline(id, 'none'),
          getTimeline(id, 'inorder'),
          getTimeline(id, 'selective'),
        ]);

        if (cancelled) return;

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

        setSelectedRun(detail);
        setTimelineData(combined);
      } catch (err) {
        if (!cancelled) {
          setError(err.message || `Failed to load details for run #${id}`);
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    };

    fetchDetail();
    return () => {
      cancelled = true;
    };
  }, [id]);

  const handleDelete = async () => {
    if (!id || actionLoading) return;
    if (!window.confirm(`Delete simulation run #${id} and associated telemetry logs?`)) return;

    setActionLoading(true);
    try {
      await deleteRun(id);
      setSelectedRun(null);
      navigate('/history');
      await loadRuns();
    } catch (err) {
      alert(`Delete failed: ${err.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  return (
    <div className="page-container">
      <div style={{ marginBottom: '20px' }}>
        <h1>Simulation History</h1>
        <p className="sim-banner">Archive of completed experimental trip simulations (Simulated Data).</p>
      </div>

      <ErrorBanner message={error} onRetry={loadRuns} />

      {/* Main View: List of runs or specific Run Detail */}
      {!id ? (
        <div className="card">
          <div className="card-title-group" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h2>Recorded Simulation Runs</h2>
            <Link to="/lab" className="btn-primary" style={{ fontSize: '13px', minHeight: '36px' }}>
              + Run New Simulation
            </Link>
          </div>

          {loading ? (
            <div style={{ textAlign: 'center', padding: '36px' }}>Loading historical runs...</div>
          ) : runs.length === 0 ? (
            <EmptyState
              message="No previous simulation runs found. Create your first experiment in the Lab."
              actionText="Open Simulation Lab"
              to="/lab"
            />
          ) : (
            <div className="table-container">
              <table aria-label="History Runs Table">
                <thead>
                  <tr style={{ borderBottom: '2px solid var(--line)', color: 'var(--muted)', fontSize: '13px' }}>
                    <th>Run ID</th>
                    <th>Date & Time</th>
                    <th>Loss Rate</th>
                    <th>Outage</th>
                    <th>Selective Avg Age</th>
                    <th>Delivery %</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {runs.map((r) => {
                    const sel = r.summary?.selective || {};
                    const formattedDate = formatDateTime(r.createdAt);

                    return (
                      <tr key={r.id} style={{ borderBottom: '1px solid var(--line)' }}>
                        <td style={{ fontWeight: 600 }}>
                          <Link to={`/history/${r.id}`} style={{ color: 'var(--accent)', fontWeight: 700 }}>
                            #{r.id}
                          </Link>
                        </td>
                        <td style={{ fontSize: '13px', color: 'var(--muted)' }}>{formattedDate}</td>
                        <td className="tabular-nums">{r.link?.loss ?? 0}%</td>
                        <td>
                          {r.link?.outage?.enabled ? (
                            <span style={{ color: 'var(--danger)', fontSize: '12px', fontWeight: 600 }}>
                              Yes ({r.link.outage.startTick}–{r.link.outage.endTick})
                            </span>
                          ) : (
                            <span style={{ color: 'var(--muted)', fontSize: '12px' }}>No</span>
                          )}
                        </td>
                        <td className="tabular-nums" style={{ fontWeight: 600, color: 'var(--selective)' }}>
                          {formatSeconds(sel.avgAgeS)}
                        </td>
                        <td className="tabular-nums">{formatPercent(sel.deliveryPct)}</td>
                        <td>
                          <div style={{ display: 'flex', gap: '8px' }}>
                            <Link to={`/history/${r.id}`} className="btn-secondary" style={{ fontSize: '12px', minHeight: '30px', padding: '2px 8px' }}>
                              Details
                            </Link>
                            <Link to={`/?runId=${r.id}`} className="btn-secondary" style={{ fontSize: '12px', minHeight: '30px', padding: '2px 8px' }}>
                              Live View
                            </Link>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      ) : (
        /* Run Detail View */
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px', flexWrap: 'wrap', gap: '8px' }}>
            <Link to="/history" style={{ fontSize: '14px', display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
              ← Back to History List
            </Link>
            <div style={{ display: 'flex', gap: '8px' }}>
              <Link to={`/?runId=${id}`} className="btn-primary" style={{ fontSize: '13px', minHeight: '36px' }}>
                ▶ Open in Live View
              </Link>
              <button
                type="button"
                className="btn-danger"
                onClick={handleDelete}
                disabled={actionLoading}
                style={{ fontSize: '13px', minHeight: '36px' }}
              >
                {actionLoading ? 'Deleting...' : '🗑 Delete Run'}
              </button>
            </div>
          </div>

          {loading ? (
            <div className="card" style={{ textAlign: 'center', padding: '36px' }}>
              Loading run #{id} details...
            </div>
          ) : selectedRun ? (
            <>
              {/* Run metadata summary */}
              <div className="card">
                <h2>Simulation Run #{id} Configuration</h2>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '12px', marginTop: '12px' }}>
                  <div>
                    <span style={{ fontSize: '12px', color: 'var(--muted)' }}>Packet Loss</span>
                    <div className="tabular-nums" style={{ fontWeight: 600 }}>{selectedRun.link?.loss ?? 0}%</div>
                  </div>
                  <div>
                    <span style={{ fontSize: '12px', color: 'var(--muted)' }}>Delay & Jitter</span>
                    <div className="tabular-nums" style={{ fontWeight: 600 }}>{selectedRun.link?.delayTicks} ± {selectedRun.link?.jitterTicks} ticks</div>
                  </div>
                  <div>
                    <span style={{ fontSize: '12px', color: 'var(--muted)' }}>Outage Window</span>
                    <div style={{ fontWeight: 600 }}>{selectedRun.link?.outage?.enabled ? `Ticks ${selectedRun.link.outage.startTick}–${selectedRun.link.outage.endTick}` : 'None'}</div>
                  </div>
                  <div>
                    <span style={{ fontSize: '12px', color: 'var(--muted)' }}>Seed</span>
                    <div className="tabular-nums" style={{ fontWeight: 600 }}>{selectedRun.seed}</div>
                  </div>
                  {selectedRun.createdAt && (
                    <div>
                      <span style={{ fontSize: '12px', color: 'var(--muted)' }}>Executed At</span>
                      <div className="tabular-nums" style={{ fontWeight: 600 }}>{formatDateTime(selectedRun.createdAt)}</div>
                    </div>
                  )}
                </div>
              </div>

              {/* Protocol comparison table */}
              <StrategyTable summary={selectedRun.summary} />

              {/* Data age chart */}
              <AgeChart timelineData={timelineData} outage={selectedRun.link?.outage} />
            </>
          ) : null}
        </div>
      )}
    </div>
  );
}
