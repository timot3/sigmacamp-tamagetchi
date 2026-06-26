# Static render test -- draws a sample pet so we can check the layout
# without needing WiFi or the server yet. Cycles through all the moods.
import time
from display import make_display
import petscreen

tft = make_display()

SAMPLES = [
    {"name": "Pixel", "mood": "happy",   "message": "Hi! I feel great today!",
     "stats": {"hunger": 30, "happiness": 90, "energy": 75}},
    {"name": "Pixel", "mood": "hungry",  "message": "My tummy is rumbling... feed me?",
     "stats": {"hunger": 85, "happiness": 50, "energy": 60}},
    {"name": "Pixel", "mood": "playful", "message": "Wanna play a game?! :P",
     "stats": {"hunger": 40, "happiness": 80, "energy": 70}},
    {"name": "Pixel", "mood": "sleepy",  "message": "So sleepy... zzz",
     "stats": {"hunger": 35, "happiness": 60, "energy": 12}},
    {"name": "Pixel", "mood": "sad",     "message": "Nobody has played with me :(",
     "stats": {"hunger": 60, "happiness": 18, "energy": 40}},
]

idx = 0

while True:
    pet = SAMPLES[idx]
    # Show a sample action label on one frame so the bottom-left zone is testable.
    petscreen.draw(tft, pet, action="feed" if pet["mood"] == "hungry" else None)
    print("showing mood:", pet["mood"])
    time.sleep(2)
    idx = (idx + 1) % len(SAMPLES)
