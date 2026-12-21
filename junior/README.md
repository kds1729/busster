# BUSSter Junior

A song-based patch selector for multi-effects processors.

Dial up a song and have a bank of eight footswitches loaded with the patches
that song needs, so stepping through the sounds in a song is one button press
each. Configuration happens on a laptop and is uploaded to a floor unit that
only plays it back.

## Layout

```
junior/
├── devices/     one directory per supported effects processor
├── docs/        the profiles file format, the enclosure spec and cut file
├── firmware/    the floor unit's CircuitPython program
├── hardware/    the floor unit's circuit board (KiCad)
├── midi/        MIDI transport shared by all devices
├── simulator/   the floor-unit simulator
└── tests/       tests
```

The first device, and the current proof of concept, is the BOSS GT-1000 /
GT-1000CORE under [devices/boss_gt-1000/](devices/boss_gt-1000/).

The file the laptop exports and the floor unit plays back is specified in
[docs/profiles-format.md](docs/profiles-format.md). The floor unit's enclosure,
switch layout and display are specified in [docs/enclosure.md](docs/enclosure.md).

## Status

**Laptop side: done** for the first floor-unit release. The GT-1000 app
configures songs, reads patch names from the unit, refreshes them on demand,
and exports `profiles.jsonl`. It also has a simulator page that stands in for
the hardware.

![The metal top and everything mounted on it, exploded](docs/images/exploded.svg)

**Floor unit: designed, not built.** It is a flat box, 22 x 9 inches. One
aluminium sheet with a single bend forms the top and the back wall; the body it
sits on is left to the builder. It has ten footswitches (eight patches in a straight
row plus song up/down), one RGB LED in a metal bezel per patch switch, a
5 inch 800x480 colour display on an ESP32-S3 board (Sunton ESP32-8048S050C)
running CircuitPython, and power, USB and 5-pin MIDI OUT jacks and a microSD
card slot on the back. In the rare case of a song with more than eight patches,
switch 8 pages through them seven at a time instead (red LED).

`profiles.jsonl` lives on the microSD card, so uploading a new configuration is
exporting it onto the card in the laptop and putting the card back; USB is only
for updating the firmware. The firmware reads that file and sends the MIDI bytes
it contains; it knows nothing about any particular effects processor. It is in
[firmware/](firmware/) and has been tested on a breadboard.

The metal top and everything mounted on it are specified in
[docs/enclosure.md](docs/enclosure.md), and its cut file is
[cut-top-sheet.dxf](docs/enclosure/dxf/cut-top-sheet.dxf). One circuit
board ([hardware/main-board/](hardware/main-board/)) holds all the electronics
except the display. It hangs under the top, so
the top lifts off with everything on it.

The shared `midi/`, `simulator/` and `tests/` directories are placeholders
until a second device makes extracting the common parts worthwhile.
