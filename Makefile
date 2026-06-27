# Makefile for the ESP32 Tamagotchi camp demo.
#
# How the board was flashed (encoded in `make flash`):
#   1. Download MicroPython ESP32_GENERIC v1.28.0 firmware.
#   2. esptool writes it at offset 0x1000 using --no-stub, because the
#      apt-packaged esptool 4.7.0 is missing the ESP32 stub flasher. The ROM
#      loader can't do a full chip-erase, so we write-only (the write is
#      hash-verified by esptool, so this is safe for a fresh board).
#
# Serial-port access: the board enumerates as /dev/ttyUSB0 owned by root:dialout.
# Every recipe runs through `with_port`, which uses `sg dialout` if this shell
# isn't in the dialout group yet (you only need to log out/in once after
# `sudo usermod -aG dialout $USER` to drop the sg fallback).
#
# Remember: power the board with a USB-A -> USB-C cable (USB-C -> C gives no power).

PORT         ?= /dev/ttyUSB0
BAUD         ?= 460800
FIRMWARE     := firmware/ESP32_GENERIC-v1.28.0.bin
FIRMWARE_URL := https://micropython.org/resources/firmware/ESP32_GENERIC-20260406-v1.28.0.bin
ESPTOOL      ?= esptool
MPREMOTE     := .venv/bin/mpremote

# Run a command with serial-port access, falling back to `sg dialout` when the
# current shell hasn't picked up the dialout group membership yet.
with_port = if id -nG | grep -qw dialout; then $(1); else sg dialout -c '$(1)'; fi

.PHONY: help flash firstboot firmware chip erase upload run repl reset server clean \
        esptool-check mpremote-check

# --- Tool checks ----------------------------------------------------------
# Fail early with a friendly hint instead of a confusing error mid-flash.
esptool-check:
	@command -v $(ESPTOOL) >/dev/null 2>&1 || { \
	  echo "ERROR: '$(ESPTOOL)' not found on PATH."; \
	  echo "  Install it with:  sudo apt install esptool   (or: pip install esptool)"; \
	  exit 1; }

mpremote-check:
	@{ [ -x $(MPREMOTE) ] || command -v mpremote >/dev/null 2>&1; } || { \
	  echo "ERROR: mpremote not found at '$(MPREMOTE)'."; \
	  echo "  Create the venv:  python3 -m venv .venv && .venv/bin/pip install mpremote flask requests"; \
	  exit 1; }

help:
	@echo "Targets:"
	@echo "  make firmware  - download MicroPython firmware ($(notdir $(FIRMWARE)))"
	@echo "  make flash     - write MicroPython to the board at 0x1000 (PORT=$(PORT))"
	@echo "  make firstboot - nuke all flash, then reflash firmware (factory reset)"
	@echo "  make chip      - read chip + flash info"
	@echo "  make upload    - copy device/ + shared/ code + libs onto the board"
	@echo "  make run FILE=device/render_test.py - run a local script on the board (Ctrl-C to stop)"
	@echo "  make repl      - open the MicroPython REPL (Ctrl-] to exit)"
	@echo "  make reset     - soft-reset the board"
	@echo "  make server    - run the Flask pet API on the laptop"
	@echo "Override the port with:  make flash PORT=/dev/ttyUSB1"

# --- Firmware + flashing --------------------------------------------------
firmware: $(FIRMWARE)

$(FIRMWARE):
	@mkdir -p firmware
	curl -fsSL -o $(FIRMWARE) $(FIRMWARE_URL)
	@echo "Downloaded $(FIRMWARE)"

flash: esptool-check $(FIRMWARE)
	@$(call with_port,$(ESPTOOL) --chip esp32 --port $(PORT) --baud $(BAUD) --no-stub write_flash -z 0x1000 $(FIRMWARE))
	@echo "Flashed. Run 'make repl' to confirm MicroPython boots."

# Factory reset: wipe everything, then reprogram the firmware.
#
# A real `erase_flash` needs the esptool stub (see `erase`), which the apt build
# lacks. So instead we blank flash from WIPE_OFFSET to the end of the chip by
# *writing* 0xFF over it -- write_flash erases each sector before writing, even
# on the --no-stub ROM loader (the same trick `flash` relies on). Then `flash`
# reprograms the bootloader, partition table and app. On the next boot
# MicroPython finds an empty filesystem bootsec and reformats it, so the board
# comes up factory-fresh -- this is the cure for a "filesystem appears to be
# corrupted" reboot loop.
#
# It blanks sector-by-sector over serial, so a 16MB chip takes a few minutes.
# WIPE_OFFSET defaults to 0x9000 (start of nvs) so saved wifi creds / nvs are
# wiped too; pass WIPE_OFFSET=0x200000 to keep nvs and nuke only the filesystem.
WIPE_OFFSET ?= 0x9000

firstboot: esptool-check $(FIRMWARE)
	@echo ">>> firstboot: nuking flash from $(WIPE_OFFSET), then reflashing (takes a few minutes)"
	@size=$$($(call with_port,$(ESPTOOL) --chip esp32 --port $(PORT) --baud 115200 --no-stub flash_id) \
	    | sed -n 's/.*Detected flash size: \([0-9]*\)MB.*/\1/p'); \
	  test -n "$$size" || { echo "could not detect flash size"; exit 1; }; \
	  bytes=$$(( size * 1024 * 1024 - $(WIPE_OFFSET) )); \
	  echo "    flash=$${size}MB, blanking $$bytes bytes at $(WIPE_OFFSET)"; \
	  python3 -c "open('firmware/blank.bin','wb').write(b'\xff' * $$bytes)"
	@$(call with_port,$(ESPTOOL) --chip esp32 --port $(PORT) --baud $(BAUD) --no-stub write_flash -z $(WIPE_OFFSET) firmware/blank.bin)
	@rm -f firmware/blank.bin
	@$(MAKE) flash PORT=$(PORT)
	@echo "firstboot complete. Run 'make repl' to confirm, then 'make upload'."

chip: esptool-check
	@$(call with_port,$(ESPTOOL) --chip esp32 --port $(PORT) --baud 115200 --no-stub flash_id)

# Full chip-erase needs the esptool stub, which the apt build is missing.
# Documented here for when a complete esptool (e.g. `pip install esptool`) is
# available; it will fail on the --no-stub ROM loader.
erase:
	@$(call with_port,$(ESPTOOL) --chip esp32 --port $(PORT) --baud $(BAUD) erase_flash)

# --- Device code ----------------------------------------------------------
upload: mpremote-check
	@$(call with_port,$(MPREMOTE) connect $(PORT) fs cp device/lib/*.py :)
	@$(call with_port,$(MPREMOTE) connect $(PORT) fs cp shared/*.py :)
	@$(call with_port,$(MPREMOTE) connect $(PORT) fs cp device/*.py :)
	@echo "Uploaded device + shared code to $(PORT)."

# Run a local script ON the board without copying it (its imports must already
# be uploaded). Usage:  make run FILE=device/render_test.py   (Ctrl-C to stop)
run:
	@test -n "$(FILE)" || { echo "Usage: make run FILE=device/<script>.py"; exit 2; }
	@$(call with_port,$(MPREMOTE) connect $(PORT) run $(FILE))

repl:
	@$(call with_port,$(MPREMOTE) connect $(PORT) repl)

reset:
	@$(call with_port,$(MPREMOTE) connect $(PORT) reset)

# --- Laptop-side server ---------------------------------------------------
server:
	cd server && BRAIN=$${BRAIN:-rule} ../.venv/bin/flask --app app run --host 0.0.0.0

clean:
	rm -f $(FIRMWARE)
