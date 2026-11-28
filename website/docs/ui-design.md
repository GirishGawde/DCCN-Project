# UI Design

## 1. Principles

- Clear before clever: every screen answers one question
- Real labels and numbers; no placeholder text in the final build
- Works offline and on a phone-width screen
- Simulated data is always labeled as simulated
- The three strategies always use the same names and colors

## 2. Pages and routes

| Route | Page | Question it answers |
|---|---|---|
| `/` | Live view | Where is my bus and when does it reach my stop? |
| `/lab` | Simulation lab | How do the strategies behave when the network is bad? |
| `/control` | Control dashboard | Which buses and links need attention? |
| `/history` | History | What did earlier runs show? |
| `/history/:id` | Run detail | What happened in this run? |
| `/about` | About | How does it work? |

## 3. Layout

A top navigation bar with the product name and five links (Live, Lab, Control, History, About). Content sits in a centered column up to 1100 px wide. Cards group related content. On narrow screens the navigation collapses to a horizontal scroll row and two-column areas stack.

## 4. Page wireframes

### Live view
```
[Run selector]  [Strategy: None | In order | Selective]  [Play/Pause] [Speed] [Tick slider]
+-------------------------------------------+  +---------------------------+
| Route line with stops and moving buses     |  | Stop board                |
| o----o----o--[B1]--o----o----o             |  | Stop     Actual  Predicted|
| Bus labels show data age                   |  | Miramar  120 s   135 s    |
+-------------------------------------------+  +---------------------------+
Status line: "Showing run #17, tick 62 of 120 (simulated data)"
```

### Simulation lab
```
Link conditions card: loss, delay, jitter, corruption, duplicates, outage toggle and window, seed, buses
[Run trip]
Comparison table: strategy | avg age | worst age | map error | delivered | packets per update
Data age chart (line per strategy, outage window shaded)
Packet status counts for the selective strategy
```

### Control dashboard
```
Summary cards: buses online | buses offline | average data age | packets lost
Fleet table: bus | status | last update age | delivery % | alerts
Alert list: time, bus, type, message
```

### History
A table of runs (id, date, loss, selective age, delivered). Clicking a row opens the detail page with the same comparison table and chart as the lab, plus a button to open the run in the Live view and a delete button.

### About
Short sections: the problem, the three strategies, the packet format, and how each DCCN concept appears in the project, written for a first-time visitor.

## 5. Components

| Component | Purpose |
|---|---|
| `LinkControls` | Sliders and toggles with live value labels |
| `StrategyTable` | Comparison of the three strategies |
| `AgeChart` | Data age over time, outage window shaded |
| `RouteView` | Schematic route with stops and buses (SVG) |
| `StopBoard` | Actual and predicted arrival per stop |
| `ReplayControls` | Play, pause, speed, and tick slider |
| `AlertList` | Alerts with type badges |
| `StatusBadge` | Online, offline, or degraded |
| `EmptyState` | Message and action when there is no data |
| `ErrorBanner` | Readable error with a retry button |

## 6. States every page must handle

- **Loading:** skeleton or short text, never a blank page
- **Empty:** explains what to do (for example, "No runs yet. Open the Simulation lab and run a trip.")
- **Error:** shows the API message and a retry button
- **Success:** the normal view

## 7. Design tokens

Define in `styles/tokens.css` as CSS variables, with a dark set under `prefers-color-scheme: dark`.

| Token | Light | Dark |
|---|---|---|
| `--bg` | `#f3f5f7` | `#10161c` |
| `--card` | `#ffffff` | `#18212a` |
| `--ink` | `#16202a` | `#e8edf1` |
| `--muted` | `#5b6773` | `#94a1ad` |
| `--line` | `#d9dee3` | `#2a3541` |
| `--none` | `#c2570c` | `#f08a3c` |
| `--inorder` | `#2459c9` | `#6b97f2` |
| `--selective` | `#167a3c` | `#4cc27a` |
| `--danger` | `#b42318` | `#f97066` |

- Typography: system font stack (`"Segoe UI", system-ui, sans-serif`); body 15 px, headings 26, 20, and 17 px
- Spacing scale: 4, 8, 12, 16, 24, 32 px
- Cards: 1 px border, 8 px radius, no heavy shadows
- Strategy colors are used for lines, dots, and badges; never use color alone, always add the strategy name

## 8. Accessibility

- All controls reachable by keyboard with a visible focus outline
- Labels on every input; text contrast at least 4.5:1
- Chart has a text summary and the data table beside it
- Moving buses also show their data age as text, not only motion

## 9. Map note

The default `RouteView` is a schematic SVG line, which works without internet. Real map tiles (Leaflet) are optional and must fall back to the schematic view if tiles fail to load.
