"""The Brain interface -- the swap point for the pet's personality.

A Brain looks at the pet's current state + the last action and returns a
mood and a short message. Swap RuleBrain for ClaudeBrain (or anything else)
WITHOUT changing the device or the REST API.
"""

# The device knows how to draw exactly these moods. Every brain must return
# one of them so the face on the LCD always makes sense.
MOODS = ("happy", "hungry", "sleepy", "sad", "playful")


class Brain:
    name = "base"

    def respond(self, pet, action):
        """Return {"mood": <one of MOODS>, "message": <short str>}."""
        raise NotImplementedError
