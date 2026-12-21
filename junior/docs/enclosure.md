# Floor-unit enclosure

The floor unit is a flat box, 55.88 x 22.86 cm (22 x 9 in). The top and the
back wall are one aluminium sheet with a single 90 degree bend. It carries
everything electrical: the ten footswitches, their LEDs, the display, the
jacks and the circuit board. Take out the screws and the top lifts off with
all the electronics on it; nothing has to be unplugged.

This document covers the metal top and what is mounted on it. The body that
the top sits on is left to the builder: what it is made of, how it is put
together and how it is made to fit. See [Fitting a body](#fitting-a-body) for
the sizes it has to fit.

![Exploded view of the floor unit](images/exploded.svg)

All sizes are in centimetres unless marked mm. Positions are hole centres,
seen from above: x from the left edge, y from the front edge.

The cut file is [enclosure/dxf/cut-top-sheet.dxf](enclosure/dxf/cut-top-sheet.dxf),
in millimetres. The other files there, and
[enclosure/enclosure.html](enclosure/enclosure.html) with its two generator
scripts, belong to the earlier sloped design (see [History](#history)).

## Top sheet

![Every hole in the top panel and back wall, with sizes and positions](images/top-panel.svg)

5052 H32 aluminium, 1.6 mm (0.063") thick. The top is 55.88 x 22.86 and the
back wall is 4.75 high on the outside; the flat pattern is 55.88 x 27.37.

Laser cut flat with every hole in it, then bent once, with the
back wall folding down. Nothing in the metal is drilled by hand. The bend
position in the cut file allows for SendCutSend's bend deduction for this
material and thickness (0.096"); another shop's figure will differ. The
surface is bare aluminium sanded matte, with no paint or anodising, so it
conducts and scuffs can be rubbed out.

## Fitting a body

The top sheet has 17 holes, 3.2 mm across for M3 screws, to hold it to the
body: 13 in the top and 4 in the back wall.

| Screws | x | y |
|---|---|---|
| Along the front edge (5) | 1.2, 14.21, 27.94, 41.67, 54.68 | 1.2 |
| Along the sides (4) | 1.2, 54.68 | 11.5, 21.6 |
| Beside the song switches (4) | 4.63, 10.03, 45.85, 51.25 | 14.2 |
| Back wall (4) | 1.2, 19.3, 36.6, 54.68 | 2.4 below the top |

The body also has to fit these sizes:

- **Footprint:** 55.88 wide and 22.86 front to back, the size of the top. The
  body's walls end 22.7 from the front edge, against the inside of the back
  wall, with 3 mm cut off their top back corner to clear the bend.
- **Inside height:** at least 4.6 from the floor to the underside of the top,
  if the floor runs under the back wall. The wall hangs 4.59 below the
  underside, so a lower body would leave the top standing on it.
- **Walls:** the outer 3.25 along the front and 2.885 along each side have no
  parts in them. Leave about 0.5 of that for wires.
- **Supports:** the screws beside the song switches, and the middle two in the
  back wall, are away from the edges and need something to screw into.

![Sizes for designing a body, with every part under the top](images/fit.svg)

## Top panel

| Item | x | y | Hole |
|---|---|---|---|
| Patch switches 1 to 8 | 3.9 to 51.98, 6.87 apart | 3.9 | 12.2 mm |
| LEDs 1 to 8 | same as the switches | 8.0 | 8.2 mm |
| Song down, song up | 7.34, 48.55 | 14.2 | 12.2 mm |
| Display window | 22.44 to 33.44 | 13.0 to 19.7 | 11.0 x 6.7 |
| Display screws (4) | 21.44, 34.44 | 12.3, 20.0 | 3.2 mm |
| Circuit board screws, front (4) | 7.34, 21.08, 34.81, 48.55 | 6.45 | 3.2 mm |
| Circuit board screws, back (4) | 3.55, 14.21, 41.68, 52.33 | 9.55 | 3.2 mm |

**Footswitches.** Soft-touch momentary switches with a 12 mm thread. The patch
switches are in one straight row, lying left to right; the song switches lie
front to back beside the display, out of stomping range. At least 5 mm is kept
between the switch bodies and the other parts for lugs and wires.

**LEDs.** One 5 mm addressable RGB LED (PL9823-F5) behind each patch switch,
in a metal M8 threaded bezel that protects it from boots. Blue marks an
assigned switch, green the active one, and switch 8 is red when it is a page
switch. The song switches have no LEDs; the display shows the song.

**Display.** The screen is centred left to right. The module hangs from four
M3 x 8 mm standoffs, with a 12.0 x 8.0 clear window sheet between its glass
and the panel. The sheet is 1 to 2 mm thick: 1.6 mm (1/16 in) polycarbonate
will not crack underfoot, and acrylic or PET also fit. A small square of thin
double-sided tape at each corner, outside the window, holds it to the panel
while the display goes on; use office tape about 0.1 mm thick, not foam tape.
The standoffs take M3 x 5 mm screws: two 6 mm screws would meet inside an 8 mm
standoff.

**Spills.** The bend leaves no seam at the back edge. The window sheet covers
the window, and each footswitch has a nitrile O-ring, 16 x 2 mm (12 mm inside),
over its thread between the switch and the panel.

## Back wall

Every jack is centred 2.4 below the top. x is from the left as seen from the
front, so the order is reversed when you look at the back.

| Jack | x | Hole |
|---|---|---|
| DC power, 5.5 x 2.1 mm barrel, 5 V centre positive | 15.0 | 11.2 mm |
| USB-C, panel-mount extension | 25.5 | 12.8 x 7.0 mm slot, two 3.2 mm screw holes 16.8 mm apart |
| microSD, panel-mount extender (Adafruit 6070) | 30.5 | 20.6 mm with one flat, 19.3 mm across |
| MIDI OUT, 5-pin DIN, flange mount | 41.0 | 15.2 mm, two 3.2 mm screw holes 22.6 mm apart |

The USB-C screw holes are joined to the slot by 2 mm channels, because only
0.4 mm of metal would be left between them. The flat of the microSD hole is
on the left when you look at the back of the box.

The USB-C and microSD extensions run to the display board's own sockets, which
are close behind them. The microSD card holds `profiles.jsonl`, so the songs
are refreshed without opening the unit. USB-C is only for loading CircuitPython
and the firmware; it does not power the unit.

## Display and controller

A 5 inch 800x480 IPS panel on an integrated ESP32-S3 board, the **Sunton
ESP32-8048S050C** (capacitive touch version), which has an official
CircuitPython build. The visible screen is 10.8 x 6.48. The board is 13.7 x
8.4 with M3 holes on a 13.0 x 7.7 pattern, measured on the real part; the spec
sheet's 12.1 x 7.6 is wrong. The picture sits about 2.3 mm above the middle of
the board, so the board is mounted 2 mm forward of the window's centre.

The board has almost no spare pins, which is enough: the ten switches go on an
I2C port expander, and one pin each drives the LEDs and MIDI OUT.

The panel size was settled by comparison: a 0.96" OLED is far too small to
read from standing height; a 4.58" 960x320 bar display was too short for more
than one line; a 7" 800x480 crowded the switches. A TN panel is not
acceptable: the unit is viewed from standing height at a steep angle and TN
washes out.

## Circuit board

One two-layer board, 49.63 x 4.0, holds everything except the display module.
It hangs under the top on eight M3 x 10 mm standoffs, from (3.125, 6.0) to
(52.755, 10.0), between the patch switches and the display. Every part is
through-hole, for hand soldering. The LEDs solder straight into it and every
wire from the switches, jacks and display lands on it. The KiCad files and parts
list are in [../hardware/main-board/](../hardware/main-board/).

- **Switches:** an MCP23017 port expander on I2C, running on 3.3 V from the
  display board. Each switch closes to ground.
- **LEDs and MIDI OUT:** a 74AHCT125 raises both 3.3 V signals to 5 V. MIDI OUT
  uses the usual two 220 ohm resistors.
- **Power:** a 5 V, 2 to 3 A centre-positive adapter. A resettable fuse, a
  reverse-polarity diode and an over-voltage crowbar protect the unit if a
  9 V pedal adapter is plugged in by mistake. A diode keeps the adapter's 5 V
  and the USB 5 V apart.

The LEDs are soldered last: screw the board to the panel, fit the bezels, push
each LED into its bezel through the board, then solder it. Each LED then sits
where its bezel puts it.

**Grounding.** The sheet is signal ground, joined to the board at one standoff,
the front one at x 21.08, whose hole is plated and tied to ground. An
internal-tooth star washer there bites through the oxide that aluminium grows
within minutes of sanding. The metal DC jack is also at ground, because the
supply is centre positive.

## Fasteners

All screws are M3 hex socket button heads, so one 2 mm key fits everything.

| Where | Screws | With |
|---|---|---|
| Display | 8 x 5 mm | 4 standoffs, 8 mm, female-female |
| Main board | 16 x 6 mm | 8 standoffs, 10 mm, female-female; 1 internal-tooth star washer at the ground point |
| MIDI OUT socket | 2 x 8 mm | 2 nuts |
| USB-C extension | 2 x 6 mm, if its own don't take the same key | its threaded ears |
| Top and back wall to the body | 17 x 10 mm | whatever the body provides, such as threaded inserts; the screw reaches about 8.4 mm past the sheet |

## Cost

The top sheet, cut, bent and deburred, was $78.04 for one from SendCutSend in
December 2026, with free shipping.

## History

Earlier designs that were dropped:

- **A closed one-piece metal wrap, and a four-bend hood:** press-brake shops
  cannot form a box that closes in on itself, and the hood ran into the same
  limits.
- **A flat control panel with a separate back angle:** the seam between them
  would let liquid in, and the two parts needed a bonding wire.
- **A sloped one-bend chassis on wedge ribs,** 52 cm wide with the
  switches on an arc. The design was restarted as this flat box.
- **Copper instead of aluminium:** $451.55 against $72.95 for the sloped
  chassis.
