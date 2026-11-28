// components/ErrorBanner.jsx
import React from 'react';

export default function ErrorBanner({ message, onRetry }) {
  if (!message) return null;
  return (
    <div
      style={{
        backgroundColor: 'rgba(180, 35, 24, 0.1)',
        border: '1px solid var(--danger)',
        color: 'var(--danger)',
        padding: '12px 16px',
        borderRadius: 'var(--radius)',
        marginBottom: '16px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        gap: '12px',
      }}
    >
      <div>
        <strong>Error: </strong>
        <span>{message}</span>
      </div>
      {onRetry && (
        <button
          onClick={onRetry}
          style={{
            background: 'var(--danger)',
            color: '#fff',
            border: 'none',
            padding: '6px 12px',
            borderRadius: '4px',
            fontWeight: 600,
          }}
        >
          Retry
        </button>
      )}
    </div>
  );
}
