# Hacking the pet

The whole server is two small files. `server/app.py` is the pet's **body** (a `Pet`
class: its stats, how they drift, and what actions do) plus the default **brain** (the
`think` function + `LINES`). `server/claude_brain.py` is the optional Claude brain. The
device files are the "engine" — you mostly leave them alone.

| To… | Edit | Need to touch the device? |
|---|---|---|
| **Add an action** (e.g. `bath`) | `server/app.py`: a `Pet` method + a small `@app.route` | No — add a `BUTTONS` entry only if you want it on a button. |
| **Add a stat** (e.g. `cleanliness`) | `server/app.py` → the `Stats` dataclass | No — the device draws a bar for it automatically. (Optional: a color in `petscreen.STAT_COLORS`.) |
| **Change how fast it drifts / how much actions do** | `server/app.py` numbers (`Pet.tick` / the action methods) | No |
| **Add a mood** (e.g. `excited`) | `server/app.py` → `think` + `LINES`, and one entry in `device/petscreen.py` `FACES` | One small face function |
| **Change what the pet says** | `server/app.py` → `LINES` | No |
| **Change the buttons** | `device/config.py` → `BUTTONS` | (that *is* the device file) |
| **Change colors / faces / layout** | `device/petscreen.py` | yes (that's the renderer) |
| **Swap the personality** | run `BRAIN=rule` or `BRAIN=claude` | No |

Engine files you normally leave alone: `device/main.py`, `device/petscreen.py`,
`device/lib/*`.

## Examples

### Add an action: a "bath"
`server/app.py` — add a method to `Pet`, then a route next to the others:
```python
class Pet:
    ...
    def bath(self):
        self.stats.cleanliness = clamp(self.stats.cleanliness + 40)
        self.stats.happiness   = clamp(self.stats.happiness   - 5)

@app.route("/bath", methods=["GET", "POST"])
def bath():
    pet.bath()
    return snapshot()
```
Restart `make server` → `POST /bath` now exists. Test it: open
`http://<laptop-ip>:5000/bath` in a browser.

### Add a stat: "cleanliness"
`server/app.py` → the `Stats` dataclass:
```python
@dataclass
class Stats:
    ...
    cleanliness: float = 90     # starts at 90
```
Make it drift in `Pet.tick` if you want, restart the server, and — with **no** change on
the device — a CLEANLINESS bar appears on the LCD on its own (`petscreen.draw` draws a bar
for every stat the server sends). Give it a nicer color in `device/petscreen.py` →
`STAT_COLORS` if you like.

### Bind the new action to a button
`device/config.py`:
```python
BUTTONS = {"tap": "feed", "hold": "bath", "double": "sleep"}
```
`make upload`, reboot the board.

### Add a mood + face
`server/app.py` (make `think` return `"excited"` somewhere, and add an `"excited"` entry to
`LINES`), then in `device/petscreen.py`:
```python
def face_excited(tft, cx, cy):
    _body(tft, cx, cy); _eyes_open(tft, cx, cy); _smile(tft, cx, cy, tongue=True)

FACES = { ..., "excited": face_excited }
```
Unknown moods just fall back to `DEFAULT_FACE`, so nothing breaks if you forget.

## How it fits together
```
server/app.py        ── the pet's body (Pet: stats + actions) + the rule brain
server/claude_brain.py ── the optional Claude brain; swap in with BRAIN=claude
        │  HTTP/JSON  (name, mood, message, stats)
device/main.py       ── generic loop: mirror the server, send actions, draw
device/petscreen.py  ── generic renderer: a bar per stat, a face per mood
device/offline.py    ── keeps the pet alive when the server is unreachable
device/config.py     ── WiFi + server URL + button gestures
```
