"""Pixel the pet -- a tiny Flask API. The pet's BODY is the ESP32; this is its BRAIN.

Run it:  make server                 (rule-based personality)
    or:  BRAIN=claude make server     (Claude personality; needs ANTHROPIC_API_KEY)

  GET  /pet      -> the pet's current stats + mood + message
  POST /feed | /play | /sleep -> do an action, return the new state
(Actions also accept GET, so you can poke them from a phone browser.)
"""

import os
import sys
import time
import random

from flask import Flask, jsonify

# The pet's rules live in the shared source of truth (also uploaded to the
# device); pull that folder onto the path so both sides import the same module.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "shared"))
import petstate

app = Flask(__name__)


# ---- the BODY: the pet's stats, state, drift, and actions -----------------
# The stats (a plain dict), drift, and action deltas all come from petstate, so
# add a stat there -> a bar appears on the device automatically.
class Pet:
    def __init__(self):
        self.name = petstate.NAME
        self.stats = petstate.new_stats()
        self.last = time.time()

    def tick(self):  # drift toward hungry/bored/tired since the last check
        now = time.time()
        petstate.tick(self.stats, now - self.last)
        self.last = now

    def do(self, action):  # apply a named action (feed/play/sleep/...)
        petstate.act(self.stats, action)


pet = Pet()


# ---- the BRAIN: stats -> a mood + a line. Swap it out with BRAIN=claude ----
LINES = {
    "happy": ["Life is good :)", "Hi friend!"],
    "hungry": ["Got any snacks?", "Feed me please!"],
    "sleepy": ["So sleepy... zzz", "Nap time?"],
    "sad": ["I feel lonely", "Will you play?"],
}


def think(name, stats):
    mood = petstate.mood(stats)
    return mood, random.choice(LINES[mood])


# Pick the brain. The device never knows which one answered -- same JSON either
# way. `think` above stays the rule brain (claude_brain falls back to it).
brain = think
if os.environ.get("BRAIN") == "claude":
    from claude_brain import think as brain  # think(name, stats) -> (mood, message)


def snapshot():
    pet.tick()
    mood, message = brain(pet.name, pet.stats)
    return jsonify(
        name=pet.name,
        mood=mood,
        message=message,
        stats={k: round(v) for k, v in pet.stats.items()},
    )


# ---- the API: GET the pet, POST an action ---------------------------------
@app.get("/")
def index():
    return "Pet API. Try /pet, /feed, /play, /sleep\n"


@app.route("/pet", methods=["GET"])
def get_pet():
    return snapshot()


@app.route("/feed", methods=["GET", "POST"])
def feed():
    pet.do("feed")
    return snapshot()


@app.route("/play", methods=["GET", "POST"])
def play():
    pet.do("play")
    return snapshot()


@app.route("/sleep", methods=["GET", "POST"])
def sleep():
    pet.do("sleep")
    return snapshot()
