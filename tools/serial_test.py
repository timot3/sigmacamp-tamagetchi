#!/usr/bin/env python3
"""Reset the ESP32 into normal run mode and read the MicroPython REPL banner."""
import sys, time
import serial

PORT = "/dev/ttyUSB0"
BAUD = 115200

s = serial.Serial(PORT, BAUD, timeout=0.2)

# ESP32 auto-reset to RUN mode: RTS->EN(reset), DTR->GPIO0(boot select).
# Keep GPIO0 high (dtr False) and pulse EN low then high.
s.dtr = False
s.rts = True      # assert reset (EN low)
time.sleep(0.1)
s.rts = False     # release reset -> normal boot
time.sleep(0.2)

# Nudge the REPL: send Ctrl-C then a newline + a probe command.
time.sleep(1.0)
s.write(b"\r\x03\x03")           # Ctrl-C twice to interrupt main.py if any
time.sleep(0.3)
s.write(b"\r\nimport sys; print('MPY', sys.implementation)\r\n")
time.sleep(0.5)

deadline = time.time() + 4
buf = b""
while time.time() < deadline:
    chunk = s.read(4096)
    if chunk:
        buf += chunk
s.close()

text = buf.decode("utf-8", "replace")
print("----- RAW SERIAL OUTPUT -----")
print(text if text.strip() else "(no output)")
print("----- END -----")
sys.exit(0 if "MicroPython" in text or "MPY" in text else 1)
