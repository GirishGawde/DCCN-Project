// components/Tooltip.jsx
import React from 'react';

/**
 * Accessible inline tooltip component.
 * Displays a small '?' badge that shows helpful plain-language explanations on hover or focus.
 */
export default function Tooltip({ text }) {
  if (!text) return null;

  return (
    <span className="help-tooltip-container" tabIndex={0} role="tooltip" aria-label={text}>
      <span className="help-icon" aria-hidden="true">?</span>
      <span className="help-tooltip">{text}</span>
    </span>
  );
}
