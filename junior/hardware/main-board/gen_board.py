"""Builds main-board.kicad_pcb (draft placement + nets, no traces) for the main board.

Run with KiCad's own Python:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 gen_board.py

Positions are chassis (x, y) in cm (origin front-left of the box, y towards the
back), converted to KiCad mm with the back edge at the top of the screen.
LEDs sit on the top side (facing the panel); every other part is on the bottom.
"""
import os
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"

# ---- chassis numbers (junior/docs/enclosure.md) ----
PCB_X0, PCB_X1, PCB_Y0, PCB_Y1 = 3.125, 52.755, 6.0, 10.0
PITCH = 48.08 / 7
XS = [3.9 + i * PITCH for i in range(8)]          # switch / LED x
LED_Y = 8.0
SONG_X = [(XS[0] + XS[1]) / 2, (XS[6] + XS[7]) / 2]
MID = [(XS[i] + XS[i + 1]) / 2 for i in range(7)]  # midpoints between LEDs


def mm(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM((x - PCB_X0) * 10 + 50), pcbnew.FromMM((PCB_Y1 - y) * 10 + 50))


board = pcbnew.BOARD()
nets = {}


def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n
    return nets[name]


# ---- project footprints (BussterJr.pretty) come from gen_footprints.py; run it first ----
IO = pcbnew.PCB_IO_KICAD_SEXPR()
MYLIB = os.path.join(HERE, "BussterJr.pretty")
LED_FP = "LED_PL9823_5mm_Staggered"


def part(lib, name, ref, value, x, y, pads, rot=0, bottom=True):
    path = MYLIB if lib == "BussterJr" else f"{LIB}/{lib}.pretty"
    fp = IO.FootprintLoad(path, name)
    fp.SetReference(ref)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetValue(value)
    board.Add(fp)
    fp.SetOrientationDegrees(rot)
    if bottom:
        fp.SetLayerAndFlip(pcbnew.B_Cu)
    # centre the pads on (x, y)
    ps = list(fp.Pads())
    cx = sum(p.GetPosition().x for p in ps) / len(ps)
    cy = sum(p.GetPosition().y for p in ps) / len(ps)
    tgt = mm(x, y)
    fp.Move(pcbnew.VECTOR2I(int(tgt.x - cx), int(tgt.y - cy)))
    for p in ps:
        n = pads.get(p.GetNumber())
        if n:
            p.SetNet(net(n))
    return fp


# ---- outline ----
def edge(x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(mm(x1, y1)); s.SetEnd(mm(x2, y2))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(pcbnew.FromMM(0.1))
    board.Add(s)


for a, b in [((PCB_X0, PCB_Y0), (PCB_X1, PCB_Y0)), ((PCB_X1, PCB_Y0), (PCB_X1, PCB_Y1)),
             ((PCB_X1, PCB_Y1), (PCB_X0, PCB_Y1)), ((PCB_X0, PCB_Y1), (PCB_X0, PCB_Y0))]:
    edge(*a, *b)

# ---- LEDs (top side) and their capacitors ----
# PL9823 pin order checked on a real LED: 1 DIN, 2 VDD, 3 GND, 4 DOUT.
for i, x in enumerate(XS):
    din = "LED_DIN1" if i == 0 else f"LED_D{i}_{i+1}"
    dout = f"LED_D{i+1}_{i+2}" if i < 7 else ""
    part("BussterJr", LED_FP, f"LED{i+1}", "PL9823-F5", x, LED_Y,
         {"1": din, "2": "+5V", "3": "GND", "4": dout}, bottom=False)
    cx = x + (0.55 if i == 0 else -0.55 if i == 7 else 0)
    part("Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P2.50mm", f"C{11+i}", "100n", cx, 9.1,
         {"1": "+5V", "2": "GND"})

# ---- switch wire pads ----
for i, x in enumerate(XS):
    part("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", f"SW{i+1}", f"switch {i+1}",
         x, 6.45, {"1": f"SW{i+1}", "2": "GND"}, rot=90)
for i, (x, name) in enumerate(zip(SONG_X, ["song down", "song up"])):
    part("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", f"SW{9+i}", name,
         x, 9.55, {"1": f"SW{9+i}", "2": "GND"}, rot=90)

# ---- 8 mounting holes along the front and back edges, 4.5 mm in ----
# front: between switches 1-2, 3-4, 5-6, 7-8; back: both ends and between 2-3, 6-7
HOLE_IN = 0.45
holes = [MID[0], MID[2], MID[4], MID[6], 3.55, MID[1], MID[5], PCB_X1 - (3.55 - PCB_X0)]
holes_y = [PCB_Y0 + HOLE_IN] * 4 + [PCB_Y1 - HOLE_IN] * 4
for i, (x, y) in enumerate(zip(holes, holes_y)):
    if i == 1:   # front, between switches 3 and 4, next to the power parts: plated, the chassis-ground point
        h = part("MountingHole", "MountingHole_3.2mm_M3_Pad", f"H{i+1}", "M3 GND", x, y, {"1": "GND"}, bottom=False)
    else:
        h = part("MountingHole", "MountingHole_3.2mm_M3", f"H{i+1}", "M3", x, y, {}, bottom=False)
    h.Reference().SetVisible(False)   # the label would hang off the board edge

# ---- power, between LEDs 3 and 4 ----
# 5 V centre-positive supply. F1 resettable fuse; D1 shunt Schottky trips it on a reversed supply;
# crowbar: above about 6.4 V the zener D3 fires the SCR Q1, which shorts the rail (unplug to reset).
part("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", "J4", "DC 5V", 19.6, 9.55,
     {"1": "+5V_IN", "2": "GND"}, rot=90)
part("Fuse", "Fuse_BelFuse_0ZRE0016FF_L9.9mm_W3.8mm", "F1", "PTC 1.6A", 19.6, 8.0, {"1": "+5V_IN", "2": "+5V"})
part("Diode_THT", "D_DO-201AD_P15.24mm_Horizontal", "D1", "1N5822", 22.0, 8.0, {"1": "+5V", "2": "GND"})
part("Package_TO_SOT_THT", "TO-220-3_Vertical", "Q1", "BT151-500R", 22.9, 6.85,
     {"1": "GND", "2": "+5V", "3": "SCR_G"})
part("Diode_THT", "D_DO-35_SOD27_P7.62mm_Horizontal", "D3", "1N5232B 5.6V", 22.4, 9.55, {"1": "+5V", "2": "ZEN"})
part("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "R7", "100", 22.4, 8.85,
     {"1": "ZEN", "2": "SCR_G"})
part("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "R8", "1k", 23.6, 8.0,
     {"1": "SCR_G", "2": "GND"}, rot=90)
part("Capacitor_THT", "CP_Radial_D6.3mm_P2.50mm", "C2", "100u 16V", 20.9, 9.35, {"1": "+5V", "2": "GND"})
part("Diode_THT", "D_DO-41_SOD81_P10.16mm_Horizontal", "D2", "1N5819", 25.6, 9.55, {"1": "SUN5V", "2": "+5V"})

# ---- MCP23017, between LEDs 4 and 5 ----
mcp = {"9": "+3V3", "10": "GND", "12": "SCL", "13": "SDA", "15": "+3V3", "16": "+3V3", "17": "+3V3",
       "18": "RESET", "1": "SW9", "2": "SW10"}
mcp.update({str(21 + i): f"SW{i+1}" for i in range(8)})
part("Package_DIP", "DIP-28_W7.62mm", "U1", "MCP23017-E/SP", 27.94, 6.85, mcp, rot=90)
part("Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P2.50mm", "C3", "100n", 25.45, 6.85, {"1": "+3V3", "2": "GND"}, rot=90)
part("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "R1", "10k", 25.6, 8.0, {"1": "RESET", "2": "+3V3"})
part("Connector_PinHeader_2.54mm", "PinHeader_1x08_P2.54mm_Vertical", "J2", "Sunton", 27.94, 9.55,
     {"1": "SUN5V", "2": "GND", "3": "IO17", "4": "IO18", "5": "+3V3", "6": "GND", "7": "SDA", "8": "SCL"}, rot=90)
part("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "R2", "4k7 (opt)", 30.1, 8.85, {"1": "SDA", "2": "+3V3"})
part("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "R3", "4k7 (opt)", 30.1, 9.35, {"1": "SCL", "2": "+3V3"})

# ---- 74AHCT125 + MIDI, between LEDs 5 and 6 ----
u2 = {"1": "GND", "2": "IO17", "3": "LED_BUF", "4": "GND", "5": "IO18", "6": "MIDI_BUF", "7": "GND",
      "9": "GND", "10": "+5V", "12": "GND", "13": "+5V", "14": "+5V"}
part("Package_DIP", "DIP-14_W7.62mm", "U2", "74AHCT125N", MID[4], 8.0, u2, rot=90)
part("Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P2.50mm", "C4", "100n", 33.3, 8.0, {"1": "+5V", "2": "GND"}, rot=90)
part("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "R4", "330", 33.0, 8.9, {"1": "LED_BUF", "2": "LED_DIN1"})
part("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "R5", "220", 36.6, 8.85, {"1": "MIDI_BUF", "2": "MIDI5"})
part("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "R6", "220", 36.6, 9.35, {"1": "+5V", "2": "MIDI4"})
part("Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Vertical", "J3", "MIDI 4 5 2", MID[4], 9.55,
     {"1": "MIDI4", "2": "MIDI5", "3": "GND"}, rot=90)

# ---- copper pours: GND on the bottom, +5V on the top (off until routing; they hide the parts) ----
POURS = False
for layer, n in [] if not POURS else [(pcbnew.B_Cu, "GND"), (pcbnew.F_Cu, "+5V")]:
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net(n))
    o = z.Outline()
    o.NewOutline()
    for x, y in [(PCB_X0, PCB_Y0), (PCB_X1, PCB_Y0), (PCB_X1, PCB_Y1), (PCB_X0, PCB_Y1)]:
        p = mm(x, y)
        o.Append(p.x, p.y)
    z.SetMinThickness(pcbnew.FromMM(0.25))
    z.SetLocalClearance(pcbnew.FromMM(0.4))
    board.Add(z)
if POURS:
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())

# ---- no-trace strip along every edge (keeps routing 0.6 mm in from the outline) ----
E = 0.06  # cm
for x0, y0, x1, y1 in [(PCB_X0, PCB_Y0, PCB_X1, PCB_Y0 + E), (PCB_X0, PCB_Y1 - E, PCB_X1, PCB_Y1),
                       (PCB_X0, PCB_Y0, PCB_X0 + E, PCB_Y1), (PCB_X1 - E, PCB_Y0, PCB_X1, PCB_Y1)]:
    k = pcbnew.ZONE(board)
    k.SetIsRuleArea(True)
    k.SetDoNotAllowTracks(True); k.SetDoNotAllowVias(True)
    k.SetDoNotAllowPads(False); k.SetDoNotAllowFootprints(False); k.SetDoNotAllowZoneFills(False)
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu)
    k.SetLayerSet(ls)
    o = k.Outline(); o.NewOutline()
    for x, y in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
        q = mm(x, y); o.Append(q.x, q.y)
    board.Add(k)

# ---- net classes: power nets wide, signals 0.3 mm ----
ns = board.GetDesignSettings().m_NetSettings
ns.GetDefaultNetclass().SetTrackWidth(pcbnew.FromMM(0.3))
ns.GetDefaultNetclass().SetClearance(pcbnew.FromMM(0.25))
pwr = pcbnew.NETCLASS("Power")
pwr.SetTrackWidth(pcbnew.FromMM(1.0))
pwr.SetClearance(pcbnew.FromMM(0.3))
pwr.SetViaDiameter(pcbnew.FromMM(1.0))
pwr.SetViaDrill(pcbnew.FromMM(0.5))
ns.SetNetclass("Power", pwr)
for n in ["GND", "+5V", "+5V_IN", "SUN5V"]:
    ns.SetNetclassPatternAssignment(n, "Power")
ns.RecomputeEffectiveNetclasses()

out = os.path.join(HERE, "main-board.kicad_pcb")
board.Save(out)

# KiCad keeps the trace rules in the project file, and saving can reset it: write them every time
import json
NET_SETTINGS = {
    "classes": [
        {"name": "Default", "track_width": 0.3, "clearance": 0.25, "via_diameter": 0.6, "via_drill": 0.3,
         "priority": 2147483647},
        {"name": "Power", "track_width": 1.0, "clearance": 0.3, "via_diameter": 1.0, "via_drill": 0.5, "priority": 0},
    ],
    "meta": {"version": 5},
    "net_colors": {},
    "netclass_assignments": {},
    "netclass_patterns": [{"netclass": "Power", "pattern": n} for n in ["GND", "+5V", "+5V_IN", "SUN5V"]],
}
for stem in ["main-board", "main-board-routed"]:
    pro = os.path.join(HERE, stem + ".kicad_pro")
    d = json.load(open(pro)) if os.path.exists(pro) else {"meta": {"filename": stem + ".kicad_pro", "version": 3}}
    base = {c["name"]: c for c in d.get("net_settings", {}).get("classes", [])}
    for c in NET_SETTINGS["classes"]:
        merged = dict(base.get("Default", {}))
        merged.update(c)
        c.clear(); c.update(merged)
    d["net_settings"] = NET_SETTINGS
    json.dump(d, open(pro, "w"), indent=2)
print("saved", out, "footprints", len(board.GetFootprints()), "nets", len(nets))
