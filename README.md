# ESP32 Tamagotchi — summer camp API demo

A virtual pet on an IdeaSpark ESP32 (1.9" color LCD). The pet's **body** is the
board; its **brain** is a Flask REST API on the laptop. Swapping the brain
(rule-based ↔ Claude) never touches the device — that's the API lesson.

```
  ESP32 (MicroPython)              Laptop
 ┌───────────────────┐  WiFi /    ┌──────────────────────────────┐
 │ ST7789 LCD: face   │  HTTP+JSON │ Flask: GET /pet  POST /feed  │
 │ BOOT button = feed │ ◀────────▶ │  brain = rule | claude       │
 └───────────────────┘            └──────────────────────────────┘
```

## Hardware notes
- **Power it with a USB-A → USB-C cable.** USB-C → USB-C gives no power (the
  board lacks the CC resistors). It enumerates as `/dev/ttyUSB0` (CH340).
- Display: 170×320 ST7789 over SPI; landscape with the **USB port on the right**.

## One-time setup
```bash
python3 -m venv .venv && .venv/bin/pip install mpremote -r server/requirements.txt
# (needs python3-venv + a serial-port group:)
sudo usermod -aG dialout $USER     # then log out/in once
make flash                          # downloads MicroPython + writes it to the board
make upload                         # copy the device code onto the board
```
The firmware blob isn't checked in — `make flash` (and `make firstboot`) download it
automatically the first time. You need `esptool` on your PATH for flashing
(`sudo apt install esptool`) and `mpremote` for `make upload`.

## Run the whole thing
1. **Edit `device/config.py`** — your 2.4GHz WiFi name/password and the laptop's
   `SERVER_URL` (`http://<laptop-ip>:5000`; find the IP with `hostname -I`).
   Re-run `make upload` after editing.
2. **Terminal A — start the brain:**
   ```bash
   make server                 # rule-based (default)
   # or:  BRAIN=claude ANTHROPIC_API_KEY=sk-... make server
   ```
3. **Terminal B — start the pet** (board auto-runs `main.py` on boot):
   ```bash
   make reset                  # reboot the board into the pet
   #  or 'make repl' to watch its prints live (Ctrl-D reboots, Ctrl-] exits)
   ```
4. The LCD shows **WiFi… → Connected! <ip> → the pet**. Press **BOOT** to feed it
   (watch the hunger bar drop). Leave it alone and it gets hungry/bored/sleepy.

## The "swap the brain" demo
Stop the server, restart it with a different brain (or edit the rule brain in
`server/app.py`), and the **device is untouched** yet the pet's personality
changes:
```bash
BRAIN=claude ANTHROPIC_API_KEY=sk-... make server
```

## Handy targets
`make help` lists them all: `flash`, `upload`, `run FILE=…`, `repl`, `reset`,
`server`, `chip`, `firmware`.

## What campers edit
Most changes are a few lines in one place — see **[HACKING.md](HACKING.md)**.
- `server/app.py` — the whole pet brain: its stats + actions (the `Pet` class) and the
  rule personality (`think` + `LINES`). Add a stat → a bar appears on the device
  automatically; add an action → add a small `@app.route` next to the others.
- `server/claude_brain.py` — the optional Claude personality (the "swap the brain" demo).
- `device/config.py` — WiFi, server URL, and which button gesture does what.
- `device/petscreen.py` — colors and the faces.

Engine files you can ignore: `device/main.py`, `device/lib/*`.
