"""The pet REST API. The endpoints come straight from petspec.ACTIONS, so a new
action in petspec.py becomes a working route here with no edits to this file.

Run it:  make server           (rule-based personality)
    or:  BRAIN=claude make server   (Claude personality; needs ANTHROPIC_API_KEY)

  GET  /pet      -> current stats + mood + message + the action list
  POST /<action> -> apply an action (feed, play, sleep, ...), return new state
(Actions also accept GET so you can test them from a phone browser.)
"""
import os

from flask import Flask, jsonify

import petspec
from pet import PetState
from brains import get_brain

app = Flask(__name__)

pet = PetState(os.environ.get("PET_NAME"))
brain = get_brain(os.environ.get("BRAIN", "rule"))
print("[server] pet=%r brain=%r actions=%s"
      % (pet.name, brain.name, list(petspec.ACTIONS)))


def snapshot(action):
    """Advance time, ask the brain how the pet feels, return the full state."""
    pet.tick()
    reply = brain.respond(pet, action)
    return {
        "name": pet.name,
        "stats": pet.stats(),               # whatever stats petspec declares
        "age_min": pet.age_min(),
        "mood": reply["mood"],
        "message": reply["message"],
        "actions": list(petspec.ACTIONS),   # so the device can advertise them
        "brain": brain.name,
    }


@app.route("/")
def index():
    return "Pet API running. Try /pet, or actions: " + ", ".join(petspec.ACTIONS) + "\n"


@app.get("/pet")
def get_pet():
    return jsonify(snapshot("idle"))


def _make_handler(action):
    def handler():
        pet.do(action)
        return jsonify(snapshot(action))
    return handler


# One GET+POST route per action in the spec -- no per-action boilerplate.
for _name in petspec.ACTIONS:
    app.add_url_rule("/" + _name, _name, _make_handler(_name), methods=["GET", "POST"])
