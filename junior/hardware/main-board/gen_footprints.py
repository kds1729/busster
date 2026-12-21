"""Writes the project footprint library BussterJr.pretty. Run before gen_board.py
(in its own process: KiCad's Python bindings break if a footprint is edited and loaded in one run).

  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 gen_footprints.py
"""
import os
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"

# ---- project footprint library: staggered PL9823 ----
# A real PL9823-F5: legs 0.5 mm square, 1.27 mm apart, order 1 DIN, 2 VDD (longest), 3 GND, 4 DOUT
# from the flat side. The pads are staggered (1 and 3 in one row, 2 and 4 in another 1.5 mm away)
# so they can be 1.3 mm with 0.8 mm holes; the legs bend slightly to fit.
IO = pcbnew.PCB_IO_KICAD_SEXPR()  # one file plugin for every footprint load/save
MYLIB = os.path.join(HERE, "BussterJr.pretty")
LED_FP = "LED_PL9823_5mm_Staggered"
STAGGER = 1.5  # mm between the two pad rows
os.makedirs(MYLIB, exist_ok=True)
_fp = IO.FootprintLoad(f"{LIB}/LED_THT.pretty", "LED_D5.0mm-4_RGB")
_fp.SetFPID(pcbnew.LIB_ID("BussterJr", LED_FP))
_fp.SetLibDescription("PL9823-F5 5 mm addressable RGB LED, legs 1.27 mm apart bent into two staggered rows")
for _p in _fp.Pads():
    k = int(_p.GetNumber()) - 1
    _p.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(k * 1.27), pcbnew.FromMM(STAGGER / 2 * (1 if k % 2 else -1))))
    _p.SetShape(pcbnew.F_Cu, pcbnew.PAD_SHAPE_RECTANGLE if k == 0 else pcbnew.PAD_SHAPE_CIRCLE)
    _p.SetSize(pcbnew.F_Cu, pcbnew.VECTOR2I(pcbnew.FromMM(1.3), pcbnew.FromMM(1.3)))
    _p.SetDrillSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.8), pcbnew.FromMM(0.8)))
# outline: the stock silkscreen clips the staggered pads; redraw it as one circle around the rim
for _g in list(_fp.GraphicalItems()):
    if _g.GetLayer() == pcbnew.F_SilkS:
        _fp.Remove(_g)
_c = pcbnew.PCB_SHAPE(_fp)
_c.SetShape(pcbnew.SHAPE_T_CIRCLE)
_c.SetLayer(pcbnew.F_SilkS)
_c.SetWidth(pcbnew.FromMM(0.12))
_c.SetCenter(pcbnew.VECTOR2I(pcbnew.FromMM(1.905), 0))
_c.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(1.905 + 3.3), 0))
_fp.Add(_c)
IO.FootprintSave(MYLIB, _fp)
print("saved", os.path.join(MYLIB, LED_FP + ".kicad_mod"))
