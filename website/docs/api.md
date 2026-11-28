# API Reference

Base path: `/api`. All requests and responses are JSON. Field names use `camelCase`. One tick equals 5 seconds.

## Error format

```json
{ "error": { "code": "invalid_input", "message": "loss must be between 0 and 60" } }
```

| Status | Code | When |
|---|---|---|
| 400 | `invalid_input` | A value is missing, wrong type, or out of range |
| 401 | `unauthorized` | Login required (only if auth is enabled) |
| 404 | `not_found` | Run or route does not exist |
| 502 | `engine_failed` | Engine crashed or returned invalid output |
| 504 | `engine_timeout` | Engine exceeded `ENGINE_TIMEOUT_S` |

## Health

`GET /api/health`
```json
{ "status": "ok", "engineMode": "python", "version": "1.0.0" }
```

## Routes

`GET /api/routes` returns all routes with stops and the line to draw.
```json
[{
  "id": 1, "name": "Panjim to Goa University", "lengthKm": 6.0,
  "stops": [{ "id": 1, "name": "Panjim Bus Stand", "pos": 0.0 }],
  "points": [{ "lat": 15.4989, "lon": 73.8278 }]
}]
```
`pos` is the stop's position along the route from 0.0 to 1.0.

## Create a run

`POST /api/runs`
```json
{
  "routeId": 1,
  "buses": 3,
  "ticks": 120,
  "seed": 42,
  "link": {
    "loss": 10, "delayTicks": 2, "jitterTicks": 3,
    "corrupt": 2, "duplicate": 1,
    "outage": { "enabled": true, "startTick": 40, "endTick": 60 }
  }
}
```
`loss`, `corrupt`, and `duplicate` are percentages.

| Field | Range | Default |
|---|---|---|
| `buses` | 1 to 10 | 1 |
| `ticks` | 30 to 300 | 120 |
| `loss` | 0 to 60 | 10 |
| `delayTicks` | 0 to 10 | 2 |
| `jitterTicks` | 0 to 10 | 3 |
| `corrupt` | 0 to 30 | 2 |
| `duplicate` | 0 to 20 | 1 |
| `seed` | integer | 42 |

Response `201`:
```json
{
  "id": 17, "createdAt": "2026-11-25T10:30:00", "status": "done",
  "summary": {
    "none":      { "avgAgeS": 27.0, "maxAgeS": 105, "errorM": 270, "deliveryPct": 74, "overhead": 1.0 },
    "inorder":   { "avgAgeS": 45.9, "maxAgeS": 140, "errorM": 459, "deliveryPct": 100, "overhead": 1.48 },
    "selective": { "avgAgeS": 25.2, "maxAgeS": 105, "errorM": 252, "deliveryPct": 82, "overhead": 1.08 }
  }
}
```
Summary values are averaged over all buses.

## List runs

`GET /api/runs?limit=20` returns newest first.
```json
[{ "id": 17, "createdAt": "...", "params": { "...": "..." }, "summary": { "...": "..." } }]
```

## Run detail

`GET /api/runs/{id}` returns the run, its parameters, per-bus and per-strategy metrics, and packet status counts.
```json
{
  "id": 17, "params": { "...": "..." },
  "buses": [{ "id": 1, "name": "Bus 1" }],
  "results": {
    "1": { "selective": { "avgAgeS": 25.2, "maxAgeS": 105, "errorM": 252, "deliveryPct": 82, "overhead": 1.08 } }
  },
  "packetStatus": { "1": { "accepted": 90, "recovered": 6, "lost": 14, "corrupted": 3, "duplicate": 1, "skipped": 6 } }
}
```

## Timeline (for live replay and the age chart)

`GET /api/runs/{id}/timeline?strategy=selective`
```json
{
  "ticks": 120, "tickSeconds": 5,
  "buses": {
    "1": { "shown": [null, 0, 1, 1, 3], "ageS": [5, 5, 5, 10, 5] }
  }
}
```
`shown[t]` is the sequence number of the newest packet the app is showing at tick `t`, or `null` before the first packet. The bus's shown route position is `shown[t] / (ticks)` along the route (progress per tick is `1 / ticks`). `ageS[t]` is the data age in seconds.

## Stop board

`GET /api/runs/{id}/board?tick=60&strategy=selective`
```json
{
  "tick": 60,
  "stops": [
    { "stopId": 4, "name": "Dona Paula Junction", "busId": 1, "actualS": 0, "predictedS": 25 }
  ]
}
```
Only stops still ahead of the bus are listed. `actualS` is the true time to arrival and `predictedS` is the estimate from the position shown.

## Alerts

`GET /api/alerts?runId=17`
```json
[{ "id": 5, "runId": 17, "busId": 2, "type": "offline", "tick": 48, "message": "Bus 2 silent for 6 ticks" }]
```
Alert types: `offline`, `high_loss`, `outage`.

## Delete a run

`DELETE /api/runs/{id}` returns `204`.

## Auth (optional, only if the control dashboard is protected)

- `POST /api/auth/login` with `{ "password": "..." }` sets a session cookie and returns `{ "ok": true }`
- `POST /api/auth/logout`
- `GET /api/auth/me` returns `{ "authenticated": true }`
