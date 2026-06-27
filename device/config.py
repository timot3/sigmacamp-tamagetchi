# Edit these three lines for your setup, then `make upload` to the board.
WIFI_SSID = "REDACTED_WIFI"        # <- your WiFi network name
WIFI_PASS = "REDACTED"    # <- your WiFi password

# The laptop running `make server`. Must be on the SAME WiFi as the ESP32.
# (This was auto-filled with your current LAN IP; update it if your IP changes.)
SERVER_URL = "http://REDACTED_IP:5000"

# Name your pet! It shows on the wall and IS your pet's id on the server, so
# pick something nobody else has (twins with the same name share one pet).
PET_NAME = "Pixel"

# Which server action each BOOT-button gesture triggers. Use any action name
# from the server's petspec.py ACTIONS. Set a value to None to disable it.
BUTTONS = {
    "tap":    "feed",     # a quick tap
    "hold":   "play",     # press and hold
    "double": "sleep",    # two quick taps
}
