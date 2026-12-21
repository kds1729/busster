"""Builds main-board-wired.kicad_sch: the same circuit as main-board.kicad_sch, drawn
with real wires between the parts. Power and ground use power symbols (+5V,
+3V3, GND); every signal is a drawn wire, with a small name label on it so the
net names match the board.

Hand-placed layout (positions in 2.54 mm grid units). Check it with
kicad-cli sch erc and the pad-by-pad compare against the board.

Run with KiCad's Python:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 gen_sch_wired.py
"""
import os
import uuid
from collections import Counter

import pcbnew
from sch_common import Q, dump, find, first, flat_symbol, pins_of, pl9823, lib_for, HERE, G, PROJECT

OUT = os.path.join(HERE, "main-board-wired.kicad_sch")
root = str(uuid.uuid4())
libsyms = {}
items = []
points = Counter()          # connection points, for junction dots
pin_at = {}                 # (ref, pin) -> (x, y) on the sheet


def U():
    return Q(str(uuid.uuid4()))


def eff(hide=False, justify=None, size=1.27):
    e = ["effects", ["font", ["size", size, size]]]
    if justify:
        e.append(["justify", justify])
    if hide:
        e.append(["hide", "yes"])
    return e


def P(gx, gy):
    """grid units -> mm"""
    return (round(gx * G, 4), round(gy * G, 4))


def xform(px, py, rot, mirror):
    vx, vy = px, -py
    if mirror:
        vx = -vx
    if rot == 90:
        vx, vy = vy, -vx
    elif rot == 180:
        vx, vy = -vx, -vy
    elif rot == 270:
        vx, vy = -vy, vx
    return vx, vy


# ---------------- board data ----------------
board = pcbnew.LoadBoard(os.path.join(HERE, "main-board.kicad_pcb"))
BOARD = {}
for fp in board.GetFootprints():
    fpid = fp.GetFPID()
    BOARD[fp.GetReference()] = (fp.GetValue(), f"{fpid.GetLibNickname()}:{fpid.GetLibItemName()}",
                                {str(p.GetNumber()): p.GetNetname() for p in fp.Pads() if p.GetNumber()})

_pwr = [0]


TWO_PIN = ("Device:R", "Device:C", "Device:C_Polarized", "Device:D_Schottky", "Device:D_Zener", "Device:Polyfuse")


def field_pos(lib_id, name, x, y, rot, mirror, pins):
    """Readable spots for Reference / Value: beside two-pin parts and connectors.
    Returns (x, y, justify) or None to keep the library position."""
    if name not in ("Reference", "Value"):
        return None
    ref = name == "Reference"
    if lib_id in TWO_PIN:
        horiz = (rot in (0, 180)) if lib_id.endswith(("D_Schottky", "D_Zener")) else (rot in (90, 270))
        if horiz:
            return (x, y + (-2.54 if ref else 2.54), None)
        return (x + 2.0, y + (-1.27 if ref else 1.27), "left")
    if lib_id.startswith("Connector_Generic"):
        ys = sorted(p[1] for p in pins.values())
        side = -1 if mirror else 1
        return (x + side * 2.6, ys[0] if ref else ys[-1], "right" if mirror else "left")
    return None


def sym(lib_id, ref, at, unit=1, rot=0, mirror=False, value=None, footprint="", show_value=True):
    """Place a symbol; at is in grid units. Returns {pin number: (x, y)}."""
    if lib_id not in libsyms:
        ln, nm = lib_id.split(":")
        libsyms[lib_id] = pl9823() if ln == "BussterJr" else flat_symbol(ln, nm)
    s = libsyms[lib_id]
    x, y = P(*at)
    power = ref.startswith("#")
    if value is None:
        value = BOARD[ref][0] if ref in BOARD else lib_id.split(":")[1]
    if ref in BOARD:
        footprint = BOARD[ref][1]
    node = ["symbol", ["lib_id", Q(lib_id)], ["at", x, y, rot]]
    if mirror:
        node.append(["mirror", "y"])
    node += [["unit", unit], ["exclude_from_sim", "no"], ["in_bom", "no" if power else "yes"],
             ["on_board", "no" if power else "yes"], ["dnp", "no"], ["uuid", U()]]
    out = {}
    for num, px, py, ang in pins_of(s, unit):
        dx, dy = xform(px, py, rot, mirror)
        out[num] = (round(x + dx, 4), round(y + dy, 4))
    for p in find(s, "property"):
        name = p[1]
        pat = first(p, "at")
        dx, dy = xform(float(pat[1]), float(pat[2]), rot, mirror)
        val = {"Reference": ref, "Value": value, "Footprint": footprint}.get(name, p[2])
        hidden = name not in ("Reference", "Value") or (power and name == "Reference") \
            or (name == "Value" and not show_value)
        fp_ = field_pos(lib_id, name, x, y, rot, mirror, out)
        fx, fy, just = fp_ if fp_ else (x + dx, y + dy, None)
        node.append(["property", Q(name), Q(val), ["at", round(fx, 4), round(fy, 4), 0], eff(hide=hidden, justify=just)])
    for num, px, py, ang in pins_of(s, unit):
        node.append(["pin", Q(num), ["uuid", U()]])
        pt = out[num]
        points[pt] += 1
        if not power:
            pin_at[(ref, num)] = pt
    node.append(["instances", ["project", Q(PROJECT), ["path", Q("/" + root), ["reference", Q(ref)], ["unit", unit]]]])
    items.append(node)
    return out


def power(kind, pt, rot=0, show_value=True):
    """Power symbol (GND, +5V, +3V3, PWR_FLAG) with its pin on pt (mm)."""
    _pwr[0] += 1
    ref = f"#FLG{_pwr[0]:02d}" if kind == "PWR_FLAG" else f"#PWR{_pwr[0]:02d}"
    sym(f"power:{kind}", ref, (pt[0] / G, pt[1] / G), rot=rot, value=kind, show_value=show_value)


def wire(*pts):
    """Wire through the given points (mm), one segment per pair."""
    for a, b in zip(pts, pts[1:]):
        if a == b:
            continue
        items.append(["wire", ["pts", ["xy", a[0], a[1]], ["xy", b[0], b[1]]],
                      ["stroke", ["width", 0], ["type", "default"]], ["uuid", U()]])
    for i, p in enumerate(pts):
        points[p] += 1 if i in (0, len(pts) - 1) else 2


def label(net, pt, ang=0):
    items.append(["label", Q(net), ["at", pt[0], pt[1], ang], eff(justify="left" if ang == 0 else "right", size=1.0),
                  ["uuid", U()]])


def nc(pt):
    items.append(["no_connect", ["at", pt[0], pt[1]], ["uuid", U()]])


def text(s, at, size=2.0):
    x, y = P(*at)
    items.append(["text", Q(s), ["exclude_from_sim", "no"], ["at", x, y, 0], eff(justify="left", size=size), ["uuid", U()]])


def gx(pt, d):
    return (round(pt[0] + d * G, 4), pt[1])


def gy(pt, d):
    return (pt[0], round(pt[1] + d * G, 4))


# =============== A. power: 5 V DC jack -> fuse -> +5V, with reverse and over-voltage protection ===============
text("Power in: 5 V centre-positive DC jack, resettable fuse, reverse-polarity shunt, over-voltage crowbar", (6, 12), size=1.5)
j4 = sym("Connector_Generic:Conn_01x02", "J4", (8, 16), mirror=True)
f1 = sym("Device:Polyfuse", "F1", (16, 16), rot=90)
c2 = sym("Device:C_Polarized", "C2", (20, 17.5))
d1 = sym("Device:D_Schottky", "D1", (25, 17.5), rot=270)
d3 = sym("Device:D_Zener", "D3", (30, 17.5), rot=270)
r7 = sym("Device:R", "R7", (33, 21), rot=90)
r8 = sym("Device:R", "R8", (35.5, 22.5))
q1 = sym("Device:Q_SCR_KAG", "Q1", (38, 20))
fin = P(12, 16)
wire(j4["1"], fin, f1["1"]); label("+5V_IN", gx(j4["1"], 0.5)); power("PWR_FLAG", fin)
g4 = gx(j4["2"], 2)
wire(j4["2"], g4, gy(g4, 1), gy(g4, 2)); power("PWR_FLAG", gy(g4, 1), rot=90); power("GND", gy(g4, 2))
flag5, p5 = P(43, 16), P(48, 16)
wire(f1["2"], c2["1"], d1["1"], d3["1"], P(38, 16), flag5, p5)
power("+5V", p5); power("PWR_FLAG", flag5)
power("GND", c2["2"]); power("GND", d1["2"])
wire(P(38, 16), q1["2"]); power("GND", q1["1"])
wire(d3["2"], P(30, 20), P(30, 21), r7["1"]); label("ZEN", P(30, 20))
g = P(35.5, 21)
wire(r7["2"], g, q1["3"]); label("SCR_G", q1["3"], ang=180)
power("GND", r8["2"])

# =============== C. 74AHCT125: LED data and MIDI OUT ===============
text("3.3 V -> 5 V buffer, LED data, MIDI OUT", (44, 25), size=1.5)
u2a = sym("74xx:74AHCT125", "U2", (34, 27), unit=1)
u2b = sym("74xx:74AHCT125", "U2", (34, 34), unit=2)
power("GND", u2a["1"]); power("GND", u2b["4"])
r4 = sym("Device:R", "R4", (40.5, 27), rot=90)
wire(u2a["3"], r4["1"]); label("LED_BUF", u2a["3"])
r5 = sym("Device:R", "R5", (40.5, 34), rot=90)
wire(u2b["6"], r5["1"]); label("MIDI_BUF", u2b["6"])
j3 = sym("Connector_Generic:Conn_01x03", "J3", (52, 34))
wire(r5["2"], j3["2"]); label("MIDI5", gx(r5["2"], 3))
r6 = sym("Device:R", "R6", (46.5, 30), rot=90)
wire(r6["2"], P(49, 30), P(49, 33), j3["1"]); label("MIDI4", r6["2"])
power("+5V", r6["1"])
p = P(48, 35); wire(j3["3"], p); power("GND", p)
text("MIDI DIN: J3 1 = pin 4, 2 = pin 5, 3 = pin 2 (shield)", (44, 38.5), size=1.2)
# spare gates C and D: inputs to GND, enables high (off), outputs open
for unit, at in ((3, (72, 27)), (4, (72, 34))):
    u = sym("74xx:74AHCT125", "U2", at, unit=unit)
    ins, oe, outp = {3: ("9", "10", "8"), 4: ("12", "13", "11")}[unit]
    p = gx(u[ins], -2); wire(u[ins], p); power("GND", p)
    p = gy(u[oe], 1); wire(u[oe], p); power("+5V", p, rot=180)
    nc(u[outp])
text("spare gates", (70, 23.5), size=1.2)
u2e = sym("74xx:74AHCT125", "U2", (86, 31), unit=5)
power("+5V", u2e["14"]); power("GND", u2e["7"])
c4 = sym("Device:C", "C4", (93, 31.5))
power("+5V", c4["1"]); power("GND", c4["2"])

# =============== B. Sunton connector, MCP23017, switches ===============
text("To the Sunton: 1-2 to P1 (5V, GND), 3-6 to P4 (IO17, IO18, 3V3, GND), 7-8 to P3 (IO19, IO20)", (4, 38.5), size=1.2)
j2 = sym("Connector_Generic:Conn_01x08", "J2", (10, 44), mirror=True)
d2 = sym("Device:D_Schottky", "D2", (17.5, 41))
wire(j2["1"], d2["1"]); label("SUN5V", j2["1"])
p = P(22, 41); wire(d2["2"], p); power("+5V", p)
p = gx(j2["2"], 2); wire(j2["2"], p); power("GND", p, rot=90, show_value=False)
p = gx(j2["5"], 4); wire(j2["5"], p); power("+3V3", p, rot=270)
p = gx(j2["6"], 2); wire(j2["6"], p); power("GND", p, rot=90, show_value=False)
wire(j2["3"], P(26, 43), P(26, 27), u2a["2"]); label("IO17", j2["3"])
wire(j2["4"], P(28, 44), P(28, 34), u2b["5"]); label("IO18", j2["4"])

u1 = sym("Interface_Expansion:MCP23017x-x-SP", "U1", (46, 56))
r2 = sym("Device:R", "R2", (30, 45.5), rot=180)       # pin 1 (SDA) at the bottom
r3 = sym("Device:R", "R3", (32, 49.5))                # pin 1 (SCL) at the top
power("+3V3", r2["2"]); power("+3V3", r3["2"], rot=180)
wire(j2["8"], r3["1"], u1["12"]); label("SCL", j2["8"])
wire(j2["7"], r2["1"], P(38, 47), P(38, 49), u1["13"]); label("SDA", j2["7"])
for n in ("11", "14", "19", "20"):
    nc(u1[n])
for n in range(3, 9):
    nc(u1[str(n)])
r1 = sym("Device:R", "R1", (36.5, 58), rot=270)
wire(u1["18"], r1["1"]); label("RESET", r1["1"])
p = P(33, 58); wire(r1["2"], p); power("+3V3", p)
top = P(39, 61)
wire(u1["15"], P(39, 62)); wire(u1["16"], P(39, 63)); wire(u1["17"], P(39, 64))
wire(top, P(39, 62), P(39, 63), P(39, 64)); power("+3V3", top)
vflag, vtop = P(46, 44), P(46, 42)
wire(u1["9"], vflag, vtop); power("+3V3", vtop); power("PWR_FLAG", vflag, rot=270)
c3 = sym("Device:C", "C3", (53, 43.5))
wire(vtop, c3["1"]); power("GND", c3["2"])
power("GND", u1["10"])

XP = 70                                     # x of the switch connector pins
text("Footswitches (each closes to GND)", (60, 44.5), size=1.5)
gp = [u1[str(21 + i)] for i in range(8)] + [u1["1"], u1["2"]]
for n in range(10):
    yc = 48 + n * 3
    sw = sym("Connector_Generic:Conn_01x02", f"SW{n+1}", (XP + 2, yc))
    xn = XP - 4 - n
    if gp[n][1] == sw["1"][1]:
        wire(gp[n], sw["1"])
    else:
        wire(gp[n], (round(xn * G, 4), gp[n][1]), (round(xn * G, 4), sw["1"][1]), sw["1"])
    label(f"SW{n+1}", gx(sw["1"], -2.5))
    p = gx(sw["2"], -1); wire(sw["2"], p); power("GND", p, rot=270, show_value=False)

# =============== D. LED chain ===============
text("LEDs: PL9823-F5, data chained 1 -> 8 (pins: 1 DIN, 2 VDD, 3 GND, 4 DOUT)", (6, 83), size=1.5)
leds = []
for i in range(8):
    x = 14 + 14 * i
    led = sym("BussterJr:PL9823-F5", f"LED{i+1}", (x, 96))
    power("+5V", led["2"]); power("GND", led["3"])
    c = sym("Device:C", f"C{11+i}", (x + 6, 88.5))
    power("+5V", c["1"]); power("GND", c["2"])
    leds.append(led)
for i in range(7):
    wire(leds[i]["4"], leds[i + 1]["1"]); label(f"LED_D{i+1}_{i+2}", leds[i]["4"])
nc(leds[7]["4"])
# data in: R4 -> over the top, down the left side -> LED 1
wire(r4["2"], P(42, 23), P(6, 23), P(6, 96), leds[0]["1"])
label("LED_DIN1", P(6, 70))

# =============== E. mounting holes ===============
text("Mounting holes (H2 = chassis ground)", (12, 104.5), size=1.5)
for i in range(8):
    ref = f"H{i+1}"
    if BOARD[ref][2].get("1"):
        h = sym("Mechanical:MountingHole_Pad", ref, (14 + 8 * i, 108))
        power("GND", h["1"])
    else:
        sym("Mechanical:MountingHole", ref, (14 + 8 * i, 108))

# ---------------- junction dots where three or more things meet ----------------
for pt, n in points.items():
    if n >= 3:
        items.append(["junction", ["at", pt[0], pt[1]], ["diameter", 0], ["color", 0, 0, 0, 0], ["uuid", U()]])

sch = ["kicad_sch", ["version", 20231120], ["generator", Q("eeschema")], ["generator_version", Q("8.0")],
       ["uuid", Q(root)], ["paper", Q("A3")],
       ["title_block", ["title", Q("Busster Junior main board (wired)")], ["rev", Q("draft 1")],
        ["comment", 1, Q("Drawn by gen_sch_wired.py; same circuit as main-board.kicad_sch")]],
       ["lib_symbols"] + list(libsyms.values())] + items + [["sheet_instances", ["path", Q("/"), ["page", Q("1")]]]]
open(OUT, "w").write(dump(sch) + "\n")

# every board part must be on the sheet
missing = sorted(set(BOARD) - {r for r, _ in pin_at} - {f"H{i}" for i in range(1, 9)})
print("saved", OUT, "symbols", sum(1 for i in items if i[0] == "symbol"), "missing", missing)
