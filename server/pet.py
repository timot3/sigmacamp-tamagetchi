"""Generic pet engine -- you usually DON'T edit this file.

To change the pet's body, edit petspec.py (stats + actions).
To change its personality, edit brains/ (what it says, how it feels).
"""
import time

import petspec


def _clamp(v):
    return 0.0 if v < 0 else 100.0 if v > 100 else v


class PetState:
    def __init__(self, name=None):
        self.name = name or petspec.PET_NAME
        # current value for every stat declared in the spec
        self.values = {s: float(start) for s, (start, _rate) in petspec.STATS.items()}
        self._born = time.time()
        self._last_tick = time.time()
        self.last_action = "idle"

    def tick(self):
        """Drift every stat by its per-second rate since the last update."""
        now = time.time()
        dt = now - self._last_tick
        self._last_tick = now
        for s, (_start, rate) in petspec.STATS.items():
            self.values[s] = _clamp(self.values[s] + dt * rate)

    def do(self, action):
        """Apply an action's stat changes (unknown actions are a no-op)."""
        for s, delta in petspec.ACTIONS.get(action, {}).items():
            if s in self.values:
                self.values[s] = _clamp(self.values[s] + delta)
        self.last_action = action

    def age_min(self):
        return int((time.time() - self._born) / 60)

    def stats(self):
        return {s: round(v) for s, v in self.values.items()}
