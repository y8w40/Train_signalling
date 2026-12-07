"""Text-based front end for the train traffic system.

This module contains NO business logic and NO state. Every operation
delegates to TrafficManager. Input parsing and printing happen here.
"""

from __future__ import annotations
from core.manager import TrafficManager

DATA_PATH = "data/network.json"


def _print_table(headers, rows):
    """Small fixed-width table printer (no external deps)."""
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(str(cell)))
    line = "  ".join(h.ljust(widths[i]) for i, h in enumerate(headers))
    print(line)
    print("-" * len(line))
    for row in rows:
        print("  ".join(str(c).ljust(widths[i]) for i, c in enumerate(row)))


def _ask(prompt, default=None):
    val = input(prompt).strip()
    return val if val else default


def handle_add_station(m: TrafficManager):
    code = _ask("Station code: ")
    name = _ask("Station name: ")
    try:
        m.add_station(code, name)
        print(f"Added station {code}.")
    except ValueError as e:
        print(f"Error: {e}")


def handle_add_train(m: TrafficManager):
    tid = _ask("Train id: ")
    name = _ask("Train name: ")
    cap = _ask("Capacity: ")
    try:
        m.add_train(tid, name, int(cap))
        print(f"Added train {tid}.")
    except (ValueError, TypeError) as e:
        print(f"Error: {e}")


def handle_add_segment(m: TrafficManager):
    a = _ask("From station code: ")
    b = _ask("To station code: ")
    km = _ask("Distance (km): ")
    mins = _ask("Travel time (min): ")
    try:
        m.add_segment(a, b, int(km), int(mins))
        print(f"Added segment {a} <-> {b}.")
    except (ValueError, TypeError) as e:
        print(f"Error: {e}")


def handle_schedule(m: TrafficManager):
    did = _ask("Departure id: ")
    tid = _ask("Train id: ")
    route_str = _ask("Route (comma-separated station codes): ")
    depart = _ask("Departure time (HH:MM): ")
    route = [c.strip() for c in route_str.split(",") if c.strip()]
    try:
        m.schedule_departure(did, tid, route, depart)
        print(f"Scheduled {did}.")
    except ValueError as e:
        print(f"Error: {e}")


def handle_route(m: TrafficManager):
    a = _ask("From station code: ")
    b = _ask("To station code: ")
    try:
        km, path, mins = m.shortest_route(a, b)
    except ValueError as e:
        print(f"Error: {e}")
        return
    if km is None:
        print("No route found.")
    else:
        print(f"Shortest route: {' -> '.join(path)}")
        print(f"Total distance: {km} km, total travel time: {mins} min")


def handle_timetable(m: TrafficManager):
    station = _ask("Filter by station code (blank = all): ", default=None)
    rows = [
        (d.did, d.tid, " -> ".join(d.route), d.depart_at, d.delay_min or "")
        for d in m.timetable(station)
    ]
    if not rows:
        print("No departures.")
        return
    _print_table(["ID", "Train", "Route", "Depart", "Delay(min)"], rows)


def handle_delays(m: TrafficManager):
    rows = [(d.did, d.tid, d.depart_at, d.delay_min) for d in m.delay_report()]
    if not rows:
        print("No delays reported.")
        return
    _print_table(["ID", "Train", "Depart", "Delay(min)"], rows)


def handle_mark_delay(m: TrafficManager):
    did = _ask("Departure id: ")
    minutes = _ask("Delay (minutes): ")
    try:
        m.mark_delayed(did, int(minutes))
        print(f"Marked {did} delayed by {minutes} min.")
    except (ValueError, TypeError) as e:
        print(f"Error: {e}")


def handle_list_stations(m: TrafficManager):
    rows = [(s.code, s.name) for s in m.list_stations()]
    if not rows:
        print("No stations.")
        return
    _print_table(["Code", "Name"], rows)


def main():
    m = TrafficManager()
    try:
        m.load_from(DATA_PATH)
        print(f"Loaded data from {DATA_PATH}")
    except Exception as e:
        print(f"Could not load {DATA_PATH}: {e}")

    menu = {
        "1": ("Add station",         handle_add_station),
        "2": ("Add train",           handle_add_train),
        "3": ("Add segment",         handle_add_segment),
        "4": ("Schedule departure",  handle_schedule),
        "5": ("Find shortest route", handle_route),
        "6": ("Show timetable",      handle_timetable),
        "7": ("Show delay report",   handle_delays),
        "8": ("Mark departure delayed", handle_mark_delay),
        "9": ("List stations",       handle_list_stations),
        "s": ("Save",                lambda mm: (mm.save_to(DATA_PATH), print("Saved."))),
        "q": ("Quit",                None),
    }

    while True:
        print()
        for k, (label, _) in menu.items():
            print(f"  {k}) {label}")
        choice = input("Choice: ").strip().lower()
        if choice == "q":
            try:
                m.save_to(DATA_PATH)
                print(f"Saved to {DATA_PATH}. Bye.")
            except Exception as e:
                print(f"Save failed: {e}")
            return
        if choice not in menu:
            print("Unknown choice.")
            continue
        _, handler = menu[choice]
        if handler:
            handler(m)


if __name__ == "__main__":
    main()
