// pages/AboutPage.jsx
import React from 'react';
import { STRATEGIES } from '../lib/constants';

export default function AboutPage() {
  return (
    <div className="page-container" style={{ maxWidth: '850px', margin: '0 auto' }}>
      <div style={{ marginBottom: '24px' }}>
        <h1>About Live Bus Tracker</h1>
        <p className="sim-banner">
          A Data Communication & Computer Networks (DCCN) study on real-time transit telemetry over degraded cellular links.
        </p>
      </div>

      {/* Architecture diagram built from HTML and CSS */}
      <div className="card">
        <h2>Network Architecture Overview</h2>
        <p className="sim-banner" style={{ marginBottom: '16px' }}>
          Physical to application flow: Vehicle telemetry transmission over an unreliable wireless link.
        </p>

        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))',
            gap: '12px',
            alignItems: 'center',
            padding: '16px 8px',
            background: 'var(--bg)',
            borderRadius: 'var(--radius)',
            border: '1px solid var(--line)',
            textAlign: 'center',
          }}
        >
          {/* Node 1: Bus */}
          <div style={{ background: 'var(--card)', padding: '12px', borderRadius: 'var(--radius)', border: '1px solid var(--line)' }}>
            <div style={{ fontSize: '24px' }}>🚌</div>
            <strong style={{ fontSize: '13px', display: 'block', marginTop: '4px' }}>Transit Bus</strong>
            <small style={{ color: 'var(--muted)', fontSize: '11px' }}>GPS + Telematics<br/>(22-byte frame)</small>
          </div>

          <div style={{ color: 'var(--muted)', fontWeight: 700, fontSize: '16px' }}>➔</div>

          {/* Node 2: Wireless Link */}
          <div style={{ background: 'var(--danger-bg)', padding: '12px', borderRadius: 'var(--radius)', border: '1px solid var(--danger)' }}>
            <div style={{ fontSize: '24px' }}>📡</div>
            <strong style={{ fontSize: '13px', display: 'block', marginTop: '4px', color: 'var(--danger)' }}>Unreliable Link</strong>
            <small style={{ color: 'var(--muted)', fontSize: '11px' }}>Loss • Jitter<br/>Bit-Flips • Outage</small>
          </div>

          <div style={{ color: 'var(--muted)', fontWeight: 700, fontSize: '16px' }}>➔</div>

          {/* Node 3: Server Engine */}
          <div style={{ background: 'var(--card)', padding: '12px', borderRadius: 'var(--radius)', border: '1px solid var(--line)' }}>
            <div style={{ fontSize: '24px' }}>⚙️</div>
            <strong style={{ fontSize: '13px', display: 'block', marginTop: '4px' }}>DCCN Engine</strong>
            <small style={{ color: 'var(--muted)', fontSize: '11px' }}>CRC-16 • Ordering<br/>Selective Resend</small>
          </div>

          <div style={{ color: 'var(--muted)', fontWeight: 700, fontSize: '16px' }}>➔</div>

          {/* Node 4: Website UI */}
          <div style={{ background: 'var(--selective-bg)', padding: '12px', borderRadius: 'var(--radius)', border: '1px solid var(--selective)' }}>
            <div style={{ fontSize: '24px' }}>🖥️</div>
            <strong style={{ fontSize: '13px', display: 'block', marginTop: '4px', color: 'var(--selective)' }}>Passenger Web UI</strong>
            <small style={{ color: 'var(--muted)', fontSize: '11px' }}>Live Bus Map<br/>Arrival Board</small>
          </div>
        </div>
      </div>

      {/* 1. The Problem */}
      <div className="card">
        <h2>1. The Problem</h2>
        <p style={{ marginTop: '8px', lineHeight: 1.6 }}>
          Public transit vehicles transmit real-time GPS locations and telematics to central dispatch servers over wireless cellular / IoT networks (LTE, 4G, 5G). In urban canyons, coastal corridors, and cell edge boundaries, wireless channels suffer from <strong>high packet loss</strong> (10–30%), <strong>variable latency/jitter</strong>, <strong>bit-level corruption</strong>, and <strong>intermittent coverage outages</strong>.
        </p>
        <p style={{ marginTop: '8px', lineHeight: 1.6 }}>
          Conventional transport approaches create significant dilemmas: standard TCP guarantees in-order delivery but causes severe <em>head-of-line blocking</em> when packets drop, freezing bus locations on passenger boards and causing sudden jumps. Standard UDP drops packets without recovery, leaving screens stale during bursts of loss.
        </p>
      </div>

      {/* 2. Three Protocol Strategies */}
      <div className="card">
        <h2>2. Protocol Strategies Evaluated</h2>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', marginTop: '12px' }}>
          {/* None */}
          <div style={{ padding: '14px 16px', background: 'var(--none-bg)', borderRadius: 'var(--radius)', borderLeft: '4px solid var(--none)' }}>
            <h3 style={{ color: 'var(--none)' }}>{STRATEGIES.none.name}</h3>
            <p style={{ fontSize: '14px', marginTop: '4px', lineHeight: 1.5 }}>
              UDP-like best-effort delivery. Displays whichever usable packet arrives most recently. Corrupted packets that fail checksums are dropped. No retransmissions or acknowledgments are performed. Stale out-of-order packets may overwrite newer data if reordered.
            </p>
          </div>

          {/* In Order */}
          <div style={{ padding: '14px 16px', background: 'var(--inorder-bg)', borderRadius: 'var(--radius)', borderLeft: '4px solid var(--inorder)' }}>
            <h3 style={{ color: 'var(--inorder)' }}>{STRATEGIES.inorder.name}</h3>
            <p style={{ fontSize: '14px', marginTop: '4px', lineHeight: 1.5 }}>
              TCP-like reliable in-order delivery. Lost or corrupted packets are retransmitted after a timeout (<code>2 × delay + 2</code> ticks) until delivered. The application only renders packets in strict sequence order, forcing newer received packets to wait in a buffer (head-of-line blocking), drastically inflating data age during network drops.
            </p>
          </div>

          {/* Selective */}
          <div style={{ padding: '14px 16px', background: 'var(--selective-bg)', borderRadius: 'var(--radius)', borderLeft: '4px solid var(--selective)' }}>
            <h3 style={{ color: 'var(--selective)' }}>{STRATEGIES.selective.name}</h3>
            <p style={{ fontSize: '14px', marginTop: '4px', lineHeight: 1.5 }}>
              Proposed application-layer telemetry protocol. Computes CRC-16 checksums to reject bit errors, discards network duplicates, and immediately renders the newest accepted position. When gaps occur, it selectively requests retransmissions <em>only</em> if the missing packet is no older than <code>maxAge</code> ticks. Older missing packets are intentionally skipped because newer position updates render them obsolete.
            </p>
          </div>
        </div>
      </div>

      {/* 3. Packet Format */}
      <div className="card">
        <h2>3. Binary Packet Format</h2>
        <p className="sim-banner" style={{ marginBottom: '12px' }}>
          Compact 22-byte telematics payload transmitted per bus tick (big-endian).
        </p>

        <div className="table-container">
          <table aria-label="Binary Packet Format Table" style={{ fontSize: '13px' }}>
            <thead>
              <tr style={{ borderBottom: '2px solid var(--line)', color: 'var(--muted)' }}>
                <th>Field</th>
                <th>Size</th>
                <th>Type</th>
                <th>Description</th>
              </tr>
            </thead>
            <tbody>
              <tr style={{ borderBottom: '1px solid var(--line)' }}>
                <td style={{ fontWeight: 600 }}>Bus ID</td>
                <td className="tabular-nums">2 bytes</td>
                <td>uint16</td>
                <td>Unique vehicle identifier</td>
              </tr>
              <tr style={{ borderBottom: '1px solid var(--line)' }}>
                <td style={{ fontWeight: 600 }}>Sequence Number</td>
                <td className="tabular-nums">4 bytes</td>
                <td>uint32</td>
                <td>Monotonically increasing sequence index (starts at 0)</td>
              </tr>
              <tr style={{ borderBottom: '1px solid var(--line)' }}>
                <td style={{ fontWeight: 600 }}>Timestamp</td>
                <td className="tabular-nums">4 bytes</td>
                <td>uint32</td>
                <td>Tick clock when packet was generated</td>
              </tr>
              <tr style={{ borderBottom: '1px solid var(--line)' }}>
                <td style={{ fontWeight: 600 }}>Latitude</td>
                <td className="tabular-nums">4 bytes</td>
                <td>int32</td>
                <td>GPS Latitude in microdegrees (WGS84 signed)</td>
              </tr>
              <tr style={{ borderBottom: '1px solid var(--line)' }}>
                <td style={{ fontWeight: 600 }}>Longitude</td>
                <td className="tabular-nums">4 bytes</td>
                <td>int32</td>
                <td>GPS Longitude in microdegrees (WGS84 signed)</td>
              </tr>
              <tr style={{ borderBottom: '1px solid var(--line)' }}>
                <td style={{ fontWeight: 600 }}>Speed</td>
                <td className="tabular-nums">2 bytes</td>
                <td>uint16</td>
                <td>Vehicle speed in centimeters per second</td>
              </tr>
              <tr style={{ borderBottom: '1px solid var(--line)' }}>
                <td style={{ fontWeight: 600 }}>Checksum</td>
                <td className="tabular-nums">2 bytes</td>
                <td>uint16</td>
                <td>CRC-16/CCITT-FALSE over first 20 bytes</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
