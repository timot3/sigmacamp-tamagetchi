"""Optional Claude personality -- the "swap the brain" demo.

Run with:  BRAIN=claude ANTHROPIC_API_KEY=sk-... make server

It exposes the SAME think(name, stats) -> (mood, message) as app.py's rule
brain, so nothing else in the system changes -- the device never knows. If the
SDK or the key is missing it falls back to the rule brain, so the demo never
breaks. The API key stays on the laptop; the ESP32 never sees it.
"""

import json
import os

# The faces the device knows how to draw. The model must return one of these.
MOODS = ["happy", "hungry", "sleepy", "sad", "playful", "angry"]

# Default to a fast/cheap model for the live demo (the device polls every ~2s).
# Use "claude-opus-4-8" if you want the most capable model instead.
MODEL = os.environ.get("CLAUDE_MODEL", "claude-haiku-4-5")

SYSTEM = (
    "You are a cute Tamagotchi-style virtual pet shown to kids at a summer camp. "
    "Given the pet's stats, reply with its mood and ONE short, playful "
    "first-person line (max ~8 words, friendly, no emoji). "
    "If 'ragebait' is above 50 the pet is angry: pick the 'angry' mood and a "
    "grumpy, demanding line."
)

# Structured output: guarantees a valid mood + a short line every time.
FORMAT = {
    "type": "json_schema",
    "schema": {
        "type": "object",
        "properties": {
            "mood": {"type": "string", "enum": MOODS},
            "message": {"type": "string"},
        },
        "required": ["mood", "message"],
        "additionalProperties": False,
    },
}

try:
    import anthropic

    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
except Exception as e:  # SDK missing or no key -> degrade gracefully
    client = None
    print("[claude] disabled, using rule brain:", e)


def think(name, stats):
    if client is not None:
        try:
            resp = client.messages.create(
                model=MODEL,
                max_tokens=200,
                system=SYSTEM,
                output_config={"format": FORMAT},
                # `stats` is a plain {stat: value} dict; its repr reads well in the prompt.
                messages=[
                    {"role": "user", "content": f"{name} stats (0-100): {stats}"}
                ],
            )
            data = json.loads(next(b.text for b in resp.content if b.type == "text"))
            mood = data["mood"] if data["mood"] in MOODS else "happy"
            return mood, str(data["message"])[:60]
        except Exception as e:  # network/refusal/etc -> never break the demo
            print("[claude] error, using rule brain:", e)

    # No client, or the call failed -> fall back to the rule brain in app.py.
    # (Imported lazily so app.py and claude_brain.py don't import each other at startup.)
    from app import think as rule_brain

    return rule_brain(name, stats)
