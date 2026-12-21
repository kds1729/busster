# Floor-unit firmware

`floor_unit.py` is the whole program for the floor unit. It runs on
CircuitPython on the Sunton ESP32-8048S050C, reads `profiles.jsonl`
([format](../docs/profiles-format.md)) and sends the MIDI bytes written there.
It knows nothing about any particular effects processor.

| File | What it is |
|---|---|
| `floor_unit.py` | The firmware; goes on the board as `/code.py` |
| `board.py` | Copies files to and from the board over its USB cable (macOS) |
| `test-profiles.jsonl` | Three small test songs for a GT-1000CORE; the third has pages |

## Installing

The board's USB port is a serial link, so no `CIRCUITPY` drive appears on the
computer. `board.py` copies files over that link.

1. Install the CircuitPython build for this board from
   [circuitpython.org](https://circuitpython.org/downloads).
2. Get the `adafruit_display_text` library from the matching
   [library bundle](https://circuitpython.org/libraries) and copy each file in
   its folder to `/lib/adafruit_display_text/`:

   ```bash
   uv run --with pyserial python board.py mkdir /lib
   uv run --with pyserial python board.py mkdir /lib/adafruit_display_text
   uv run --with pyserial python board.py put label.mpy /lib/adafruit_display_text/label.mpy
   ```

3. Copy the firmware:

   ```bash
   uv run --with pyserial python board.py put floor_unit.py /code.py
   ```

4. Put `profiles.jsonl` on the microSD card. Without a card the firmware reads
   `/profiles.jsonl` from the board itself, which is handy for a first test:

   ```bash
   uv run --with pyserial python board.py put test-profiles.jsonl /profiles.jsonl
   ```

## LED colours

PL9823 LEDs take their colour as red, green, blue; WS2812B LEDs take green,
red, blue. If red and green are swapped, change `LED_ORDER`.

## What has been tested

On a breadboard with a GT-1000CORE: the switches, the display, MIDI OUT, song
selection and paging, reading the profiles from the board's own memory, and the
LED logic with WS2812B LEDs. Not yet tested on hardware: the PL9823 colour
order, the microSD card, and the finished circuit board.
