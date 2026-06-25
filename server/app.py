"""Pixel the pet -- a tiny Flask API. The pet's BODY is the ESP32; this is its BRAIN.

Run it:  make server                 (rule-based personality)
    or:  BRAIN=claude make server     (Claude personality; needs ANTHROPIC_API_KEY)

  GET  /pet      -> the pet's current stats + mood + message
  POST /feed | /play | /sleep -> do an action, return the new state
(Actions also accept GET, so you can poke them from a phone browser.)
"""
import os
import time
import random
from dataclasses import dataclass, asdict

from flask import Flask, jsonify

app = Flask(__name__)


def clamp(v):
    return max(0, min(100, v))


# ---- the BODY: the pet's stats, state, drift, and actions -----------------
@dataclass
class Stats:                  # each 0..100; add a field -> a bar appears on the device
    hunger:    float = 30
    happiness: float = 80
    energy:    float = 70


class Pet:
    def __init__(self):
        self.name = "Pixel"
        self.stats = Stats()
        self.last = time.time()

    def tick(self):           # drift toward hungry/bored/tired since the last check
        dt = time.time() - self.last
        self.last = time.time()
        s = self.stats
        s.hunger    = clamp(s.hunger    + 0.7 * dt)
        s.happiness = clamp(s.happiness - 0.4 * dt)
        s.energy    = clamp(s.energy    - 0.3 * dt)

    def feed(self):  self.stats.hunger = clamp(self.stats.hunger - 35)
    def sleep(self): self.stats.energy = clamp(self.stats.energy + 45)

    def play(self):
        self.stats.happiness = clamp(self.stats.happiness + 25)
        self.stats.energy    = clamp(self.stats.energy    - 15)


pet = Pet()


# ---- the BRAIN: stats -> a mood + a line. Swap it out with BRAIN=claude ----
LINES = {
    "happy":  ["Life is good :)", "Hi friend!"],
    "hungry": ["Got any snacks?", "Feed me please!"],
    "sleepy": ["So sleepy... zzz", "Nap time?"],
    "sad":    ["I feel lonely", "Will you play?"],
}


def think(name, stats):
    if   stats.energy    < 20: mood = "sleepy"
    elif stats.hunger    > 70: mood = "hungry"
    elif stats.happiness < 30: mood = "sad"
    else:                      mood = "happy"
    return mood, random.choice(LINES[mood])


# Pick the brain. The device never knows which one answered -- same JSON either
# way. `think` above stays the rule brain (claude_brain falls back to it).
brain = think
if os.environ.get("BRAIN") == "claude":
    from claude_brain import think as brain     # think(name, stats) -> (mood, message)


def snapshot():
    pet.tick()
    mood, message = brain(pet.name, pet.stats)
    return jsonify(name=pet.name, mood=mood, message=message,
                   stats={k: round(v) for k, v in asdict(pet.stats).items()})


# ---- the API: GET the pet, POST an action ---------------------------------
@app.get("/")
def index():
    return "Pet API. Try /pet, /feed, /play, /sleep\n"


@app.route("/pet", methods=["GET"])
def get_pet():
    return snapshot()


@app.route("/feed", methods=["GET", "POST"])
def feed():
    pet.feed()
    return snapshot()


@app.route("/play", methods=["GET", "POST"])
def play():
    pet.play()
    return snapshot()


@app.route("/sleep", methods=["GET", "POST"])
def sleep():
    pet.sleep()
    return snapshot()
