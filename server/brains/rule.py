"""Rule-based personality -- the default brain, and a great file for campers.

Two things to play with:
  1. pick_mood(): the thresholds that decide how the pet feels.
  2. LINES: the things the pet says. Add your own!
"""
import random

from .base import Brain


def pick_mood(stats, action):
    """Turn raw stats into one of the device's moods.

    Uses .get(...) so it won't crash if a camper changes the stat set in
    petspec.py (a missing stat just doesn't trigger its mood)."""
    if stats.get("energy", 100) < 20:
        return "sleepy"
    if stats.get("hunger", 0) > 70:
        return "hungry"
    if stats.get("happiness", 100) < 30:
        return "sad"
    if action == "play" and stats.get("happiness", 0) > 60:
        return "playful"
    return "happy"


# Things the pet might say, grouped by mood. Campers: add more lines!
LINES = {
    "happy":   ["I'm having a great day!", "Life is good :)", "Hi friend!"],
    "hungry":  ["My tummy is rumbling...", "Got any snacks?", "Feed me please!"],
    "sleepy":  ["So... sleepy... zzz", "Time for a nap?", "I can barely keep my eyes open"],
    "sad":     ["I feel a bit lonely", "Will you play with me?", "Aww, I'm down :("],
    "playful": ["Wheee! Again!", "That was SO fun!", "Let's play more!"],
}

# A special line right after an action, so feeding/playing feels responsive.
ACTION_LINES = {
    "feed":  ["Yum, thank you!", "Nom nom nom!", "That hit the spot!"],
    "play":  ["Best game ever!", "Hehe, you got me!", "Again, again!"],
    "sleep": ["Mmm, recharged!", "What a good nap!", "I feel refreshed!"],
}


class RuleBrain(Brain):
    name = "rule"

    def respond(self, pet, action):
        stats = pet.stats()
        mood = pick_mood(stats, action)
        if action in ACTION_LINES and random.random() < 0.7:
            message = random.choice(ACTION_LINES[action])
        else:
            message = random.choice(LINES[mood])
        return {"mood": mood, "message": f"({mood}) {message}"}
