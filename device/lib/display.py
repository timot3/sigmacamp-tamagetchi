# Hardware setup for the IdeaSpark ESP32 1.9" 170x320 ST7789 board.
# This is the "boring but correct" wiring config -- campers normally leave it alone.
# Verified working: landscape, USB port on the RIGHT, 35px x-offset, BGR color order.
from machine import Pin, SPI
import st7789py as st7789

# (madctl, width, height, xstart, ystart, needs_swap) for rotations 0..3.
# The 170-wide panel sits centered in the ST7789's 240-wide RAM -> 35px offset.
_DISPLAY_170x320 = (
    (0x00, 170, 320, 35, 0, False),   # 0: portrait
    (0x60, 320, 170, 0, 35, False),   # 1: landscape (USB on right)  <- we use this
    (0xc0, 170, 320, 35, 0, False),   # 2: portrait flipped
    (0xa0, 320, 170, 0, 35, False),   # 3: landscape flipped
)


def make_display():
    """Return a ready-to-use ST7789 display object (320x170 landscape)."""
    spi = SPI(1, baudrate=30_000_000, sck=Pin(18), mosi=Pin(23))
    return st7789.ST7789(
        spi, 170, 320,
        reset=Pin(4, Pin.OUT),
        dc=Pin(2, Pin.OUT),
        cs=Pin(15, Pin.OUT),
        backlight=Pin(32, Pin.OUT),
        rotation=1,
        custom_rotations=_DISPLAY_170x320,
    )
