// pages/NotFoundPage.jsx
import React from 'react';
import { Link } from 'react-router-dom';

export default function NotFoundPage() {
  return (
    <div className="page-container">
      <h1>404 - Page Not Found</h1>
      <div className="card" style={{ marginTop: '16px' }}>
        <p>The requested page does not exist.</p>
        <p style={{ marginTop: '12px' }}>
          <Link to="/" style={{ color: 'var(--inorder)', fontWeight: 600 }}>Return to Live View</Link>
        </p>
      </div>
    </div>
  );
}
