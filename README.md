# ESP32 Tamagotchi: SigmaCamp Demo

A virtual pet on an IdeaSpark ESP32 (1.9" color LCD). The pet's **body** is the
board; its **brain** is a Flask REST API on the laptop. The brain is swappable to be controlled by Claude (with an API key)

```
  ESP32 (MicroPython)              Laptop
 ┌───────────────────┐  WiFi /    ┌──────────────────────────────┐
 │ ST7789 LCD: face   │  HTTP+JSON │ Flask: GET /pet  POST /feed  │
 │ BOOT button = feed │ ◀────────▶ │  brain = rule | claude       │
 └───────────────────┘            └──────────────────────────────┘
```

## Hardware notes
- **Power it with a USB-A → USB-C cable.** USB-C → USB-C gives no power (the
  board lacks the CC resistors). It enumerates as `/dev/ttyUSB0` on Linux or a
  `COMx` port on Windows (CH340 — Windows needs the [CH340 driver](https://www.wch-ic.com/downloads/CH341SER_EXE.html)).
- Display: 170×320 ST7789 over SPI; landscape with the **USB port on the right**.

## One-time setup

The `make` targets below assume GNU Make. Linux has it out of the box; on Windows
use **WSL** (recommended — then follow the Linux steps inside it) or install Make
via [Chocolatey](https://chocolatey.org/) (`choco install make`). The firmware blob
isn't checked in — `make flash` (and `make firstboot`) download it automatically the
first time. You need `esptool` on your PATH for flashing and `mpremote` for
`make upload` (both are installed by the commands below).

### Linux
```bash
python3 -m venv .venv && .venv/bin/pip install mpremote esptool -r server/requirements.txt
# (needs python3-venv + a serial-port group:)
sudo usermod -aG dialout $USER     # then log out/in once
make flash                          # downloads MicroPython + writes it to the board
make upload                         # copy the device code onto the board
```

### Windows
```powershell
py -m venv .venv
.venv\Scripts\pip install mpremote esptool -r server/requirements.txt
make flash                          # downloads MicroPython + writes it to the board
make upload                         # copy the device code onto the board
```
No serial-port group is needed — just install the CH340 driver linked above. If a
port can't be found, check Device Manager for the board's `COMx` number.

## Run the whole thing
1. **Edit `device/config.py`** — your 2.4GHz WiFi name/password and the laptop's
   `SERVER_URL` (`http://<laptop-ip>:5000`). Find the laptop's IP with
   `hostname -I` on Linux or `ipconfig` on Windows (use the IPv4 address).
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
