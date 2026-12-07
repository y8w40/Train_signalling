"""Domain model for the train traffic system.

All entities are dataclasses so they are:
  * self-documenting (typed fields),
  * trivially serialisable via dataclasses.asdict(),
  * easy to construct in tests.
"""

from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import List


@dataclass
class Station:
    """A named stop in the network, identified by a short code."""
    code: str          # e.g. "KEE"
    name: str          # e.g. "Keele"


@dataclass
class Train:
    """A physical train that can be scheduled on departures."""
    tid: str           # e.g. "T01"
    name: str
    capacity: int


@dataclass
class Segment:
    """A directed link between two stations.

    Stored as directed even though the physical track is undirected:
    adding a segment creates two Segment objects (a->b and b->a).
    This keeps the adjacency-building step trivial and lets us later
    support one-way track if a requirement demands it.
    """
    a: str             # from-station code
    b: str             # to-station code
    distance_km: int
    travel_min: int


@dataclass
class Departure:
    """A scheduled service: one train, one ordered route, one depart time."""
    did: str                      # e.g. "D001"
    tid: str                      # references Train.tid
    route: List[str]              # ordered station codes
    depart_at: str                # "HH:MM"
    delay_min: int = 0            # mutated by the delay-report feature


# --- helpers to convert between objects and plain dicts (for storage) -----

def station_to_dict(s: Station) -> dict:
    return asdict(s)

def dict_to_station(d: dict) -> Station:
    return Station(**d)

def train_to_dict(t: Train) -> dict:
    return asdict(t)

def dict_to_train(d: dict) -> Train:
    return Train(**d)

def segment_to_dict(s: Segment) -> dict:
    return asdict(s)

def dict_to_segment(d: dict) -> Segment:
    return Segment(**d)

def departure_to_dict(d: Departure) -> dict:
    return asdict(d)

def dict_to_departure(d: dict) -> Departure:
    return Departure(**d)
