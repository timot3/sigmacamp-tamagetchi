"""Claude-powered personality (optional).

Enable with:  BRAIN=claude  and  ANTHROPIC_API_KEY=sk-...
The API key stays on the laptop -- the ESP32 never sees it.

If the SDK isn't installed or the key is missing, this falls back to the
rule-based brain so the demo never breaks.
"""
import json
import os

from .base import Brain, MOODS
from .rule import RuleBrain

# Default to the latest Opus model; override with CLAUDE_MODEL if you want a
# faster/cheaper one (e.g. claude-haiku-4-5).
MODEL = os.environ.get("CLAUDE_MODEL", "claude-haiku-4-5")

# Structured-output schema: guarantees we get back a valid mood + a short line.
_FORMAT = {
    "type": "json_schema",
    "schema": {
        "type": "object",
        "properties": {
            "mood": {"type": "string", "enum": list(MOODS)},
            "message": {"type": "string"},
        },
        "required": ["mood", "message"],
        "additionalProperties": False,
    },
}

_SYSTEM = (
    "You are the inner voice of a cute Tamagotchi-style virtual pet shown to "
    "kids at a summer camp. Given the pet's stats and the last action, reply "
    "with the pet's mood and ONE short, playful first-person line (max ~8 "
    "words, friendly, no emoji). Pick the mood that best fits the stats."
)


class ClaudeBrain(Brain):
    name = "claude"

    def __init__(self):
        self._fallback = RuleBrain()
        self._client = None
        try:
            import anthropic
            # Reads ANTHROPIC_API_KEY from the environment.
            self._client = anthropic.Anthropic()
        except Exception as e:  # SDK missing or no key -> degrade gracefully
            print(f"[claude brain] disabled, using rule brain: {e}")

    def respond(self, pet, action):
        if self._client is None:
            return self._fallback.respond(pet, action)
        stats = pet.stats()
        prompt = (
            f"Pet name: {pet.name}\n"
            f"Stats (0-100): hunger={stats['hunger']} "
            f"happiness={stats['happiness']} energy={stats['energy']}\n"
            f"Last action: {action}"
        )
        try:
            resp = self._client.messages.create(
                model=MODEL,
                max_tokens=200,
                system=_SYSTEM,
                output_config={"format": _FORMAT},
                messages=[{"role": "user", "content": prompt}],
            )
            text = next(b.text for b in resp.content if b.type == "text")
            data = json.loads(text)
            mood = data["mood"] if data.get("mood") in MOODS else "happy"
            return {"mood": mood, "message": str(data["message"])[:60]}
        except Exception as e:  # network/refusal/etc -> never break the demo
            print(f"[claude brain] error, using rule brain: {e}")
            return self._fallback.respond(pet, action)
