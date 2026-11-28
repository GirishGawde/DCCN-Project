# Instructions for the IDE Agent

Read this file first, then follow it for every task in the `website/` folder.

## Rules

1. Read the documents in `website/docs/` before writing code. If a document and your idea disagree, follow the document and ask before changing it.
2. Work on one task at a time, in the order of `tasks.md`. Do not start a "could have" item until all must-have items are done.
3. Do not invent endpoints, fields, tables, or file names. Use the exact names in `api.md`, `database.md`, and `filestructure.md`.
4. Keep strategy keys (`none`, `inorder`, `selective`) and status keys (`accepted`, `recovered`, `lost`, `corrupted`, `duplicate`, `skipped`) exactly as written.
5. API JSON uses `camelCase`; database columns use `snake_case`. Convert in the backend.
6. Validate all input on the server with the ranges in `api.md`. Use parameterized SQL only. Never build a shell command from user input.
7. Every page handles loading, empty, error, and success states.
8. Use CSS variables from `tokens.css`. Do not hard-code colors in components.
9. No external CDNs, fonts, or services; the site must work offline after installing packages.
10. Label simulated data as simulated in the interface.
11. Keep code small, readable, and commented where the DCCN logic is. Prefer clear code over clever code.
12. After each task, run the relevant tests or start the app, and report what you ran and what happened. If something fails, say so; do not hide it.
13. Do not modify `engine/` (the C++ code) unless the task says so.
14. Do not delete files you did not create.

## Commands

```
# Backend
cd website/backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python seed.py
python run.py                 # http://127.0.0.1:5000

# Frontend (development)
cd website/frontend
npm install
npm run dev                   # http://localhost:5173, proxies /api to port 5000

# Frontend (demo build, served by Flask)
npm run build
```

## Suggested prompts (give one at a time)

**1. Backend foundation**
> Read `website/docs/`. Create the backend in `website/backend` exactly as described in `filestructure.md`. Implement `schema.sql`, `db.py`, `seed.py`, and the Flask app factory with the error format from `api.md`. Add `GET /api/health` and `GET /api/routes`. Run `python seed.py` and `python run.py` and show me the output of both endpoints.

**2. Python engine and runs**
> Implement `services/python_engine.py` following `engine-interface.md` (three strategies, multiple buses, duplicates, deterministic by seed), `services/engine_adapter.py` with `ENGINE_MODE`, validation, and the run endpoints in `api.md` (create, list, detail, timeline, board, delete). Write tests for determinism and invalid input, run them, and show the results.

**3. Frontend scaffold**
> Create the Vite React app in `website/frontend` per `filestructure.md`. Set up routing, `NavBar`, the design tokens from `ui-design.md` (light and dark), the API client, and empty pages. Configure the dev proxy. Run `npm run dev` and confirm the navigation works.

**4. Simulation lab**
> Build `LabPage` with `LinkControls`, `StrategyTable`, `AgeChart`, and the packet status counts, using `POST /api/runs` and `GET /api/runs/{id}/timeline`. Include loading, error, and empty states. Test runs at loss 0, 10, and 30 and show screenshots or the rendered values.

**5. Live view**
> Build `LivePage` with `RouteView` (schematic SVG), `StopBoard`, `ReplayControls`, and the `useReplay` hook, using the timeline and board endpoints. The strategy switch changes which timeline is shown.

**6. History and run detail**
> Build `HistoryPage` and the run detail page with delete and "open in Live view".

**7. Engine integration**
> Set `ENGINE_MODE=cpp` and `ENGINE_PATH`. Run the acceptance checks from `engine-interface.md` against the C++ binary and report which pass and which fail. Do not change the C++ code; list any mismatches.

**8. Control dashboard and About page** (if time allows)
> Build `ControlPage` and `AboutPage` per `ui-design.md`.

**9. Finish**
> Build the frontend, serve it from Flask on port 5000, and verify every page from a clean setup using only `README.md`. List anything that does not work.
