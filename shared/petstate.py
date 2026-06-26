# Single source of truth for the pet's body: its starting state, how its stats
# drift over time, and what each action does. Imported by BOTH the server
# (server/app.py) and the device (device/offline.py). Must stay plain Python --
# dicts + functions, no dataclasses/typing/3rd-party imports -- so it runs on
# MicroPython on the board as well as CPython on the laptop.

NAME = "Pixel"
DEFAULTS = {"hunger": 30, "happiness": 80, "energy": 70}   # a fresh pet's stats

DRIFT = {"hunger": 0.7, "happiness": -0.4, "energy": -0.3}  # per second
ACTIONS = {                                                 # action -> {stat: delta}
    "feed":  {"hunger": -35},
    "play":  {"happiness": 25, "energy": -15},
    "sleep": {"energy": 45},
}


def clamp(v):
    return 0 if v < 0 else 100 if v > 100 else v


def new_stats():
    return dict(DEFAULTS)


def tick(stats, dt):       # drift every stat by dt seconds; mutates + returns
    for name, rate in DRIFT.items():
        if name in stats:
            stats[name] = clamp(stats[name] + dt * rate)
    return stats


def act(stats, action):    # apply an action's deltas; mutates + returns
    for name, delta in ACTIONS.get(action, {}).items():
        if name in stats:
            stats[name] = clamp(stats[name] + delta)
    return stats


def mood(stats):
    if stats.get("energy", 100) < 20:
        return "sleepy"
    if stats.get("hunger", 0) > 70:
        return "hungry"
    if stats.get("happiness", 100) < 30:
        return "sad"
    return "happy"
