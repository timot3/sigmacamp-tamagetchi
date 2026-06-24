# Hacking the pet

The pet is built so almost every change is **one edit in one place**. The pieces
you hack are small declarative files; the "engine" files you can ignore.

| To… | Edit | Need to touch the device? |
|---|---|---|
| **Add an action** (e.g. `bath`) | `server/petspec.py` → `ACTIONS` | No — route is auto-created. Add a `BUTTONS` entry only if you want it on a button. |
| **Add a stat** (e.g. `cleanliness`) | `server/petspec.py` → `STATS` | No — the device draws a bar for it automatically. (Optional: a color in `petscreen.STAT_COLORS`.) |
| **Change how fast it drifts / how much actions do** | `server/petspec.py` numbers | No |
| **Add a mood** (e.g. `excited`) | `server/brains/rule.py` + one entry in `device/petscreen.py` `FACES` | One small face function |
| **Change what the pet says** | `server/brains/rule.py` → `LINES` / `ACTION_LINES` | No |
| **Change the buttons** | `device/config.py` → `BUTTONS` | (that *is* the device file) |
| **Change colors / faces / layout** | `device/petscreen.py` | yes (that's the renderer) |
| **Swap the personality** | run `BRAIN=rule` or `BRAIN=claude` | No |

Engine files you normally leave alone: `server/pet.py`, `server/app.py`,
`device/main.py`, `device/lib/*`.

## Examples

### Add an action: a "bath"
`server/petspec.py`:
```python
ACTIONS = {
    ...
    "bath": {"cleanliness": +40, "happiness": -5},
}
```
Restart `make server` → `POST /bath` now exists. Test it: open
`http://<laptop-ip>:5000/bath` in a browser.

### Add a stat: "cleanliness"
`server/petspec.py`:
```python
STATS = {
    ...
    "cleanliness": (90, -0.5),   # starts at 90, drops 0.5/sec
}
```
Restart the server, `make upload` nothing on the device — a CLEANLINESS bar
appears on the LCD on its own. (Give it a nicer color in
`device/petscreen.py` → `STAT_COLORS` if you like.)

### Bind the new action to a button
`device/config.py`:
```python
BUTTONS = {"tap": "feed", "hold": "bath", "double": "sleep"}
```
`make upload`, reboot the board.

### Add a mood + face
`server/brains/rule.py` (make `pick_mood` return `"excited"` somewhere), then in
`device/petscreen.py`:
```python
def face_excited(tft, cx, cy):
    _body(tft, cx, cy); _eyes_open(tft, cx, cy); _smile(tft, cx, cy, tongue=True)

FACES = { ..., "excited": face_excited }
```
Unknown moods just fall back to `DEFAULT_FACE`, so nothing breaks if you forget.

## How it fits together
```
server/petspec.py  ── the pet's body (stats + actions), single source of truth
server/brains/     ── personality (mood + what it says); swap rule <-> claude
        │  HTTP/JSON
device/main.py     ── generic loop: mirror the server, send actions, draw
device/petscreen.py── generic renderer: a bar per stat, a face per mood
device/offline.py  ── keeps the pet alive when the server is unreachable
device/config.py   ── WiFi + server URL + button gestures
```
