// lib/constants.js
export const STRATEGIES = {
  none: {
    key: 'none',
    name: 'None (UDP-like)',
    shortName: 'None',
    color: 'var(--none)',
    colorCode: '#c2570c',
    description: 'Shows whatever packet arrives without retransmissions; unusable packets are dropped.',
  },
  inorder: {
    key: 'inorder',
    name: 'In Order (TCP-like)',
    shortName: 'In Order',
    color: 'var(--inorder)',
    colorCode: '#2459c9',
    description: 'Retransmits lost packets until delivered; missing packets block all later updates.',
  },
  selective: {
    key: 'selective',
    name: 'Selective (Proposed)',
    shortName: 'Selective',
    color: 'var(--selective)',
    colorCode: '#167a3c',
    description: 'Immediately shows the newest packet and only recovers recent gaps, skipping expired ones.',
  },
};

export const GLOSSARY = {
  dataAge: 'Seconds elapsed since the displayed bus position was sampled on the vehicle.',
  jitter: 'Random arrival delay variation caused by wireless multi-path and cell tower buffering.',
  overhead: 'Average number of radio transmissions sent per successful vehicle position update.',
  delivery: 'Percentage of vehicle packets successfully received and usable by the application.',
  loss: 'Percentage of radio packets lost over the wireless link due to attenuation or noise.',
  delay: 'Baseline propagation and queuing time required for a packet to reach the server.',
  corruption: 'Radio packets corrupted with bit-level flips, detected and rejected by CRC-16.',
  duplicate: 'Duplicate packet copies arriving from multi-path reflections or network retries.',
  outage: 'Simulated blackout period (tunnel, dense canyon) where all transmissions fail.',
};

export const STATUS_KEYS = {
  accepted: { label: 'Accepted', color: 'var(--selective)', bg: 'var(--selective-bg)' },
  recovered: { label: 'Recovered', color: 'var(--inorder)', bg: 'var(--inorder-bg)' },
  skipped: { label: 'Skipped', color: 'var(--muted)', bg: 'var(--bg-subtle)' },
  lost: { label: 'Lost', color: 'var(--danger)', bg: 'var(--danger-bg)' },
  corrupted: { label: 'Corrupted', color: 'var(--warning)', bg: 'var(--warning-bg)' },
  duplicate: { label: 'Duplicate', color: 'var(--none)', bg: 'var(--none-bg)' },
};
