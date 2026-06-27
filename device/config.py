# Edit these three lines for your setup, then `make upload` to the board.
WIFI_SSID = "YOUR_WIFI_NAME"        # <- your 2.4GHz WiFi network name
WIFI_PASS = "YOUR_WIFI_PASSWORD"    # <- your WiFi password

# The laptop running `make server`. Must be on the SAME WiFi as the ESP32.
# Find your laptop's LAN IP with `hostname -I` and put it here.
SERVER_URL = "http://192.168.1.100:5000"

# Name your pet! It shows on the wall and IS your pet's id on the server, so
# pick something nobody else has (twins with the same name share one pet).
PET_NAME = "ChangeMe"

# Which server action each BOOT-button gesture triggers. Use any action name
# from the server's petspec.py ACTIONS. Set a value to None to disable it.
BUTTONS = {
    "tap":    "feed",     # a quick tap
    "hold":   "play",     # press and hold
    "double": "sleep",    # two quick taps
}
