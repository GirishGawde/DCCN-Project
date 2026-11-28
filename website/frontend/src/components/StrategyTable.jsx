// components/StrategyTable.jsx
import React from 'react';
import { STRATEGIES, GLOSSARY } from '../lib/constants';
import { formatSeconds, formatPercent, formatMeters, formatOverhead } from '../lib/format';
import Tooltip from './Tooltip';

export default function StrategyTable({ summary }) {
  if (!summary) return null;

  // Determine best values across strategies for highlights
  // Lower is better: avgAgeS, maxAgeS, errorM, overhead
  // Higher is better: deliveryPct
  const keys = ['none', 'inorder', 'selective'];
  
  const minAvgAge = Math.min(...keys.map((k) => summary[k]?.avgAgeS ?? Infinity));
  const minWorstAge = Math.min(...keys.map((k) => summary[k]?.maxAgeS ?? Infinity));
  const minError = Math.min(...keys.map((k) => summary[k]?.errorM ?? Infinity));
  const maxDelivery = Math.max(...keys.map((k) => summary[k]?.deliveryPct ?? -Infinity));
  const minOverhead = Math.min(...keys.map((k) => summary[k]?.overhead ?? Infinity));

  return (
    <div className="card">
      <div className="card-title-group">
        <h2>Protocol Strategy Comparison</h2>
        <p className="sim-banner">
          Comparing telemetry accuracy and overhead across all simulated vehicles (Simulated Data).
        </p>
      </div>

      <div className="table-container">
        <table aria-label="Strategy Performance Comparison Table">
          <thead>
            <tr style={{ borderBottom: '2px solid var(--line)', color: 'var(--muted)', fontSize: '13px' }}>
              <th>Strategy</th>
              <th>
                Avg Data Age <Tooltip text={GLOSSARY.dataAge} />
              </th>
              <th>Worst Age</th>
              <th>Map Error</th>
              <th>
                Delivery % <Tooltip text={GLOSSARY.delivery} />
              </th>
              <th>
                Overhead <Tooltip text={GLOSSARY.overhead} />
              </th>
            </tr>
          </thead>
          <tbody>
            {keys.map((key) => {
              const strat = STRATEGIES[key];
              const m = summary[key] || {};

              const isBestAvg = m.avgAgeS !== undefined && m.avgAgeS === minAvgAge;
              const isBestWorst = m.maxAgeS !== undefined && m.maxAgeS === minWorstAge;
              const isBestError = m.errorM !== undefined && m.errorM === minError;
              const isBestDelivery = m.deliveryPct !== undefined && m.deliveryPct === maxDelivery;
              const isBestOverhead = m.overhead !== undefined && m.overhead === minOverhead;

              return (
                <tr key={key} style={{ borderBottom: '1px solid var(--line)' }}>
                  <td style={{ fontWeight: 600, color: strat.color }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span
                        style={{
                          width: '12px',
                          height: '12px',
                          borderRadius: '50%',
                          backgroundColor: strat.color,
                          flexShrink: 0,
                        }}
                      />
                      <div>
                        <div>{strat.name}</div>
                        <small style={{ color: 'var(--muted)', fontWeight: 400 }}>
                          {strat.description}
                        </small>
                      </div>
                    </div>
                  </td>
                  <td>
                    <span className="tabular-nums">{formatSeconds(m.avgAgeS)}</span>
                    {isBestAvg && <span className="best-badge">Best</span>}
                  </td>
                  <td>
                    <span className="tabular-nums">{formatSeconds(m.maxAgeS)}</span>
                    {isBestWorst && <span className="best-badge">Best</span>}
                  </td>
                  <td>
                    <span className="tabular-nums">{formatMeters(m.errorM)}</span>
                    {isBestError && <span className="best-badge">Best</span>}
                  </td>
                  <td>
                    <span className="tabular-nums">{formatPercent(m.deliveryPct)}</span>
                    {isBestDelivery && <span className="best-badge">Best</span>}
                  </td>
                  <td>
                    <span className="tabular-nums">{formatOverhead(m.overhead)}</span>
                    {isBestOverhead && <span className="best-badge">Best</span>}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
