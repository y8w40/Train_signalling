"""Pure algorithmic helpers: shortest route + conflict detection.

This module contains NO I/O and NO state. Every function is pure
(given the same inputs, it returns the same outputs), which makes it
trivially unit-testable.
"""

from __future__ import annotations
import heapq
from typing import Dict, List, Tuple

Adjacency = Dict[str, List[Tuple[str, int, int]]]  # station -> [(nbr, km, mins)]

DEFAULT_CONFLICT_WINDOW_MIN = 10


# ---------------------------------------------------------------- times ----

def hhmm_to_minutes(hhmm: str) -> int:
    """Convert 'HH:MM' to minutes since midnight.

    Raises ValueError on malformed input or out-of-range fields.
    """
    try:
        hh, mm = hhmm.split(":")
        if len(hh) != 2 or len(mm) != 2:
            raise ValueError("Invalid format")
        h, m = int(hh), int(mm)
    except (ValueError, AttributeError):
        raise ValueError(f"Invalid time {hhmm!r}, expected HH:MM")
    if not (0 <= h < 24 and 0 <= m < 60):
        raise ValueError(f"Time out of range: {hhmm!r}")
    return h * 60 + m


# ------------------------------------------------------------- Dijkstra ----

def dijkstra(
    adj: Adjacency, start: str, goal: str
) -> Tuple[int | None, List[str], int | None]:
    """Shortest route by *distance*.

    Returns (total_km, path, total_minutes).
    If no route exists, returns (None, [], None).

    Complexity: O((V + E) log V) with a binary heap.
    """
    if start not in adj and start != goal:
        return None, [], None
    if start == goal:
        return 0, [start], 0

    dist: Dict[str, int] = {start: 0}
    time: Dict[str, int] = {start: 0}
    prev: Dict[str, str] = {}
    pq: List[Tuple[int, str]] = [(0, start)]
    seen: set[str] = set()

    while pq:
        d, node = heapq.heappop(pq)
        if node in seen:
            continue
        seen.add(node)
        if node == goal:
            break
        for nbr, km, mins in adj.get(node, []):
            nd = d + km
            if nd < dist.get(nbr, float("inf")):
                dist[nbr] = nd
                time[nbr] = time[node] + mins
                prev[nbr] = node
                heapq.heappush(pq, (nd, nbr))

    if goal not in dist:
        return None, [], None

    # reconstruct path back to start
    path: List[str] = [goal]
    cur = goal
    while cur != start:
        cur = prev[cur]
        path.append(cur)
    path.reverse()
    return dist[goal], path, time[goal]


# ------------------------------------------------------- conflict check ----

def has_conflict(
    bookings: Dict[Tuple[str, str], List[Tuple[int, int]]],
    seg_key: Tuple[str, str],
    start_min: int,
    end_min: int,
    window: int = DEFAULT_CONFLICT_WINDOW_MIN,
) -> bool:
    """True if a new booking overlaps an existing one (plus safety window).

    `bookings` maps (a, b) -> list of (start, end) minute intervals.
    Two intervals conflict if neither is strictly before the other
    after the window is applied. That is:
        not (end + window < other_start  or  start - window > other_end)
    """
    for other_start, other_end in bookings.get(seg_key, []):
        if not (end_min + window < other_start  or  start_min - window > other_end):
            return True
    return False

def record_booking(
    bookings: Dict[Tuple[str, str], List[Tuple[int, int]]],
    seg_key: Tuple[str, str],
    start_min: int,
    end_min: int,
) -> None:
    """Append an interval to the bookings map (caller has checked has_conflict)."""
    bookings.setdefault(seg_key, []).append((start_min, end_min))
