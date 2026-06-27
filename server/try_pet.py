"""Talk to the pet server from plain Python -- the same calls the ESP32 makes.

Start the server first (in another terminal):  make server
Then run this:                                 .venv/bin/python server/try_pet.py

An "API call" is just an HTTP request: you ask a URL for something (GET) or
tell it to do something (POST), and you get JSON back. That's it.
"""

import time
import requests   # `pip install requests` if you don't have it

# Where the server lives. Use http://localhost:5000 on the laptop running it,
# or http://<instructor-ip>:5000 from another machine on the same WiFi.
SERVER = "http://localhost:5000"
NAME = "test_pet_from_script"      # your pet's name (this is its id on the server)


def get_pet():
    """GET = "give me the current state". Returns a dict parsed from JSON."""
    r = requests.get(SERVER + "/pet", params={"name": NAME})
    return r.json()


def do(action):
    """POST = "do something". action is "feed", "play", or "sleep"."""
    r = requests.post(SERVER + "/" + action, params={"name": NAME})
    return r.json()


def wall():
    """The shared broadcast: everyone's pets + the latest actions."""
    return requests.get(SERVER + "/wall").json()


if __name__ == "__main__":
    print("Pet right now:", get_pet())

    print("\nFeeding...")
    print("After feeding:", do("feed"))

    print("\nPlaying...")
    print("After playing:", do("play"))

    # Watch the wall for a few seconds -- run this script as different NAMEs
    # (or curl other names) in other terminals and you'll see them show up.
    print("\nThe wall (everyone):")
    for _ in range(3):
        w = wall()
        print("  pets:", [p["name"] for p in w["pets"]])
        print("  latest:", w["feed"][:3])
        time.sleep(1)
