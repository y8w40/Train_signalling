import os, tempfile, unittest

from core.manager import TrafficManager
from core.network import hhmm_to_minutes, dijkstra, has_conflict


class TestTimeParse(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(hhmm_to_minutes("00:00"), 0)
        self.assertEqual(hhmm_to_minutes("08:30"), 510)
    def test_rejects_bad(self):
        for bad in ["8:30", "08-30", "25:00", "08:99", ""]:
            with self.assertRaises(ValueError):
                hhmm_to_minutes(bad)


class TestDijkstra(unittest.TestCase):
    def setUp(self):
        self.adj = {
            "A": [("B", 8, 15)],
            "B": [("A", 8, 15), ("C", 60, 70)],
            "C": [("B", 60, 70)],
        }
    def test_found(self):
        km, path, mins = dijkstra(self.adj, "A", "C")
        self.assertEqual(km, 68)
        self.assertEqual(path, ["A", "B", "C"])
        self.assertEqual(mins, 85)
    def test_same_node(self):
        self.assertEqual(dijkstra(self.adj, "A", "A"), (0, ["A"], 0))
    def test_no_route(self):
        self.assertEqual(dijkstra(self.adj, "A", "Z"), (None, [], None))
    def test_direct_beats_indirect(self):
        adj = {
            "A": [("B", 100, 100), ("C", 1, 1)],
            "C": [("B", 1, 1)],
        }
        km, path, _ = dijkstra(adj, "A", "B")
        self.assertEqual(path, ["A", "C", "B"])
        self.assertEqual(km, 2)


class TestConflict(unittest.TestCase):
    def test_no_overlap(self):
        b = {("A","B"): [(0, 10)]}
        self.assertFalse(has_conflict(b, ("A","B"), 30, 40))
    def test_overlap(self):
        b = {("A","B"): [(0, 10)]}
        self.assertTrue(has_conflict(b, ("A","B"), 5, 15))
    def test_within_window(self):
        b = {("A","B"): [(0, 10)]}
        self.assertTrue(has_conflict(b, ("A","B"), 15, 25, window=10))


class TestManager(unittest.TestCase):
    def setUp(self):
        self.m = TrafficManager()
        self.m.add_station("KEE", "Keele")
        self.m.add_station("STK", "Stoke")
        self.m.add_station("MAN", "Manchester")
        self.m.add_segment("KEE", "STK", 8, 15)
        self.m.add_segment("STK", "MAN", 60, 70)
        self.m.add_train("T01", "Pendolino", 200)

    def test_duplicate_station(self):
        with self.assertRaises(ValueError):
            self.m.add_station("KEE", "Again")

    def test_shortest_route(self):
        km, path, mins = self.m.shortest_route("KEE", "MAN")
        self.assertEqual(km, 68)
        self.assertEqual(path, ["KEE", "STK", "MAN"])

    def test_unknown_station_route(self):
        with self.assertRaises(ValueError):
            self.m.shortest_route("KEE", "ZZZ")

    def test_schedule_and_conflict(self):
        self.m.schedule_departure("D1", "T01", ["KEE","STK","MAN"], "08:00")
        with self.assertRaises(ValueError):
            self.m.schedule_departure("D2", "T01", ["KEE","STK","MAN"], "08:05")

    def test_schedule_non_conflicting(self):
        self.m.schedule_departure("D1", "T01", ["KEE","STK","MAN"], "08:00")
        # 30 minutes later is fine
        self.m.schedule_departure("D2", "T01", ["KEE","STK","MAN"], "08:30")

    def test_delay_report_sorted(self):
        self.m.schedule_departure("D1", "T01", ["KEE","STK"], "08:00")
        self.m.schedule_departure("D2", "T01", ["STK","MAN"], "09:00")
        self.m.mark_delayed("D1", 5)
        self.m.mark_delayed("D2", 20)
        order = [d.did for d in self.m.delay_report()]
        self.assertEqual(order, ["D2", "D1"])

    def test_persistence_roundtrip(self):
        self.m.schedule_departure("D1", "T01", ["KEE","STK","MAN"], "08:00")
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "net.json")
            self.m.save_to(p)
            m2 = TrafficManager()
            m2.load_from(p)
            self.assertEqual(set(m2.stations), {"KEE","STK","MAN"})
            self.assertEqual(set(m2.trains), {"T01"})
            self.assertEqual(set(m2.departures), {"D1"})
            self.assertEqual(len(m2.segments), 4)  # 2 added, each in 2 directions


if __name__ == "__main__":
    unittest.main()
