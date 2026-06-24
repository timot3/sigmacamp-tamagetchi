"""THE PET, as plain data. This is the main file to hack.

Add a stat or an action here and the whole system adapts: the server makes a
route for each action automatically, and the ESP32 draws a bar for each stat
automatically. No other code to touch.
"""

PET_NAME = "Pixel"

# Each stat is 0..100.
#   name -> (starting value, drift per second)
#   drift > 0 means it RISES over time, drift < 0 means it FALLS.
STATS = {
    "hunger":    (30, +0.7),    # climbs -> pet gets hungry
    "happiness": (80, -0.4),    # falls  -> pet gets bored
    "energy":    (70, -0.3),    # falls  -> pet gets tired
}

# Each action nudges some stats. A GET+POST route is created for each name,
# e.g. ACTIONS["feed"] -> POST /feed.
#   name -> {stat: change, ...}
ACTIONS = {
    "feed":  {"hunger": -35, "happiness": +5},
    "play":  {"happiness": +25, "energy": -15, "hunger": +8},
    "sleep": {"energy": +45},
}
