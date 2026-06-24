# LCD smoke test for the IdeaSpark ESP32 1.9" 170x320 ST7789 board.
# Pins (from board docs): MOSI=23, SCLK=18, CS=15, DC=2, RST=4, BLK=32.
# The 170-wide panel is centered in the ST7789's 240-wide RAM -> x offset 35.
from machine import Pin, SPI
import st7789py as st7789
import vga2_bold_16x32 as font

# (madctl, width, height, xstart, ystart, needs_swap) per rotation 0..3
DISPLAY_170x320 = (
    (0x00, 170, 320, 35, 0, False),   # portrait
    (0x60, 320, 170, 0, 35, False),   # landscape  <- we use this
    (0xc0, 170, 320, 35, 0, False),   # portrait flipped
    (0xa0, 320, 170, 0, 35, False),   # landscape flipped
)

spi = SPI(1, baudrate=30_000_000, sck=Pin(18), mosi=Pin(23))
tft = st7789.ST7789(
    spi, 170, 320,
    reset=Pin(4, Pin.OUT),
    dc=Pin(2, Pin.OUT),
    cs=Pin(15, Pin.OUT),
    backlight=Pin(32, Pin.OUT),
    rotation=1,                       # landscape 320x170
    custom_rotations=DISPLAY_170x320,
)

w, h = tft.width, tft.height          # expect 320 x 170
tft.fill(st7789.BLACK)
tft.fill_rect(0,        0, w // 3, h, st7789.RED)
tft.fill_rect(w // 3,   0, w // 3, h, st7789.GREEN)
tft.fill_rect(2*w // 3, 0, w // 3, h, st7789.BLUE)
tft.text(font, "RED", 12,          60, st7789.WHITE, st7789.RED)
tft.text(font, "GRN", w // 3 + 12, 60, st7789.BLACK, st7789.GREEN)
tft.text(font, "BLU", 2*w//3 + 12, 60, st7789.WHITE, st7789.BLUE)
print("LCD test drawn: %dx%d landscape, R|G|B bars + labels" % (w, h))
