"""Business logic and orchestration.

TrafficManager owns all state and is the *only* class the front ends
(CLI and GUI) import. It delegates pure algorithms to network.py and
persistence to storage.py.
"""

from __future__ import annotations
from typing import Dict, List, Tuple

from .models import (
    Station, Train, Segment, Departure,
    station_to_dict, dict_to_station,
    train_to_dict,   dict_to_train,
    segment_to_dict, dict_to_segment,
    departure_to_dict, dict_to_departure,
)
from .network import dijkstra, has_conflict, record_booking, hhmm_to_minutes
from . import storage


class TrafficManager:
    def __init__(self) -> None:
        self.stations: Dict[str, Station] = {}
        self.trains: Dict[str, Train] = {}
        self.segments: List[Segment] = []
        self.departures: Dict[str, Departure] = {}

    # ---------------------------------------------------------- stations ---

    def add_station(self, code: str, name: str) -> None:
        if not code or not name:
            raise ValueError("Station code and name are required")
        if code in self.stations:
            raise ValueError(f"Station {code!r} already exists")
        self.stations[code] = Station(code, name)

    def remove_station(self, code: str) -> None:
        if code not in self.stations:
            raise ValueError(f"Unknown station {code!r}")
        if any(s.a == code or s.b == code for s in self.segments):
            raise ValueError(f"Station {code!r} is used by a segment")
        del self.stations[code]

    def list_stations(self) -> List[Station]:
        return [self.stations[k] for k in sorted(self.stations)]

    # ------------------------------------------------------------ trains ---

    def add_train(self, tid: str, name: str, capacity: int) -> None:
        if tid in self.trains:
            raise ValueError(f"Train {tid!r} already exists")
        if capacity <= 0:
            raise ValueError("Capacity must be positive")
        self.trains[tid] = Train(tid, name, capacity)

    # ---------------------------------------------------------- segments ---

    def add_segment(self, a: str, b: str, distance_km: int, travel_min: int) -> None:
        if a not in self.stations or b not in self.stations:
            raise ValueError("Both stations must exist")
        if a == b:
            raise ValueError("A segment must connect two different stations")
        if distance_km <= 0 or travel_min <= 0:
            raise ValueError("Distance and travel time must be positive")
        # undirected: store both directions
        self.segments.append(Segment(a, b, distance_km, travel_min))
        self.segments.append(Segment(b, a, distance_km, travel_min))

    def _adjacency(self) -> Dict[str, List[Tuple[str, int, int]]]:
        adj: Dict[str, List[Tuple[str, int, int]]] = {}
        for s in self.segments:
            adj.setdefault(s.a, []).append((s.b, s.distance_km, s.travel_min))
        return adj

    # ---------------------------------------------------------- routes -----

    def shortest_route(self, start: str, goal: str) -> Tuple[int | None, List[str], int | None]:
        if start not in self.stations or goal not in self.stations:
            raise ValueError("Unknown station code")
        return dijkstra(self._adjacency(), start, goal)

    # ------------------------------------------------------ departures -----

    def schedule_departure(
        self, did: str, tid: str, route: List[str], depart_at: str
    ) -> None:
        """Add a departure, rejecting conflicts on any segment it traverses."""
        if did in self.departures:
            raise ValueError(f"Departure {did!r} already exists")
        if tid not in self.trains:
            raise ValueError(f"Unknown train {tid!r}")
        if len(route) < 2:
            raise ValueError("Route needs at least two stations")
        if any(code not in self.stations for code in route):
            raise ValueError("Route references unknown station")
        depart_min = hhmm_to_minutes(depart_at)

        # Build intervals per (a,b) segment along the route.
        bookings = self._build_bookings()
        t = depart_min
        for a, b in zip(route, route[1:]):
            edge = self._edge(a, b)
            if edge is None:
                raise ValueError(f"No segment between {a} and {b}")
            seg_key = (a, b)
            end = t + edge.travel_min
            if has_conflict(bookings, seg_key, t, end):
                raise ValueError(f"Conflict on segment {a}->{b} at {depart_at}")
            t = end

        # All clear: record and store.
        t = depart_min
        for a, b in zip(route, route[1:]):
            edge = self._edge(a, b)
            record_booking(bookings, (a, b), t, t + edge.travel_min)
            t += edge.travel_min
        # (bookings is rebuilt on demand; no need to cache)

        self.departures[did] = Departure(did, tid, list(route), depart_at)

    def _edge(self, a: str, b: str) -> Segment | None:
        for s in self.segments:
            if s.a == a and s.b == b:
                return s
        return None

    def _build_bookings(self) -> Dict[Tuple[str, str], List[Tuple[int, int]]]:
        """Recompute segment bookings from stored departures.

        Kept as a separate method so a future feature could cache it.
        """
        bookings: Dict[Tuple[str, str], List[Tuple[int, int]]] = {}
        for dep in self.departures.values():
            t = hhmm_to_minutes(dep.depart_at)
            for a, b in zip(dep.route, dep.route[1:]):
                edge = self._edge(a, b)
                if edge is None:
                    continue
                record_booking(bookings, (a, b), t, t + edge.travel_min)
                t += edge.travel_min
        return bookings

    def timetable(self, station: str | None = None) -> List[Departure]:
        """Departures sorted by depart time; optionally filtered by station."""
        deps = list(self.departures.values())
        if station is not None:
            deps = [d for d in deps if station in d.route]
        return sorted(deps, key=lambda d: hhmm_to_minutes(d.depart_at))

    def mark_delayed(self, did: str, delay_min: int) -> None:
        if did not in self.departures:
            raise ValueError(f"Unknown departure {did!r}")
        if delay_min < 0:
            raise ValueError("Delay cannot be negative")
        self.departures[did].delay_min = delay_min

    def delay_report(self) -> List[Departure]:
        """Delayed departures, longest delay first."""
        return sorted(
            (d for d in self.departures.values() if d.delay_min > 0),
            key=lambda d: -d.delay_min,
        )

    # ------------------------------------------------------- persistence ---

    def to_dict(self) -> dict:
        return {
            "stations":   [station_to_dict(s)   for s in self.stations.values()],
            "trains":     [train_to_dict(t)     for t in self.trains.values()],
            "segments":   [segment_to_dict(s)   for s in self.segments],
            "departures": [departure_to_dict(d) for d in self.departures.values()],
        }

    def save_to(self, path: str) -> None:
        storage.save(path, self.to_dict())

    def load_from(self, path: str) -> None:
        data = storage.load(path)
        if not data:
            return
        self.stations   = {d["code"]: dict_to_station(d)   for d in data.get("stations", [])}
        self.trains     = {d["tid"]:  dict_to_train(d)     for d in data.get("trains", [])}
        self.segments   = [dict_to_segment(d)              for d in data.get("segments", [])]
        self.departures = {d["did"]:  dict_to_departure(d) for d in data.get("departures", [])}
