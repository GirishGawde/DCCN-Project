// components/NavBar.jsx
import React from 'react';
import { NavLink } from 'react-router-dom';
import { useReplay } from '../hooks/useReplay';

export default function NavBar() {
  const { isPlaying, currentTick } = useReplay();

  return (
    <header className="navbar" role="banner">
      <div className="navbar-container">
        <NavLink to="/" className="navbar-brand" aria-label="Live Bus Tracker Home">
          <span style={{ fontSize: '20px' }}>🚌</span>
          <span>Live Bus Tracker</span>
          {isPlaying && (
            <span
              style={{
                fontSize: '11px',
                fontWeight: 600,
                color: 'var(--success)',
                background: 'var(--success-bg, rgba(22, 122, 60, 0.12))',
                padding: '2px 8px',
                borderRadius: '10px',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '4px',
                marginLeft: '6px',
              }}
            >
              ● Live Tick {currentTick}
            </span>
          )}
        </NavLink>
        <nav className="navbar-links" aria-label="Main Navigation">
          <NavLink to="/" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`} end>
            Live
          </NavLink>
          <NavLink to="/lab" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            Simulation Lab
          </NavLink>
          <NavLink to="/control" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            Control
          </NavLink>
          <NavLink to="/history" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            History
          </NavLink>
          <NavLink to="/about" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            About
          </NavLink>
        </nav>
      </div>
    </header>
  );
}
