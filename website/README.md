# BusTrack Website

Live bus tracking over an unreliable network, with a simulation lab that compares three data delivery strategies. Part of the CMP-303 DCCN mini project (submission 27 November 2026). All GPS positions and network loss are simulated.

## Requirements

- Python 3.10 or newer
- Node.js 18 or newer
- (Optional) the compiled C++ engine at `../engine/build/bus_engine.exe`

## Run in development

```
# Terminal 1: backend
cd website/backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python seed.py
python run.py

# Terminal 2: frontend
cd website/frontend
npm install
npm run dev
```

Open http://localhost:5173.

## Run as a single app (demo and submission)

```
cd website/frontend
npm install
npm run build

cd ../backend
python run.py
```

Open http://127.0.0.1:5000.

## Use the C++ engine

```
set ENGINE_MODE=cpp
set ENGINE_PATH=..\engine\build\bus_engine.exe
python run.py
```

Without these settings the backend uses the built-in Python simulator.

## Documentation

| File | Contents |
|---|---|
| `docs/project.md` | Purpose, users, scope, success criteria |
| `docs/architecture.md` | Components, data flow, stack, configuration |
| `docs/filestructure.md` | Every folder and file, naming rules |
| `docs/api.md` | Endpoints, request and response examples, errors |
| `docs/database.md` | Tables, relationships, seed data |
| `docs/ui-design.md` | Pages, wireframes, components, design tokens |
| `docs/engine-interface.md` | JSON contract for the C++ engine, packet format, acceptance checks |
| `docs/tasks.md` | Schedule, checklist, test cases |
| `docs/agent-instructions.md` | Rules and prompts for the IDE agent |
