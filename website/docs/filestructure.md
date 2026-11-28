# File Structure

## 1. Project layout

```
project-root/
  engine/                     C++ DCCN engine (written separately)
  packet-tracer/              .pkt files and screenshots
  report/                     report drafts and diagrams
  website/
    README.md                 how to install and run
    docs/                     these documents
    backend/
    frontend/
```

If the engine folder is somewhere else, change `ENGINE_PATH` instead of moving files.

## 2. Backend

```
backend/
  run.py                      starts the server (also serves frontend/dist in demo mode)
  requirements.txt            flask, flask-cors
  schema.sql                  table definitions
  seed.py                     inserts the demo route, stops, and buses
  app/
    __init__.py               create_app(): config, blueprints, error handlers
    config.py                 reads environment variables
    db.py                     connection helper, init_db(), query helpers
    errors.py                 ApiError class and JSON error handlers
    routes/
      health.py               GET /api/health
      routes_api.py           GET /api/routes
      runs.py                 create, list, detail, timeline, board
      alerts.py               GET /api/alerts
      auth.py                 optional admin login
    services/
      engine_adapter.py       run_simulation(): chooses C++ or Python engine
      python_engine.py        fallback simulator (ported from the first prototype)
      validation.py           validates and clamps request values
      board.py                predicted and actual arrival calculation
      alerts.py               builds alerts from packet data
  tests/
    test_runs.py              API and determinism tests
    test_engine_adapter.py    adapter and error handling tests
```

## 3. Frontend

```
frontend/
  package.json
  vite.config.js              dev proxy: /api -> http://127.0.0.1:5000
  index.html
  src/
    main.jsx                  app entry
    App.jsx                   layout and routes
    api/
      client.js               fetch wrapper and error handling
      runs.js                 run-related calls
    pages/
      LivePage.jsx            map, buses, stop board, replay controls
      LabPage.jsx             link controls, run, results
      ControlPage.jsx         fleet table and alerts
      HistoryPage.jsx         saved runs and detail
      AboutPage.jsx           concepts explained
      NotFoundPage.jsx
    components/
      NavBar.jsx
      LinkControls.jsx        sliders and outage toggle
      StrategyTable.jsx       comparison table
      AgeChart.jsx            data age over time (Recharts)
      RouteView.jsx           schematic route with moving buses
      StopBoard.jsx           stop list with actual and predicted arrival
      ReplayControls.jsx      play, pause, speed, tick slider
      AlertList.jsx
      StatusBadge.jsx
      EmptyState.jsx
      ErrorBanner.jsx
    hooks/
      useRun.js               loads one run and timeline
      useReplay.js            tick clock for replay
    lib/
      format.js               seconds, percent, and date formatting
      constants.js            strategy names and colors
    styles/
      tokens.css              colors, spacing, type (light and dark)
      base.css                resets and element styles
      components.css          component styles
```

## 4. Naming conventions

- React components: `PascalCase.jsx`, one component per file
- Hooks: `useSomething.js`
- Python modules: `snake_case.py`
- API JSON fields: `camelCase`
- Database columns: `snake_case` (the backend converts between the two)
- Strategy keys everywhere: `none`, `inorder`, `selective`
- Status keys everywhere: `accepted`, `recovered`, `lost`, `corrupted`, `duplicate`, `skipped`

## 5. What not to commit

`node_modules/`, `frontend/dist/`, `backend/bustrack.db`, `__pycache__/`, `.env`
