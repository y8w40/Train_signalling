# Train Traffic System

A Python desktop tool for defining a rail network, scheduling departures
with automatic conflict detection, and computing shortest routes by distance.

Built as coursework for [Assessment-CSC_44102-2026-SEM1-A-Foundation-of-Programming-and-Software-Engineering]. Two front ends share one core:
- `cli.py` — text-based interface
- `gui.py` — Tkinter interface

## Requirements
- Python 3.10+
- Tkinter (bundled with Python; verify with `python -m tkinter`)

## Running

### CLI
    python cli.py
Data is saved to and loaded from `data/network.json`.

### GUI
    python gui.py
Use **Load…** to open `data/sample_network.json`, then try the **Routes** tab
with `KEE` -> `MAN` (expects 68 km, 85 min).

### Tests
    python -m unittest discover -s tests -v

## Features
- Add/remove stations, trains, and segments
- Schedule departures with automatic 10-minute conflict detection
- Shortest-route finder (Dijkstra, weighted by distance)
- Timetable sorted by departure time, filterable by station
- Delay reports sorted by delay length
- JSON persistence

## Structure
    core/
      models.py     -- dataclasses
      network.py    -- Dijkstra, conflict detection (pure functions)
      storage.py    -- JSON load/save
      manager.py    -- TrafficManager: all business logic
    cli.py          -- text front end
    gui.py          -- Tkinter front end
    tests/          -- 18 unit tests
    data/           -- sample network
