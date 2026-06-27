"""Pixel the pet -- a tiny Flask API. The pet's BODY is the ESP32; this is its BRAIN.

Run it:  make server                 (rule-based personality)
    or:  BRAIN=claude make server     (Claude personality; needs ANTHROPIC_API_KEY)

One server, many pets: each device names its pet with ?name=Rex (the name is the
pet's id), so the whole camp shares one server on the instructor's laptop.

  GET  /                       -> the broadcast wall (everyone's pets + actions)
  GET  /pet?name=Rex           -> that pet's current stats + mood + message
  POST /feed|/play|/sleep?name=Rex -> do an action, broadcast it, return state
  GET  /wall                   -> JSON of all pets + recent broadcasts
(Actions also accept GET, so you can poke them from a phone browser.)
"""

import os
import sys
import time
import random

from flask import Flask, jsonify, request, send_file

# The pet's rules live in the shared source of truth (also uploaded to the
# device); pull that folder onto the path so both sides import the same module.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "shared"))
import petstate

app = Flask(__name__)


# ---- the BODY: the pet's stats, state, drift, and actions -----------------
# The stats (a plain dict), drift, and action deltas all come from petstate, so
# add a stat there -> a bar appears on the device automatically.
class Pet:
    def __init__(self, name):
        self.name = name
        self.stats = petstate.new_stats()
        self.last = time.time()

    def tick(self):  # drift toward hungry/bored/tired since the last check
        now = time.time()
        petstate.tick(self.stats, now - self.last)
        self.last = now

    def do(self, action):  # apply a named action (feed/play/sleep/...)
        petstate.act(self.stats, action)


# One server, many pets: each camper's device names its pet (?name=...), and the
# name IS the id. New names spawn a new pet on first sight. The wall reads them
# all back. feed_log is the broadcast: a short rolling list of "Rex was fed!".
pets = {}        # name -> Pet
feed_log = []    # recent broadcast lines, oldest first


def pet_for_request():
    name = request.args.get("name") or petstate.NAME
    p = pets.get(name)
    if p is None:
        p = pets[name] = Pet(name)
    return p


# ---- the BRAIN: stats -> a mood + a line. Swap it out with BRAIN=claude ----
LINES = {
    "happy": ["Life is good :)", "Hi friend!"],
    "hungry": ["Got any snacks?", "Feed me please!"],
    "sleepy": ["So sleepy... zzz", "Nap time?"],
    "sad": ["I feel lonely", "Will you play?"],
    "angry": ["FEED ME. NOW.", "stop ignoring me!!", "rage. pure rage."],
}


def think(name, stats):
    mood = petstate.mood(stats)
    return mood, random.choice(LINES[mood])


# Pick the brain. The device never knows which one answered -- same JSON either
# way. `think` above stays the rule brain (claude_brain falls back to it).
brain = think
if os.environ.get("BRAIN") == "claude":
    from claude_brain import think as brain  # think(name, stats) -> (mood, message)


def snapshot(pet):
    pet.tick()
    mood, message = brain(pet.name, pet.stats)
    return dict(
        name=pet.name,
        mood=mood,
        message=message,
        stats={k: round(v) for k, v in pet.stats.items()},
    )


# What each action announces on the wall: "Rex was fed!", etc.
VERBS = {"feed": "was fed", "play": "played", "sleep": "went to sleep"}


def do_action(action):
    """Apply an action to the named pet, broadcast it, return the new state."""
    pet = pet_for_request()
    pet.do(action)
    feed_log.append("%s %s!" % (pet.name, VERBS.get(action, "did " + action)))
    del feed_log[:-20]              # keep only the last 20 broadcasts
    return jsonify(snapshot(pet))


# ---- the API: GET the pet, POST an action ---------------------------------
@app.get("/")
def index():
    return send_file("wall.html")  # the shared broadcast wall (HTML + JS)


@app.route("/pet", methods=["GET"])
def get_pet():
    return jsonify(snapshot(pet_for_request()))


@app.route("/feed", methods=["GET", "POST"])
def feed():
    return do_action("feed")


@app.route("/play", methods=["GET", "POST"])
def play():
    return do_action("play")


@app.route("/sleep", methods=["GET", "POST"])
def sleep():
    return do_action("sleep")


@app.get("/wall")
def wall():
    """Everyone's pets + the latest broadcasts, for the wall page to poll."""
    return jsonify(
        pets=[snapshot(p) for p in pets.values()],
        feed=list(reversed(feed_log)),   # newest first
    )
