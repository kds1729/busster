"""Manage files on the Sunton board over the USB serial cable (no Wi-Fi needed).

    uv run --with pyserial python board.py ls
    uv run --with pyserial python board.py put LOCAL [REMOTE]   # REMOTE defaults to /<name>
    uv run --with pyserial python board.py cat REMOTE
    uv run --with pyserial python board.py rm REMOTE
    uv run --with pyserial python board.py mkdir REMOTE
    uv run --with pyserial python board.py reset                # restart and run code.py

Opening the port restarts the board; the tool interrupts it, works in the raw REPL,
then restarts it so code.py runs.
"""
import glob
import os
import sys
import time

import serial


def open_board():
    ports = glob.glob("/dev/cu.usbserial-*") + glob.glob("/dev/cu.wchusbserial*")
    if not ports:
        sys.exit("Board not found. Is the USB cable plugged in?")
    s = serial.Serial()
    s.port, s.baudrate, s.timeout = ports[0], 115200, 0.3
    s.dtr = s.rts = False
    s.open()
    return s


def until(s, token, seconds):
    got = b""
    end = time.time() + seconds
    while time.time() < end and token not in got:
        got += s.read(256)
    return got


def enter_raw(s):
    got = b""
    end = time.time() + 30
    while time.time() < end and b">>> " not in got:
        s.write(b"\r\x03")
        got += until(s, b">>> ", 1)
    if b">>> " not in got:
        sys.exit("The board did not reach its prompt. Unplug it, plug it back in, and try again.")
    s.write(b"\x01")
    until(s, b"raw REPL", 5)
    until(s, b">", 2)


def run(s, code, seconds=10):
    s.write(code.encode() + b"\x04")
    out = until(s, b"\x04>", seconds)
    if not out.startswith(b"OK"):
        sys.exit("Board did not accept the command:\n" + out.decode(errors="replace"))
    body, _, rest = out[2:].partition(b"\x04")
    err = rest.partition(b"\x04")[0]
    if err.strip():
        sys.exit("Board error:\n" + err.decode(errors="replace"))
    return body.decode(errors="replace")


def leave(s):
    s.write(b"\x02")            # normal REPL
    time.sleep(0.2)
    s.write(b"\x04")            # soft reboot, runs code.py
    time.sleep(0.5)
    s.close()


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    cmd, args = sys.argv[1], sys.argv[2:]
    s = open_board()
    enter_raw(s)
    if cmd == "ls":
        print(run(s, "import os\nfor n in sorted(os.listdir('/')):\n print(n)"), end="")
    elif cmd == "cat":
        print(run(s, f"print(open({args[0]!r}).read())"), end="")
    elif cmd == "rm":
        run(s, f"import os\nos.remove({args[0]!r})")
        print("removed", args[0])
    elif cmd == "mkdir":
        run(s, f"import os\ntry:\n os.mkdir({args[0]!r})\nexcept OSError:\n pass")
        print("folder", args[0])
    elif cmd == "put":
        local = args[0]
        remote = args[1] if len(args) > 1 else "/" + os.path.basename(local)
        data = open(local, "rb").read()
        run(s, f"f = open({remote!r}, 'wb')")
        for i in range(0, len(data), 256):
            run(s, f"f.write({data[i:i + 256]!r})")
        run(s, "f.close()")
        print(f"copied {local} -> {remote} ({len(data)} bytes)")
    elif cmd != "reset":
        sys.exit(__doc__)
    leave(s)


if __name__ == "__main__":
    main()
