// components/EmptyState.jsx
import React from 'react';

export default function EmptyState({ message, actionText, onAction }) {
  return (
    <div
      className="card"
      style={{
        textAlign: 'center',
        padding: '48px 24px',
        color: 'var(--muted)',
      }}
    >
      <div style={{ fontSize: '32px', marginBottom: '12px' }}>📊</div>
      <p style={{ fontSize: '16px', marginBottom: actionText ? '16px' : '0' }}>{message}</p>
      {actionText && onAction && (
        <button
          onClick={onAction}
          style={{
            background: 'var(--inorder)',
            color: '#fff',
            border: 'none',
            padding: '8px 16px',
            borderRadius: 'var(--radius)',
            fontWeight: 600,
          }}
        >
          {actionText}
        </button>
      )}
    </div>
  );
}
