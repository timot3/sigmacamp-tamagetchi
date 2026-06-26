# The device's offline fallback brain. The pet's actual rules now live in the
# shared source of truth (shared/petstate.py, uploaded to the board); this file
# just wraps them with the offline mood/message + a default starting pet.
import petstate


def new_pet():
    """A fresh default pet for fully-local mode (uses the shared defaults)."""
    return step({"name": petstate.NAME, "stats": petstate.new_stats()}, 0)


def step(pet, dt, action=None):
    """Drift the pet by dt seconds, optionally apply an action, set a local
    mood/message. Mutates and returns the same dict."""
    stats = pet.get("stats", {})
    petstate.tick(stats, dt)
    if action:
        petstate.act(stats, action)
    pet["mood"] = petstate.mood(stats)
    pet["message"] = "(offline)"
    return pet
