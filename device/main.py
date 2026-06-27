# The pet (engine -- you usually don't edit this). It connects to WiFi, mirrors
# the server's pet on the LCD, and sends actions when you press BOOT. If the
# server can't be reached it falls back to offline.py so the pet keeps living.
#
# Hack surface lives elsewhere:
#   device/config.py   -> WiFi, server URL, button gestures
#   device/petscreen.py-> colors + faces
#   device/offline.py  -> the offline fallback rules
#   server/app.py      -> the pet's stats + actions + brain (the real source of truth)
import time
import json
import socket
import network
from machine import Pin

import config
import offline
from display import make_display
import petscreen
import st7789py as st7789
import vga2_bold_16x32 as bigfont

POLL_MS = 2000          # how often to refresh from the server
FULL_REFRESH_MS = 60000 # safety net: wipe the whole screen this often (else partial)
BOOT_BUTTON = 0         # GPIO0 = the on-board BOOT button (the only usable one)
LONG_PRESS_MS = 400     # hold longer than this = the "hold" gesture
DOUBLE_TAP_MS = 300     # two taps within this gap = the "double" gesture
LOCAL_AFTER_MS = 30000  # if not connected within this after boot, go fully local
WIFI_POKE_MS = 3000     # min gap between connect() retries (don't spam the radio)


def status(tft, *lines):
    """Full-screen status message (WiFi / fatal errors)."""
    tft.fill(petscreen.BG)
    y = 56
    for line in lines:
        tft.text(bigfont, str(line)[:19], 8, y, st7789.WHITE, petscreen.BG)
        y += 36


def wifi_start():
    """Kick off WiFi association without blocking. The radio associates in the
    background while main()'s loop keeps running (rendering, buttons, offline
    brain); the loop watches wlan.isconnected() for the link to come up. Returns
    the WLAN handle to poll."""
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    # Skip connect() if the radio is already associating (e.g. it kept its state
    # across a soft reset) -- calling it then raises "Wifi Internal State Error".
    if not wlan.isconnected() and wlan.status() != network.STAT_CONNECTING:
        try:
            wlan.connect(config.WIFI_SSID, config.WIFI_PASS)
        except OSError as e:
            print("WiFi connect:", e)   # wifi_poll() will retry from the loop
    return wlan


def wifi_poll(wlan, state, now):
    """Non-blocking WiFi keepalive. Re-issues connect() after a failed
    association, retrying forever every WIFI_POKE_MS so the pet auto-reconnects
    whenever the AP comes back (even after it has fallen into fully-local mode).

    Only pokes when the radio is NOT mid-CONNECTING: calling connect() during
    association raises OSError "Wifi Internal State Error" (the IDF won't let you
    reconfigure a connecting STA), so we wait for a terminal status (e.g.
    NO_AP_FOUND) before trying again."""
    if wlan.isconnected():
        if not state["wifi"]:
            state["wifi"] = True
            print("WiFi connected, IP:", wlan.ifconfig()[0])
        return
    if state["wifi"]:                       # had a link a moment ago, lost it
        state["wifi"] = False
    if wlan.status() == network.STAT_CONNECTING:
        return                              # association in progress -- leave it alone
    if time.ticks_diff(now, state["wifi_poked"]) < WIFI_POKE_MS:
        return                              # too soon since the last attempt
    state["wifi_poked"] = now
    try:
        wlan.disconnect()                   # clear the failed state before retrying
    except OSError:
        pass
    try:
        wlan.connect(config.WIFI_SSID, config.WIFI_PASS)
    except OSError as e:
        print("WiFi retry failed:", e)


def request(method, path, timeout=5):
    """Tiny HTTP/1.0 client -> JSON dict. No external libraries needed."""
    hostport = config.SERVER_URL.split("://", 1)[1].split("/", 1)[0]
    if ":" in hostport:
        host, port = hostport.split(":")
        port = int(port)
    else:
        host, port = hostport, 80
    addr = socket.getaddrinfo(host, port)[0][-1]
    s = socket.socket()
    s.settimeout(timeout)
    try:
        s.connect(addr)
        s.send(("%s %s HTTP/1.0\r\nHost: %s\r\nConnection: close\r\n\r\n" % (
            method, path, host)).encode())
        data = b""
        while True:
            chunk = s.recv(512)
            if not chunk:
                break
            data += chunk
    finally:
        s.close()
    return json.loads(data.split(b"\r\n\r\n", 1)[1])


def _signature(pet, is_offline, action):
    """Fingerprint of everything on screen, so we only repaint on a change.
    `action` is in here so the label still repaints (to clear) when a poll
    returns an otherwise-identical pet."""
    s = pet.get("stats", {})
    return (is_offline, action, pet.get("name"), pet.get("mood"),
            pet.get("message"), tuple(sorted(s.items())))


def _snapshot(pet):
    """Copy of what we last drew, so petscreen.draw() can diff against it.
    Must be a copy: offline.step() mutates and returns the same pet dict."""
    return {"name": pet.get("name"), "mood": pet.get("mood"),
            "message": pet.get("message"), "stats": dict(pet.get("stats", {}))}


def main():
    tft = make_display()
    button = Pin(BOOT_BUTTON, Pin.IN, Pin.PULL_UP)      # pressed == 0
    wlan = wifi_start()                                  # non-blocking; link comes up later
    status(tft, "WiFi...", config.WIFI_SSID)             # splash until the first pet arrives

    # Identify our pet to the shared server: the name is the id. Riding along on
    # every request's query string means request()/drive() need no other change.
    qs = "?name=%s" % config.PET_NAME.replace(" ", "%20")

    now0 = time.ticks_ms()
    state = {"pet": None, "offline": False, "sig": None, "evolved": now0,
             "drawn": None, "drawn_offline": False, "action": None,
             "drawn_action": None, "full_at": 0, "wifi": False,
             "wifi_poked": now0}     # last connect() attempt (wifi_start just made one)

    def render():
        pet = state["pet"]
        if pet is None:
            return
        sig = _signature(pet, state["offline"], state["action"])
        if sig == state["sig"]:
            return
        now = time.ticks_ms()
        force = (state["drawn"] is None or
                 time.ticks_diff(now, state["full_at"]) >= FULL_REFRESH_MS)
        petscreen.draw(tft, pet, prev=state["drawn"], offline=state["offline"],
                       was_offline=state["drawn_offline"], action=state["action"],
                       was_action=state["drawn_action"], force=force)
        if force:
            state["full_at"] = now
        state["sig"] = sig
        state["drawn"] = _snapshot(pet)
        state["drawn_offline"] = state["offline"]
        state["drawn_action"] = state["action"]

    def drive(method, path, action=None, force_local=False):
        """Advance the pet once, then render. Uses the server while WiFi is up;
        otherwise -- or on any server error, or when force_local is set -- falls
        back to the local brain. The single path for polling, button actions, and
        the first-boot seed, online or local."""
        state["action"] = action        # shown bottom-left; None (a poll) clears it
        if state["wifi"] and not force_local:
            try:
                state["pet"] = request(method, path + qs)
                state["offline"] = False
                state["evolved"] = time.ticks_ms()
                render()
                return
            except Exception as e:
                print("offline (", path, "):", e)   # fall through to the local brain
        now = time.ticks_ms()
        dt = time.ticks_diff(now, state["evolved"]) / 1000
        state["evolved"] = now
        pet = state["pet"] if state["pet"] is not None else offline.new_pet()
        state["pet"] = offline.step(pet, dt, action)
        state["offline"] = True
        render()

    last_poll = -POLL_MS
    press_start = None
    pending_tap = None
    while True:
        now = time.ticks_ms()

        # Keep WiFi alive in the background without blocking the loop: retry
        # association forever, re-issuing connect() only when the radio isn't
        # mid-CONNECTING (see wifi_poll for why that gating matters).
        wifi_poll(wlan, state, now)

        # During the startup splash (no pet yet) a button press skips the wait
        # and starts the pet locally now -- "I don't want to wait for WiFi".
        if state["pet"] is None and button.value() == 0:
            drive("GET", "/pet", force_local=True)

        # BOOT button gestures -> action names from config.BUTTONS
        if button.value() == 0 and press_start is None:
            press_start = now
        elif button.value() == 1 and press_start is not None:
            held = time.ticks_diff(now, press_start)
            press_start = None
            if held >= LONG_PRESS_MS:
                gesture, pending_tap = "hold", None
            elif pending_tap is not None:
                gesture, pending_tap = "double", None
            else:
                gesture, pending_tap = None, now    # wait to see if a 2nd tap comes
            if gesture:
                action = config.BUTTONS.get(gesture)
                if action:
                    drive("POST", "/" + action, action)
            time.sleep(0.02)
        if pending_tap is not None and time.ticks_diff(now, pending_tap) > DOUBLE_TAP_MS:
            pending_tap = None
            action = config.BUTTONS.get("tap")
            if action:
                drive("POST", "/" + action, action)

        # Go fully local if WiFi never came up within the boot window.
        if state["pet"] is None and time.ticks_diff(now, now0) >= LOCAL_AFTER_MS:
            drive("GET", "/pet", force_local=True)

        # Periodic refresh: poll the server while WiFi is up (falling through to
        # the local brain on failure), else just tick the local pet so it keeps
        # living. Both go through drive(), which picks the right path.
        if time.ticks_diff(now, last_poll) >= POLL_MS:
            last_poll = now
            if state["wifi"] or state["pet"] is not None:
                drive("GET", "/pet")

        time.sleep(0.05)


main()
