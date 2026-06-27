# The device's offline fallback brain. The pet's actual rules now live in the
# shared source of truth (shared/petstate.py, uploaded to the board); this file
# just wraps them with the offline mood/message + a default starting pet.
#
# The "ragebait" rules (it climbs while hunger is pinned full or the play/energy
# bar is drained empty, and tips the pet into the angry mood past RAGE_LIMIT)
# live in petstate now, so the server brain runs them too. Here we just supply
# the offline angry lines.
import config
import petstate

ANGRY_LINES = [
    "FEED ME. NOW.",
    "I am NOT okay.",
    "stop ignoring me!!",
    "you call this a life?",
    "rage. pure rage.",
]


def new_pet():
    """A fresh default pet for fully-local mode (named like the online pet)."""
    return step({"name": config.PET_NAME, "stats": petstate.new_stats()}, 0)


def step(pet, dt, action=None):
    """Drift the pet by dt seconds, optionally apply an action, set a local
    mood/message. Mutates and returns the same dict."""
    stats = pet.get("stats", {})
    petstate.tick(stats, dt)
    if action:
        petstate.act(stats, action)
    pet["mood"] = petstate.mood(stats)
    if pet["mood"] == "angry":
        pet["message"] = ANGRY_LINES[int(stats.get("ragebait", 0)) % len(ANGRY_LINES)]
    else:
        pet["message"] = "(offline)"
    return pet
