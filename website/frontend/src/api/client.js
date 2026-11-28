// api/client.js - API client with standardized error handling
export async function apiFetch(endpoint, options = {}) {
  const url = endpoint.startsWith('/') ? endpoint : `/${endpoint}`;
  
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };

  const response = await fetch(url, {
    ...options,
    headers,
  });

  if (response.status === 204) {
    return null;
  }

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    const errorMsg = data?.error?.message || `Request failed with status ${response.status}`;
    const err = new Error(errorMsg);
    err.code = data?.error?.code || 'unknown_error';
    err.status = response.status;
    throw err;
  }

  return data;
}

export const getHealth = () => apiFetch('/api/health');
export const getRoutes = () => apiFetch('/api/routes');
export const getRuns = (limit = 20) => apiFetch(`/api/runs?limit=${limit}`);
export const getRunDetail = (id) => apiFetch(`/api/runs/${id}`);
export const createRun = (body) => apiFetch('/api/runs', { method: 'POST', body: JSON.stringify(body) });
export const deleteRun = (id) => apiFetch(`/api/runs/${id}`, { method: 'DELETE' });
export const getTimeline = (id, strategy = 'selective') => apiFetch(`/api/runs/${id}/timeline?strategy=${strategy}`);
export const getBoard = (id, tick = 0, strategy = 'selective') => apiFetch(`/api/runs/${id}/board?tick=${tick}&strategy=${strategy}`);
export const getAlerts = (runId) => apiFetch(`/api/alerts?runId=${runId}`);
