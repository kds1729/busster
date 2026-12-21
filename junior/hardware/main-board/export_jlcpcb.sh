#!/bin/bash
# Makes main-board-jlcpcb.zip (Gerbers + drill files) from main-board-routed.kicad_pcb, for upload to JLCPCB.
set -e
cd "$(dirname "$0")"
CLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
PCB=main-board-routed.kicad_pcb
mkdir -p jlcpcb
rm -f jlcpcb/main-board-* main-board-jlcpcb.zip
$CLI pcb export gerbers --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts --subtract-soldermask -o jlcpcb/ $PCB
$CLI pcb export drill --format excellon --excellon-units mm --excellon-separate-th -o jlcpcb/ $PCB
zip -j main-board-jlcpcb.zip jlcpcb/main-board-*
