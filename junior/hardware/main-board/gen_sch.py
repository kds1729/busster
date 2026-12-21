"""Builds main-board.kicad_sch from main-board.kicad_pcb, so the two always agree.

Every part on the board becomes a symbol; every pin gets a short wire and a net
label with the pad's net name (no long wires). Pins with no net get a no-connect
flag. Four PWR_FLAGs mark the nets fed from outside or through a passive part (GND, +3V3, +5V_IN, +5V).

Run with KiCad's Python after gen_board.py:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 gen_sch.py
"""
import copy
import os
import re
import uuid
import pcbnew

from sch_common import *  # noqa: F401,F403  (Q, parse, dump, find, first, flat_symbol, pins_of, units_of, pl9823, lib_for, HERE, G, PROJECT)
def g(v):
    return round(v / G) * G


# placement on an A3 sheet (mm); multi-unit parts get one spot per unit
PLACE = {
    # power
    "J4": (20, 45), "F1": (40, 45), "C2": (60, 55), "D1": (80, 55), "D3": (100, 45), "R7": (120, 45),
    "R8": (120, 70), "Q1": (140, 55), "D2": (160, 45),
    # MCP23017 and friends
    "U1": (75, 135), "C3": (25, 115), "R1": (25, 140), "R2": (125, 105), "R3": (145, 105),
    "J2": (175, 135),
    # buffer + MIDI
    ("U2", 1): (235, 40), ("U2", 2): (235, 65), ("U2", 3): (235, 90), ("U2", 4): (235, 115), ("U2", 5): (290, 75),
    "C4": (315, 75), "R4": (270, 40), "R5": (270, 100), "R6": (340, 40), "J3": (370, 60),
}
for i in range(8):
    PLACE[f"LED{i+1}"] = (30 + i * 47, 215)
    PLACE[f"C{11+i}"] = (30 + i * 47, 250)
for i in range(10):
    PLACE[f"SW{i+1}"] = (250 + (i // 5) * 60, 140 + (i % 5) * 12.7)
for i in range(8):
    PLACE[f"H{i+1}"] = (30 + i * 25, 280)
FLAGS = [("GND", (165, 25)), ("+3V3", (185, 25)), ("+5V_IN", (205, 25)), ("+5V", (225, 25))]

# ---------------- read the board ----------------
board = pcbnew.LoadBoard(os.path.join(HERE, "main-board.kicad_pcb"))
parts = []
for fp in board.GetFootprints():
    ref = fp.GetReference()
    pads = {}
    for p in fp.Pads():
        if p.GetNumber():
            pads[str(p.GetNumber())] = p.GetNetname()
    fpid = fp.GetFPID()
    parts.append((ref, fp.GetValue(), f"{fpid.GetLibNickname()}:{fpid.GetLibItemName()}", pads))

# ---------------- build ----------------
root = str(uuid.uuid4())
libsyms = {}
items = []


def U():
    return Q(str(uuid.uuid4()))


def eff(hide=False, justify=None):
    e = ["effects", ["font", ["size", 1.27, 1.27]]]
    if justify:
        e.append(["justify", justify])
    if hide:
        e.append(["hide", "yes"])
    return e


def label(net, x, y, ang):
    just = {0: "left", 180: "right", 90: "left", 270: "right"}[ang]
    items.append(["label", Q(net), ["at", x, y, ang], eff(justify=just), ["uuid", U()]])


def wire(x1, y1, x2, y2):
    items.append(["wire", ["pts", ["xy", x1, y1], ["xy", x2, y2]], ["stroke", ["width", 0], ["type", "default"]], ["uuid", U()]])


def place(lib_id, ref, value, footprint, x, y, unit, pins_net):
    if lib_id not in libsyms:
        ln, nm = lib_id.split(":")
        libsyms[lib_id] = pl9823() if ln == "BussterJr" else flat_symbol(ln, nm)
    sym = libsyms[lib_id]
    x, y = g(x), g(y)
    node = ["symbol", ["lib_id", Q(lib_id)], ["at", x, y, 0], ["unit", unit],
            ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"], ["dnp", "no"], ["uuid", U()]]
    for p in find(sym, "property"):
        name = p[1]
        at = first(p, "at")
        val = {"Reference": ref, "Value": value, "Footprint": footprint}.get(name, p[2])
        hidden = any(isinstance(e, list) and e[0] == "effects" and any(isinstance(h, list) and h[0] == "hide" and h[1] == "yes" for h in e) for e in p) \
            or (name not in ("Reference", "Value"))
        node.append(["property", Q(name), Q(val), ["at", x + float(at[1]), y - float(at[2]), float(at[3]) if len(at) > 3 else 0], eff(hide=hidden)])
    for num, px, py, ang in pins_of(sym, unit):
        node.append(["pin", Q(num), ["uuid", U()]])
        cx, cy = x + px, y - py                         # connection point on the sheet
        out = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[int(ang) % 360]
        net = pins_net.get(num, "")
        if net:
            ex, ey = cx + out[0] * G, cy + out[1] * G
            wire(cx, cy, ex, ey)
            label(net, ex, ey, {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}[out])
        else:
            items.append(["no_connect", ["at", cx, cy], ["uuid", U()]])
    node.append(["instances", ["project", Q(PROJECT), ["path", Q("/" + root), ["reference", Q(ref)], ["unit", unit]]]])
    items.append(node)


for ref, value, footprint, pads in sorted(parts):
    lib_id = lib_for(ref, value)
    if lib_id.startswith("BussterJr"):
        libsyms.setdefault(lib_id, pl9823())
    else:
        ln, nm = lib_id.split(":")
        libsyms.setdefault(lib_id, flat_symbol(ln, nm))
    for unit in units_of(libsyms[lib_id]):
        pos = PLACE.get((ref, unit)) or PLACE[ref]
        place(lib_id, ref, value, footprint, pos[0], pos[1], unit, pads)

for i, (net, (x, y)) in enumerate(FLAGS):
    place("power:PWR_FLAG", f"#FLG0{i+1}", "PWR_FLAG", "", x, y, 1, {"1": net})

sch = ["kicad_sch", ["version", 20231120], ["generator", Q("eeschema")], ["generator_version", Q("8.0")],
       ["uuid", Q(root)], ["paper", Q("A3")],
       ["title_block", ["title", Q("Busster Junior main board")], ["rev", Q("draft 1")],
        ["comment", 1, Q("Generated from main-board.kicad_pcb by gen_sch.py; labels carry the nets")]],
       ["lib_symbols"] + list(libsyms.values())] + items + \
      [["sheet_instances", ["path", Q("/"), ["page", Q("1")]]]]
out = os.path.join(HERE, "main-board.kicad_sch")
open(out, "w").write(dump(sch) + "\n")
print("saved", out, "symbols", sum(1 for i in items if i[0] == "symbol"), "labels", sum(1 for i in items if i[0] == "label"))

# ---- the project's own symbol library (just the PL9823) so KiCad can find it ----
own = pl9823()
own[1] = Q("PL9823-F5")
open(os.path.join(HERE, "BussterJr.kicad_sym"), "w").write(
    dump(["kicad_symbol_lib", ["version", 20231120], ["generator", Q("gen_sch.py")], own]) + "\n")
open(os.path.join(HERE, "sym-lib-table"), "w").write(
    '(sym_lib_table\n  (version 7)\n  (lib (name "BussterJr")(type "KiCad")(uri "${KIPRJMOD}/BussterJr.kicad_sym")(options "")(descr "Busster Junior parts"))\n)\n')
