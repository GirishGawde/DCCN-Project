// lib/format.js
export function formatSeconds(sec) {
  if (sec === null || sec === undefined) return '-';
  return `${sec} s`;
}

export function formatPercent(pct) {
  if (pct === null || pct === undefined) return '-';
  return `${pct}%`;
}

export function formatMeters(m) {
  if (m === null || m === undefined) return '-';
  return `${m} m`;
}

export function formatOverhead(oh) {
  if (oh === null || oh === undefined) return '-';
  return `${oh}x`;
}

export function formatTimeMinutesSeconds(seconds) {
  if (seconds === null || seconds === undefined) return '-';
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  if (mins === 0) return `${secs} s`;
  return `${mins}m ${secs}s`;
}

export function formatMss(seconds) {
  if (seconds === null || seconds === undefined || isNaN(seconds)) return '-';
  const total = Math.max(0, Math.round(seconds));
  const m = Math.floor(total / 60);
  const s = total % 60;
  return `${m}:${s.toString().padStart(2, '0')}`;
}

export function formatDateTime(dateStr) {
  if (!dateStr) return 'Recently';
  // Backend timestamps are stored in UTC (e.g. '2026-11-28T17:50:51').
  // If timezone is omitted, JavaScript parses ISO strings as local time by default,
  // which causes the displayed time to be wrong by the local UTC offset (e.g. 5h 30m in IST).
  // Appending 'Z' ensures Date correctly interprets it as UTC and converts to the user's exact local time.
  const utcStr = (!dateStr.endsWith('Z') && !/[+-]\d{2}:?\d{2}$/.test(dateStr))
    ? `${dateStr}Z`
    : dateStr;
  const d = new Date(utcStr);
  if (isNaN(d.getTime())) return dateStr;
  return d.toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  });
}
