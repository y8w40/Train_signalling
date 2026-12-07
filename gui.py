"""Tkinter front end for the train traffic system.

Same functionality as cli.py — and identical core — but a GUI.
Run with:  python gui.py
"""

from __future__ import annotations
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from core.manager import TrafficManager


# ---------------------------------------------------------------- helpers ---

def _make_tree(parent, columns):
    """Build a Treeview with the given (key, heading) column list."""
    tree = ttk.Treeview(parent, columns=[c[0] for c in columns], show="headings")
    for key, heading in columns:
        tree.heading(key, text=heading)
        tree.column(key, width=140, anchor="w")
    tree.pack(fill="both", expand=True, padx=4, pady=4)
    return tree


def _clear(tree):
    for iid in tree.get_children():
        tree.delete(iid)


def _add(tree, values):
    tree.insert("", "end", values=values)


# ------------------------------------------------------------------- tabs ---

class StationsTab(ttk.Frame):
    def __init__(self, parent, mgr: TrafficManager):
        super().__init__(parent)
        self.mgr = mgr

        form = ttk.Frame(self); form.pack(fill="x", padx=4, pady=4)
        self.code = tk.StringVar(); self.name = tk.StringVar()
        ttk.Label(form, text="Code:").pack(side="left")
        ttk.Entry(form, textvariable=self.code, width=8).pack(side="left", padx=(0,8))
        ttk.Label(form, text="Name:").pack(side="left")
        ttk.Entry(form, textvariable=self.name, width=24).pack(side="left", padx=(0,8))
        ttk.Button(form, text="Add", command=self.add).pack(side="left")
        ttk.Button(form, text="Refresh", command=self.refresh).pack(side="left", padx=4)

        self.tree = _make_tree(self, [("code","Code"),("name","Name")])
        self.refresh()

    def add(self):
        try:
            self.mgr.add_station(self.code.get().strip(), self.name.get().strip())
        except ValueError as e:
            messagebox.showerror("Add station", str(e)); return
        self.code.set(""); self.name.set("")
        self.refresh()

    def refresh(self):
        _clear(self.tree)
        for s in self.mgr.list_stations():
            _add(self.tree, (s.code, s.name))


class TrainsTab(ttk.Frame):
    def __init__(self, parent, mgr: TrafficManager):
        super().__init__(parent)
        self.mgr = mgr
        form = ttk.Frame(self); form.pack(fill="x", padx=4, pady=4)
        self.tid = tk.StringVar(); self.name = tk.StringVar(); self.cap = tk.StringVar()
        for label, var, w in [("Id:", self.tid, 8), ("Name:", self.name, 20), ("Capacity:", self.cap, 8)]:
            ttk.Label(form, text=label).pack(side="left")
            ttk.Entry(form, textvariable=var, width=w).pack(side="left", padx=(0,8))
        ttk.Button(form, text="Add", command=self.add).pack(side="left")
        ttk.Button(form, text="Refresh", command=self.refresh).pack(side="left", padx=4)
        self.tree = _make_tree(self, [("tid","Id"),("name","Name"),("cap","Capacity")])
        self.refresh()

    def add(self):
        try:
            self.mgr.add_train(self.tid.get().strip(), self.name.get().strip(), int(self.cap.get()))
        except (ValueError, TypeError) as e:
            messagebox.showerror("Add train", str(e)); return
        self.tid.set(""); self.name.set(""); self.cap.set("")
        self.refresh()

    def refresh(self):
        _clear(self.tree)
        for t in self.mgr.trains.values():
            _add(self.tree, (t.tid, t.name, t.capacity))


class SegmentsTab(ttk.Frame):
    def __init__(self, parent, mgr: TrafficManager):
        super().__init__(parent)
        self.mgr = mgr
        form = ttk.Frame(self); form.pack(fill="x", padx=4, pady=4)
        self.a = tk.StringVar(); self.b = tk.StringVar()
        self.km = tk.StringVar(); self.mins = tk.StringVar()
        for label, var, w in [("From:", self.a, 6), ("To:", self.b, 6),
                              ("km:", self.km, 6), ("min:", self.mins, 6)]:
            ttk.Label(form, text=label).pack(side="left")
            ttk.Entry(form, textvariable=var, width=w).pack(side="left", padx=(0,6))
        ttk.Button(form, text="Add", command=self.add).pack(side="left")
        ttk.Button(form, text="Refresh", command=self.refresh).pack(side="left", padx=4)
        self.tree = _make_tree(self,
            [("a","From"),("b","To"),("km","km"),("min","min")])
        self.refresh()

    def add(self):
        try:
            self.mgr.add_segment(self.a.get().strip().upper(),
                                 self.b.get().strip().upper(),
                                 int(self.km.get()), int(self.mins.get()))
        except (ValueError, TypeError) as e:
            messagebox.showerror("Add segment", str(e)); return
        for v in (self.a, self.b, self.km, self.mins): v.set("")
        self.refresh()

    def refresh(self):
        _clear(self.tree)
        for s in self.mgr.segments:
            _add(self.tree, (s.a, s.b, s.distance_km, s.travel_min))


class ScheduleTab(ttk.Frame):
    def __init__(self, parent, mgr: TrafficManager):
        super().__init__(parent)
        self.mgr = mgr
        form = ttk.Frame(self); form.pack(fill="x", padx=4, pady=4)
        self.did = tk.StringVar(); self.tid = tk.StringVar()
        self.route = tk.StringVar(); self.when = tk.StringVar()
        rows = [("Id:", self.did, 8), ("Train:", self.tid, 8),
                ("Route (A,B,C):", self.route, 24), ("Time HH:MM:", self.when, 8)]
        for label, var, w in rows:
            ttk.Label(form, text=label).pack(side="left")
            ttk.Entry(form, textvariable=var, width=w).pack(side="left", padx=(0,6))
        ttk.Button(form, text="Schedule", command=self.add).pack(side="left")
        ttk.Button(form, text="Refresh", command=self.refresh).pack(side="left", padx=4)
        self.tree = _make_tree(self,
            [("did","Id"),("tid","Train"),("route","Route"),
             ("when","Depart"),("delay","Delay(min)")])
        self.refresh()

    def add(self):
        route = [c.strip().upper() for c in self.route.get().split(",") if c.strip()]
        try:
            self.mgr.schedule_departure(self.did.get().strip().upper(),
                                        self.tid.get().strip().upper(),
                                        route, self.when.get().strip())
        except ValueError as e:
            messagebox.showerror("Schedule departure", str(e)); return
        self.did.set(""); self.tid.set(""); self.route.set(""); self.when.set("")
        self.refresh()

    def refresh(self):
        _clear(self.tree)
        for d in self.mgr.timetable():
            _add(self.tree, (d.did, d.tid, " -> ".join(d.route),
                             d.depart_at, d.delay_min or ""))


class RouteTab(ttk.Frame):
    def __init__(self, parent, mgr: TrafficManager):
        super().__init__(parent)
        self.mgr = mgr
        form = ttk.Frame(self); form.pack(fill="x", padx=4, pady=4)
        self.a = tk.StringVar(); self.b = tk.StringVar()
        ttk.Label(form, text="From:").pack(side="left")
        ttk.Entry(form, textvariable=self.a, width=8).pack(side="left", padx=(0,6))
        ttk.Label(form, text="To:").pack(side="left")
        ttk.Entry(form, textvariable=self.b, width=8).pack(side="left", padx=(0,6))
        ttk.Button(form, text="Find", command=self.find).pack(side="left")
        self.result = tk.StringVar(value="Enter two station codes and click Find.")
        ttk.Label(self, textvariable=self.result, justify="left").pack(
            fill="x", padx=8, pady=12)

    def find(self):
        try:
            km, path, mins = self.mgr.shortest_route(
                self.a.get().strip().upper(), self.b.get().strip().upper())
        except ValueError as e:
            self.result.set(f"Error: {e}"); return
        if km is None:
            self.result.set("No route found.")
        else:
            self.result.set(
                f"Route: {' -> '.join(path)}\n"
                f"Total distance: {km} km\n"
                f"Total travel time: {mins} min")


class DelaysTab(ttk.Frame):
    def __init__(self, parent, mgr: TrafficManager):
        super().__init__(parent)
        self.mgr = mgr
        form = ttk.Frame(self); form.pack(fill="x", padx=4, pady=4)
        self.did = tk.StringVar(); self.mins = tk.StringVar()
        ttk.Label(form, text="Departure id:").pack(side="left")
        ttk.Entry(form, textvariable=self.did, width=8).pack(side="left", padx=(0,6))
        ttk.Label(form, text="Delay (min):").pack(side="left")
        ttk.Entry(form, textvariable=self.mins, width=6).pack(side="left", padx=(0,6))
        ttk.Button(form, text="Mark delayed", command=self.mark).pack(side="left")
        ttk.Button(form, text="Refresh", command=self.refresh).pack(side="left", padx=4)
        self.tree = _make_tree(self,
            [("did","Id"),("tid","Train"),("when","Depart"),("delay","Delay(min)")])
        self.refresh()

    def mark(self):
        try:
            self.mgr.mark_delayed(self.did.get().strip().upper(), int(self.mins.get()))
        except (ValueError, TypeError) as e:
            messagebox.showerror("Mark delayed", str(e)); return
        self.did.set(""); self.mins.set("")
        self.refresh()

    def refresh(self):
        _clear(self.tree)
        for d in self.mgr.delay_report():
            _add(self.tree, (d.did, d.tid, d.depart_at, d.delay_min))


# ------------------------------------------------------------------ main app -

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Train Traffic System")
        self.geometry("900x560")
        self.mgr = TrafficManager()

        toolbar = ttk.Frame(self); toolbar.pack(fill="x")
        ttk.Button(toolbar, text="Load…", command=self.load).pack(side="left", padx=4, pady=4)
        ttk.Button(toolbar, text="Save…", command=self.save).pack(side="left", padx=4)
        self.status = tk.StringVar(value="No file loaded.")
        ttk.Label(toolbar, textvariable=self.status).pack(side="left", padx=12)

        nb = ttk.Notebook(self); nb.pack(fill="both", expand=True)
        self.tabs = [
            ("Stations",  StationsTab(nb, self.mgr)),
            ("Trains",    TrainsTab(nb, self.mgr)),
            ("Segments",  SegmentsTab(nb, self.mgr)),
            ("Schedule",  ScheduleTab(nb, self.mgr)),
            ("Routes",    RouteTab(nb, self.mgr)),
            ("Delays",    DelaysTab(nb, self.mgr)),
        ]
        for label, tab in self.tabs:
            nb.add(tab, text=label)

    def _refresh_all(self):
        for _, tab in self.tabs:
            if hasattr(tab, "refresh"):
                tab.refresh()

    def load(self):
        path = filedialog.askopenfilename(
            title="Load network", filetypes=[("JSON", "*.json")])
        if not path: return
        try:
            self.mgr.load_from(path)
        except Exception as e:
            messagebox.showerror("Load", f"Failed: {e}"); return
        self.status.set(f"Loaded {path}")
        self._refresh_all()

    def save(self):
        path = filedialog.asksaveasfilename(
            title="Save network", defaultextension=".json",
            filetypes=[("JSON", "*.json")])
        if not path: return
        try:
            self.mgr.save_to(path)
        except Exception as e:
            messagebox.showerror("Save", f"Failed: {e}"); return
        self.status.set(f"Saved {path}")


if __name__ == "__main__":
    App().mainloop()
