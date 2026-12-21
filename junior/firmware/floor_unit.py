# Busster Junior floor unit firmware (CircuitPython).
# Copied to the board as /code.py.
#
# Reads profiles.jsonl (format: junior/docs/profiles-format.md, version 2), shows the current song,
# and sends each slot's MIDI bytes exactly as written in the file. It never works out MIDI itself.
#   - Song up/down: next/previous song in file order, wrapping. Selecting a song sends slot 1 at once.
#   - Switches 1-8: send that slot's MIDI. An empty slot does nothing.
#   - On a song with "paginate": true, switch 8 turns the page (wrapping) and sends the first
#     patch on the new page; its LED is red.
#   LEDs: green = the patch last sent, blue = a patch is assigned, off = empty slot.
#
# Hardware:
#   MIDI OUT    UART TX on IO18, 31250 baud, through the 74AHCT125 to the DIN socket
#   LEDs        8 PL9823 on IO17 through the 74AHCT125, colour order R, G, B (see LED_ORDER)
#   Switches    MCP23017 at 0x27 on SDA = IO19, SCL = IO20; PA0-PA7 = switches 1-8,
#               PB0 = song down, PB1 = song up; a pressed button reads 0
#   File        /sd/profiles.jsonl (microSD card) if present, otherwise /profiles.jsonl
import json
import time

import board
import busio
import digitalio
import displayio
import neopixel_write
import terminalio
from adafruit_display_text import label

PATHS = ("/sd/profiles.jsonl", "/profiles.jsonl")
FORMAT, VERSION = "busster-junior-profiles", 2
SWITCHES, PAGE_SIZE = 8, 7
SONG_DOWN, SONG_UP = 8, 9            # button numbers 0-7 are switches 1-8
DEBOUNCE = 0.15                      # seconds a button is ignored after a press

LED_ORDER = (0, 1, 2)                # PL9823 takes red, green, blue; for WS2812B use (1, 0, 2)
BRIGHT = 40                          # LED brightness 0-255
OFF, BLUE, GREEN, RED = (0, 0, 0), (0, 0, BRIGHT), (0, BRIGHT, 0), (BRIGHT, 0, 0)

W, H = 800, 480
BLACK, WHITE, GREY, DIM = 0x000000, 0xFFFFFF, 0x9A9A9A, 0x505050
C_GREEN, C_BLUE, C_RED, C_ERR = 0x00C040, 0x1E50FF, 0xFF4A4A, 0xFF8B8B


# ---------- hardware ----------

uart = busio.UART(tx=board.IO18, rx=None, baudrate=31250)

led_pin = digitalio.DigitalInOut(board.IO17)
led_pin.direction = digitalio.Direction.OUTPUT

MCP = 0x27
i2c = busio.I2C(scl=board.IO20, sda=board.IO19)
while not i2c.try_lock():
    pass
i2c.writeto(MCP, bytes([0x0C, 0xFF]))        # GPPUA: pull-ups on port A
i2c.writeto(MCP, bytes([0x0D, 0xFF]))        # GPPUB: pull-ups on port B
_buf = bytearray(2)


def buttons_down():
    """Bit n set = button n held (0-7 switches 1-8, 8 song down, 9 song up)."""
    i2c.writeto_then_readfrom(MCP, bytes([0x12]), _buf)   # GPIOA, then GPIOB
    return ~(_buf[0] | (_buf[1] << 8)) & 0x3FF


def set_leds(colours):
    buf = bytearray(3 * SWITCHES)
    for i, rgb in enumerate(colours):
        buf[3 * i:3 * i + 3] = bytes([rgb[c] for c in LED_ORDER])
    neopixel_write.neopixel_write(led_pin, buf)


def send(hex_bytes):
    uart.write(bytes(int(x, 16) for x in hex_bytes.split()))


# ---------- screen ----------

def box(x, y, w, h, colour):
    pal = displayio.Palette(1)
    pal[0] = colour
    return displayio.TileGrid(displayio.Bitmap(w, h, 1), pixel_shader=pal, x=x, y=y)


def text(x, y, scale, colour=WHITE, anchor=(0, 0)):
    t = label.Label(terminalio.FONT, text=" ", color=colour, scale=scale)
    t.anchor_point = anchor
    t.anchored_position = (x, y)
    return t


def fit(s, scale, width):
    n = width // (6 * scale)                 # terminalio glyphs are 6 px wide
    return s if len(s) <= n else s[:n - 2] + ".."


root = displayio.Group()
root.append(box(0, 0, W, H, BLACK))
highlight = box(0, 270, W // SWITCHES - 6, 200, C_BLUE)
highlight.hidden = True
root.append(highlight)
t_song = text(16, 12, 6)
t_artist = text(18, 92, 3, GREY)
t_where = text(W - 16, 92, 3, GREY, (1, 0))
t_active = text(16, 150, 6, C_GREEN)
t_detail = text(18, 230, 3, GREY)
root.append(t_song)
root.append(t_artist)
root.append(t_where)
root.append(t_active)
root.append(t_detail)
COL = W // SWITCHES
t_nums, t_names = [], []
for i in range(SWITCHES):
    t_nums.append(text(i * COL + COL // 2, 285, 5, WHITE, (0.5, 0)))
    t_names.append(text(i * COL + COL // 2, 400, 2, WHITE, (0.5, 0)))
    root.append(t_nums[i])
    root.append(t_names[i])
board.DISPLAY.root_group = root


def show_message(title, detail=""):
    """Full-screen message for problems with the file; the switches do nothing."""
    t_song.text = fit(title, 6, W - 32)
    t_song.color = C_ERR
    t_artist.text = fit(detail, 3, W - 32)
    for t in (t_where, t_active, t_detail):
        t.text = " "
    for i in range(SWITCHES):
        t_nums[i].text = t_names[i].text = " "
    highlight.hidden = True
    set_leds([OFF] * SWITCHES)


# ---------- the profiles file ----------

def open_profiles():
    for path in PATHS:
        try:
            return path, open(path, "rb")
        except OSError:
            pass
    return None, None


def load_index(f):
    """Checks the header and returns the file offset of every song line."""
    header = json.loads(f.readline().decode("utf-8"))
    if header.get("format") != FORMAT:
        raise ValueError("not a Busster Junior profiles file")
    if header.get("version") != VERSION:
        raise ValueError("file version %s, this unit reads %d" % (header.get("version"), VERSION))
    offsets = []
    while True:
        pos = f.tell()
        line = f.readline()
        if not line:
            break
        if line.strip():
            offsets.append(pos)
    if not offsets:
        raise ValueError("the file has no songs")
    return offsets


def read_song(f, offset):
    f.seek(offset)
    return json.loads(f.readline().decode("utf-8"))


# ---------- the unit ----------

class Unit:
    def __init__(self, f, offsets):
        self.f, self.offsets = f, offsets
        self.index = 0
        self.song = None
        self.page = 0
        self.active = None              # slot position (0-based, across pages) last sent

    def paginates(self):
        return bool(self.song.get("paginate"))

    def page_count(self):
        return max(1, len(self.song["slots"]) // PAGE_SIZE) if self.paginates() else 1

    def slot_index(self, switch):
        return self.page * PAGE_SIZE + switch if self.paginates() else switch

    def select_song(self, index):
        self.index = index % len(self.offsets)
        self.song = read_song(self.f, self.offsets[self.index])
        self.page = 0
        self.active = None
        self.press(0)                   # selecting a song always sends slot 1 at once
        self.draw()

    def press(self, switch):
        if self.paginates() and switch == SWITCHES - 1:
            self.page = (self.page + 1) % self.page_count()
            self.active = None
            self.press(0)               # the first patch on the new page, at once
            return
        idx = self.slot_index(switch)
        slots = self.song["slots"]
        slot = slots[idx] if idx < len(slots) else None
        if slot:
            send(slot["midi"])
            self.active = idx

    def draw(self):
        s = self.song
        slots = s["slots"]
        t_song.color = WHITE
        t_song.text = fit(s.get("name", ""), 6, W - 32)
        t_artist.text = fit(s.get("artist", ""), 3, W // 2)
        where = "Song %d/%d" % (self.index + 1, len(self.offsets))
        if self.paginates():
            where += "   Page %d/%d" % (self.page + 1, self.page_count())
        t_where.text = where
        slot = slots[self.active] if self.active is not None else None
        if slot:
            sw = self.active % PAGE_SIZE + 1 if self.paginates() else self.active + 1
            t_active.text = fit("%d  %s" % (sw, slot.get("label") or slot.get("patch_name") or slot["number"]), 6, W - 32)
            t_detail.text = fit("%s  %s" % (slot["number"], slot.get("patch_name", "")), 3, W - 32)
        else:
            t_active.text = " "
            t_detail.text = " "
        colours = []
        highlight.hidden = True
        for i in range(SWITCHES):
            if self.paginates() and i == SWITCHES - 1:
                t_nums[i].text, t_nums[i].color = "8", C_RED
                t_names[i].text, t_names[i].color = "PAGE", C_RED
                colours.append(RED)
                continue
            idx = self.slot_index(i)
            sl = slots[idx] if idx < len(slots) else None
            t_nums[i].text = str(i + 1)
            t_nums[i].color = WHITE if sl else DIM
            t_names[i].text = fit((sl.get("label") or sl.get("patch_name") or sl["number"]) if sl else "-", 2, COL - 8)
            t_names[i].color = WHITE if sl else DIM
            if sl and idx == self.active:
                highlight.x = i * COL + 3
                highlight.hidden = False
                colours.append(GREEN)
            else:
                colours.append(BLUE if sl else OFF)
        set_leds(colours)

    def run(self):
        self.select_song(0)
        held = 0
        last_press = [0.0] * 10
        while True:
            now_down = buttons_down()
            pressed = now_down & ~held
            held = now_down
            if pressed:
                t = time.monotonic()
                for b in range(10):
                    if pressed & (1 << b) and t - last_press[b] >= DEBOUNCE:
                        last_press[b] = t
                        if b == SONG_DOWN:
                            self.select_song(self.index - 1)
                        elif b == SONG_UP:
                            self.select_song(self.index + 1)
                        else:
                            self.press(b)
                            self.draw()
            time.sleep(0.005)


def main():
    path, f = open_profiles()
    if f is None:
        show_message("No profiles.jsonl", "Put it on the card (or the board) and restart.")
        print("no profiles.jsonl in", PATHS)
        return
    try:
        offsets = load_index(f)
    except (ValueError, KeyError) as e:
        show_message("Can't read profiles", str(e))
        print(path, "error:", e)
        return
    print("reading", path, "-", len(offsets), "songs")
    Unit(f, offsets).run()


main()
while True:                             # keep the message on screen
    time.sleep(1)
