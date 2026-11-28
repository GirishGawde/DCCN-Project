// components/StatusBadge.jsx
import React from 'react';

export default function StatusBadge({ status }) {
  let bg = 'var(--muted)';
  let color = '#fff';

  switch (status) {
    case 'accepted':
    case 'online':
      bg = 'var(--selective)';
      break;
    case 'recovered':
    case 'degraded':
      bg = 'var(--inorder)';
      break;
    case 'corrupted':
    case 'duplicate':
    case 'skipped':
      bg = 'var(--none)';
      break;
    case 'lost':
    case 'offline':
      bg = 'var(--danger)';
      break;
    default:
      break;
  }

  return (
    <span
      style={{
        display: 'inline-block',
        padding: '2px 8px',
        borderRadius: '12px',
        fontSize: '12px',
        fontWeight: 600,
        backgroundColor: bg,
        color: color,
        textTransform: 'capitalize',
      }}
    >
      {status}
    </span>
  );
}
