# Draws WHATEVER the server sends -- any set of stats, any mood. This is the
# fun file to hack: change the colors, tweak the faces, add a new face.
#   - add a stat on the server  -> a bar shows up here automatically
#   - add a mood                -> add one entry to FACES below
import st7789py as st7789
import vga2_bold_16x32 as bigfont   # 16x32 -> the pet's name
import vga1_8x8 as smallfont        # 8x8   -> labels + messages

# ---- Colors (hack here!) -------------------------------------------------
BG     = st7789.color565(18, 18, 28)
BODY   = st7789.color565(120, 205, 120)
EYE    = st7789.BLACK
MOUTH  = st7789.BLACK
TEXT   = st7789.WHITE
TONGUE = st7789.color565(240, 90, 120)
WARN   = st7789.color565(240, 90, 90)     # also the "offline" dot
ONLINE_DOT = st7789.color565(70, 200, 110)

# Bar color per stat name; any stat not listed uses DEFAULT_BAR.
STAT_COLORS = {
    "hunger":    st7789.color565(240, 170, 60),
    "happiness": st7789.color565(240, 220, 70),
    "energy":    st7789.color565(80, 200, 240),
    "ragebait":  st7789.color565(230, 60, 60),
}
DEFAULT_BAR = st7789.color565(180, 180, 180)


# ---- Faces: one small function per mood (add an entry to add a mood) ------
def _body(tft, cx, cy):
    tft.fill_rect(cx - 48, cy - 48, 96, 96, BODY)

def _eyes_open(tft, cx, cy):
    tft.fill_rect(cx - 29, cy - 19, 14, 14, EYE)
    tft.fill_rect(cx + 15, cy - 19, 14, 14, EYE)

def _eyes_closed(tft, cx, cy):
    tft.fill_rect(cx - 31, cy - 12, 18, 3, EYE)
    tft.fill_rect(cx + 13, cy - 12, 18, 3, EYE)

def _smile(tft, cx, cy, tongue=False):
    my = cy + 22
    tft.fill_rect(cx - 22, my, 44, 6, MOUTH)
    tft.fill_rect(cx - 26, my - 6, 6, 6, MOUTH)
    tft.fill_rect(cx + 20, my - 6, 6, 6, MOUTH)
    if tongue:
        tft.fill_rect(cx - 8, my + 4, 16, 8, TONGUE)

def face_happy(tft, cx, cy):
    _body(tft, cx, cy); _eyes_open(tft, cx, cy); _smile(tft, cx, cy)

def face_playful(tft, cx, cy):
    _body(tft, cx, cy); _eyes_open(tft, cx, cy); _smile(tft, cx, cy, tongue=True)

def face_hungry(tft, cx, cy):
    _body(tft, cx, cy); _eyes_open(tft, cx, cy)
    tft.fill_rect(cx - 9, cy + 22, 18, 14, MOUTH)        # little open mouth

def face_sad(tft, cx, cy):
    _body(tft, cx, cy); _eyes_open(tft, cx, cy)
    my = cy + 22                                         # frown
    tft.fill_rect(cx - 22, my + 4, 44, 6, MOUTH)
    tft.fill_rect(cx - 26, my + 10, 6, 6, MOUTH)
    tft.fill_rect(cx + 20, my + 10, 6, 6, MOUTH)

def face_sleepy(tft, cx, cy):
    _body(tft, cx, cy); _eyes_closed(tft, cx, cy)
    tft.fill_rect(cx - 14, cy + 26, 28, 5, MOUTH)

def face_angry(tft, cx, cy):
    _body(tft, cx, cy); _eyes_open(tft, cx, cy)
    # brows angled down toward the nose -> the classic >:( glare
    tft.fill_rect(cx - 34, cy - 28, 14, 5, MOUTH)
    tft.fill_rect(cx - 22, cy - 24, 8, 5, MOUTH)
    tft.fill_rect(cx + 20, cy - 28, 14, 5, MOUTH)
    tft.fill_rect(cx + 14, cy - 24, 8, 5, MOUTH)
    # gritted-teeth grimace
    my = cy + 22
    tft.fill_rect(cx - 20, my, 40, 10, MOUTH)
    tft.fill_rect(cx - 13, my + 2, 4, 6, BG)
    tft.fill_rect(cx - 2, my + 2, 4, 6, BG)
    tft.fill_rect(cx + 9, my + 2, 4, 6, BG)

FACES = {
    "happy": face_happy, "playful": face_playful, "hungry": face_hungry,
    "sad": face_sad, "sleepy": face_sleepy, "angry": face_angry,
}
DEFAULT_FACE = face_happy        # used for any mood without its own face


# ---- Generic bits (engine) -----------------------------------------------
def _bar(tft, x, y, w, value, color):
    h = 14
    # Local stats are floats (drift needs sub-unit precision); coerce to int so
    # the fill width stays an int -- the display rejects float coordinates.
    value = 0 if value < 0 else 100 if value > 100 else int(value)
    tft.rect(x, y, w, h, st7789.WHITE)
    fill = (w - 2) * value // 100
    if fill:
        tft.fill_rect(x + 1, y + 1, fill, h - 2, color)
    if fill < w - 2:
        tft.fill_rect(x + 1 + fill, y + 1, (w - 2) - fill, h - 2, BG)

def _wrap_text(tft, msg, x, y, maxw, color, max_lines=2):
    per_line = max(1, maxw // 8)
    line, cur, n = y, "", 0
    for word in msg.split():
        if len(cur) + len(word) + 1 > per_line:
            tft.text(smallfont, cur, x, line, color, BG)
            n += 1
            if n >= max_lines:
                return                 # hard cut: drop anything past max_lines
            line, cur = line + 10, word
        else:
            cur = (cur + " " + word).strip()
    if cur and n < max_lines:
        tft.text(smallfont, cur, x, line, color, BG)


def draw(tft, pet, prev=None, offline=False, was_offline=False,
         action=None, was_action=None, force=False):
    """pet = {'name', 'mood', 'message', 'stats': {<any name>: 0..100}}

    Differential redraw: only the regions that differ from `prev` are repainted.
    A real full-screen clear happens only on the first draw (prev is None), when
    the set of stats changes (the bar layout moves), or when `force` is set
    (main.py uses force for a periodic safety-net repaint).
    """
    stats = pet.get("stats", {})
    pstats = (prev or {}).get("stats", {})

    # The bar column positions depend on the set/order of stat names, so a
    # changed stat set means everything below moves -> repaint the whole screen.
    layout_changed = sorted(stats) != sorted(pstats)
    full = force or prev is None or layout_changed
    if full:
        tft.fill(BG)
        prev = None                    # below, every element repaints

    # Face -- _body() covers the whole face box, so it self-clears.
    if full or pet.get("mood") != prev.get("mood"):
        FACES.get(pet.get("mood"), DEFAULT_FACE)(tft, 80, 52)

    # Name -- clear first: a shorter new name would leave leftover glyphs.
    if full or pet.get("name") != prev.get("name"):
        tft.fill_rect(6, 104, 9 * 16, 32, BG)
        tft.text(bigfont, pet.get("name", "Pet")[:9], 6, 104, TEXT, BG)

    # A labelled bar for every stat, auto-spaced down the right column.
    # (sorted() because MicroPython dicts have no guaranteed order.)
    # _bar() self-clears and the label is constant, so only changed stats repaint.
    names = sorted(stats)
    sx, sw, top, bottom = 168, 146, 6, 132
    slot = (bottom - top) // max(1, len(names))
    for i, name in enumerate(names):
        if not full and stats.get(name) == pstats.get(name):
            continue
        y = top + i * slot
        color = STAT_COLORS.get(name, DEFAULT_BAR)
        tft.text(smallfont, name.upper()[:18], sx, y, color, BG)
        _bar(tft, sx, y + 12, sw, stats.get(name, 0), color)

    # Message -- two lines max (140, 150), clear first so a shorter message
    # leaves no stale lines. The bottom row (y=160) is reserved below, so the
    # message can't spill onto the action label / connectivity dot.
    message_changed = full or pet.get("message") != prev.get("message")
    if message_changed:
        tft.fill_rect(6, 140, 308, 18, BG)
        _wrap_text(tft, pet.get("message", ""), 6, 140, 308, TEXT, max_lines=2)

    # Last action (feed/play/sleep) in the bottom-left corner. main.py sets it on
    # a button press and clears it (None) on the next /pet poll.
    if full or action != was_action:
        tft.fill_rect(6, 160, 120, 8, BG)           # stays well left of the dot
        if action:
            tft.text(smallfont, action, 6, 160, TEXT, BG)

    # Connectivity indicator: a colored dot + label in the bottom-right corner.
    if full or offline != was_offline:
        color, label = (WARN, "offline") if offline else (ONLINE_DOT, "online")
        bx = 320 - 8 - 4 - len(label) * 8           # right-align dot+label
        tft.fill_rect(bx - 2, 160, 8 + 4 + 7 * 8 + 2, 8, BG)   # clear widest case
        tft.fill_rect(bx, 160, 8, 8, color)         # the dot (8x8)
        tft.text(smallfont, label, bx + 12, 160, color, BG)
