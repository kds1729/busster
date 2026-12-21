"""Auto-routes main-board.kicad_pcb with Freerouting and writes main-board-routed.kicad_pcb.

Run with KiCad's Python after gen_board.py:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 route.py
"""
import glob
import os
import subprocess
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
JAR = os.path.join(HERE, "..", "tools", "freerouting-2.6.0.jar")
JAVA = sorted(glob.glob("/Library/Java/JavaVirtualMachines/temurin-*.jdk"))[-1] + "/Contents/Home/bin/java"
SRC = os.path.join(HERE, "main-board.kicad_pcb")
DSN = os.path.join(HERE, "main-board.dsn")
SES = os.path.join(HERE, "main-board.ses")
OUT = os.path.join(HERE, "main-board-routed.kicad_pcb")

board = pcbnew.LoadBoard(SRC)
# Freerouting lands a few tracks just inside the clearance; route with 0.05 mm extra so DRC stays clean
ns = board.GetDesignSettings().m_NetSettings
for nc in [ns.GetDefaultNetclass(), ns.GetNetClassByName("Power")]:
    nc.SetClearance(nc.GetClearance() + pcbnew.FromMM(0.05))
assert pcbnew.ExportSpecctraDSN(board, DSN), "DSN export failed"
subprocess.run([JAVA, "-jar", JAR, "-de", DSN, "-do", SES, "-mp", "30", "--gui.enabled=false"], check=True)
assert pcbnew.ImportSpecctraSES(board, SES), "SES import failed"
for nc in [ns.GetDefaultNetclass(), ns.GetNetClassByName("Power")]:
    nc.SetClearance(nc.GetClearance() - pcbnew.FromMM(0.05))
# Freerouting necks a few GND tracks down to 0.15 mm where they meet a pad; widen them to the 0.2 mm board minimum
for t in board.GetTracks():
    if t.GetClass() == "PCB_TRACK" and t.GetWidth() < pcbnew.FromMM(0.2):
        t.SetWidth(pcbnew.FromMM(0.2))
board.Save(OUT)
print("saved", OUT, "tracks", len(board.GetTracks()))
