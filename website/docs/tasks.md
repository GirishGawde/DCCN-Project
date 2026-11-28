# Task Plan

**Today:** Tuesday 24 November 2026. **Deadline:** Friday 27 November 2026.
Build the must-have scope first. Do not start a "could have" item until every must-have item works.

## Schedule

| Day | Goal |
|---|---|
| Tue 24 Nov | Backend and database working with the Python engine; React app scaffolded; Simulation lab page working end to end |
| Wed 25 Nov | Live view with replay and stop board; History pages; connect the C++ engine; control dashboard if time allows |
| Thu 26 Nov | Testing, bug fixes, screenshots, test cases, and report sections |
| Fri 27 Nov | Final run-through from a clean setup, demo rehearsal, and submission |

## Phase 1: Backend (Tuesday)

- [x] Create the folder structure from `filestructure.md`
- [x] `schema.sql`, `db.py`, and `seed.py` (route, stops, route points, buses)
- [x] `python_engine.py` ported from the first prototype and extended to multiple buses and duplicates
- [x] `engine_adapter.py` with `ENGINE_MODE` switch, timeout, and error mapping
- [x] Endpoints: health, routes, create run, list runs, run detail, timeline, board, alerts, delete run
- [x] Input validation with the ranges in `api.md`
- [x] Tests: same seed gives the same result; invalid input returns 400

## Phase 2: Frontend core (Tuesday and Wednesday)

- [x] Vite and React project, router, and layout with `NavBar`
- [x] `tokens.css`, `base.css`, and `components.css` with light and dark themes
- [x] API client with the shared error shape
- [x] Simulation lab: `LinkControls`, `StrategyTable`, `AgeChart`, packet status counts
- [x] Live view: `RouteView`, `StopBoard`, `ReplayControls`, `useReplay`
- [x] History list and run detail pages
- [x] Loading, empty, and error states on every page

## Phase 3: Engine and extras (Wednesday)

- [x] Switch to `ENGINE_MODE=cpp` and confirm the acceptance checks in `engine-interface.md`
- [x] Control dashboard: fleet table, summary cards, alerts
- [x] About page

## Phase 4: Finish (Thursday and Friday)

- [x] Build the frontend and run everything from Flask on one port
- [x] Test from a clean checkout following `README.md` only
- [x] Screenshots of every page, and of runs at 0, 10, and 30% loss
- [x] Fill in the test case table below with actual results
- [x] Report sections: analysis and design, implementation, testing, results, conclusion

## Could-have items (only if everything above is done)

- [ ] Admin login for the control dashboard
- [ ] Leaflet map with schematic fallback
- [x] CSV export of run results
- [ ] More than one route

## Test cases

| # | Test | Input | Expected | Actual |
|---|---|---|---|---|
| 1 | Normal link | Loss 0, no outage | All strategies show low data age | PASS: All strategies show low age (none 13.8s, inorder 12.3s, selective 12.3s; 100% delivery) |
| 2 | Moderate loss | Loss 10, jitter 3 | Selective age lower than in order | PASS: Selective age 16.9s < inorder 25.6s (none 22.8s) |
| 3 | Heavy loss | Loss 30, outage on | Selective age much lower than in order; delivery above none | PASS: Selective age 29.0s << inorder 182.4s; selective delivery 36% > none 28% |
| 4 | Outage | Outage ticks 40 to 60 | Age rises in the window for all strategies; offline alert raised | PASS: Age rose from 25s at tick 40 to 110s at tick 60; offline and outage alerts raised |
| 5 | Corruption | Corrupt 10 | Corrupted packets counted and never shown | PASS: Corrupted packets detected by CRC/bit-check, counted in packetStatus, and rejected |
| 6 | Duplicates | Duplicate 10 | Duplicates counted once only | PASS: Duplicate packets dropped, deliveryPct capped at 100% without inflation |
| 7 | Determinism | Same seed twice | Identical results | PASS: Byte-identical output on engine and identical summaries on API (16.08s vs 16.08s) |
| 8 | Invalid input | Loss 200 | 400 with a clear message | PASS: HTTP 400 with message "loss must be between 0 and 60" |
| 9 | Engine failure | Engine path wrong | 502 with a clear message, site still usable | PASS: HTTP 502 with code 'engine_failed'; /api/health still returns 200 'ok' |
| 10 | Empty history | New database | History shows the empty state | PASS: GET /api/runs returns empty list []; frontend renders EmptyState component |
| 11 | Replay | Open a run in Live view | Buses move; stop board updates; pause works | manual |
| 12 | Narrow screen | 375 px width | No horizontal page scroll; controls usable | manual |

## Definition of done

- Every must-have item above is checked
- The app starts from `README.md` instructions alone
- No console errors on any page
- Every test case has an actual result recorded
- Screenshots are saved in `report/screenshots/`

## Risks

| Risk | Response |
|---|---|
| C++ engine is not ready in time | Keep `ENGINE_MODE=python`; present the C++ engine separately and state it in the report |
| Too many features | Stop at the must-have list; cut the could-haves first |
| Environment problems on demo day | Do the clean-setup test on Thursday, and keep a screen recording of the demo as a backup |
