# Tiny fallback "brain" used only when the laptop server can't be reached, so
# the pet keeps living on the WiFi-less / server-less board. It's a simple local
# copy of the pet's rules -- the real source of truth is always the server.
# (Optional to hack: match these to your server's petspec.py if you change it.)

DRIFT = {            # stat -> change per second (mirrors the server's STATS)
    "hunger": 0.7,
    "happiness": -0.4,
    "energy": -0.3,
}
ACTIONS = {          # action -> {stat: delta} (mirrors the server's ACTIONS)
    "feed":  {"hunger": -35, "happiness": 5},
    "play":  {"happiness": 25, "energy": -15, "hunger": 8},
    "sleep": {"energy": 45},
}


def _clamp(v):
    return 0 if v < 0 else 100 if v > 100 else v


def mood(stats):
    if stats.get("energy", 100) < 20:
        return "sleepy"
    if stats.get("hunger", 0) > 70:
        return "hungry"
    if stats.get("happiness", 100) < 30:
        return "sad"
    return "happy"


def step(pet, dt, action=None):
    """Drift the cached pet by dt seconds, optionally apply an action, and set
    a local mood/message. Mutates and returns the same dict."""
    stats = pet.get("stats", {})
    for name, rate in DRIFT.items():
        if name in stats:
            stats[name] = _clamp(stats[name] + dt * rate)
    if action:
        for name, delta in ACTIONS.get(action, {}).items():
            if name in stats:
                stats[name] = _clamp(stats[name] + delta)
    pet["mood"] = mood(stats)
    pet["message"] = "(offline)"
    return pet
