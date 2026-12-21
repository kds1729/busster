"""Shared helpers for gen_sch.py and gen_sch_wired.py: a tiny s-expression
reader/writer, KiCad symbol-library loading (with 'extends' merged), pin
positions, the PL9823 symbol, and which library symbol each board part uses."""
import copy
import os
import re
HERE = os.path.dirname(os.path.abspath(__file__))
SYMDIR = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols"
PROJECT = "main-board"
G = 2.54


# ---------------- tiny s-expression reader / writer ----------------
class Q(str):
    """A quoted string atom."""


def parse(text):
    tok = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+')
    stack, cur = [], []
    for m in tok.finditer(text):
        t = m.group(0)
        if t == "(":
            stack.append(cur); cur = []
        elif t == ")":
            done = cur; cur = stack.pop(); cur.append(done)
        elif t.startswith('"'):
            cur.append(Q(t[1:-1].replace('\\"', '"').replace("\\\\", "\\")))
        else:
            cur.append(t)
    return cur[0]


def dump(x, ind=0):
    if isinstance(x, list):
        if not x:
            return "()"
        simple = all(not isinstance(e, list) for e in x)
        if simple:
            return "(" + " ".join(dump(e) for e in x) + ")"
        pad = "\t" * (ind + 1)
        return "(" + dump(x[0]) + "".join("\n" + pad + dump(e, ind + 1) for e in x[1:]) + "\n" + "\t" * ind + ")"
    if isinstance(x, Q):
        return '"' + x.replace("\\", "\\\\").replace('"', '\\"') + '"'
    if isinstance(x, float):
        return f"{x:.4f}".rstrip("0").rstrip(".")
    return str(x)


def find(node, key):
    return [e for e in node if isinstance(e, list) and e and e[0] == key]


def first(node, key):
    r = find(node, key)
    return r[0] if r else None


_libs = {}


def lib(name):
    if name not in _libs:
        _libs[name] = {s[1]: s for s in find(parse(open(f"{SYMDIR}/{name}.kicad_sym").read()), "symbol")}
    return _libs[name]


def flat_symbol(libname, name):
    """Library symbol with any 'extends' chain merged in, renamed 'lib:name' for lib_symbols."""
    s = copy.deepcopy(lib(libname)[name])
    ext = first(s, "extends")
    if ext:
        parent = flat_symbol(libname, ext[1])
        pname = parent[1].split(":", 1)[1]
        body = [e for e in parent[2:] if not (isinstance(e, list) and e[0] == "property")]
        for e in body:
            if isinstance(e, list) and e[0] == "symbol":
                e[1] = Q(e[1].replace(pname, name, 1))
        props = find(s, "property")
        keep = [e for e in s[2:] if isinstance(e, list) and e[0] not in ("extends", "property", "symbol")]
        s = ["symbol", Q(name)] + keep + props + body
    s[1] = Q(f"{libname}:{name}")
    return s


def pins_of(sym, unit):
    """[(number, x, y, angle)] for one unit (unit-0 pins are shared by every unit)."""
    base = sym[1].split(":", 1)[1]
    out = []
    for sub in find(sym, "symbol"):
        m = re.match(re.escape(base) + r"_(\d+)_(\d+)$", sub[1])
        if not m or int(m.group(1)) not in (0, unit) or m.group(2) not in ("0", "1"):
            continue
        for p in find(sub, "pin"):
            at = first(p, "at")
            num = first(p, "number")[1]
            out.append((str(num), float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0))
    return out


def units_of(sym):
    base = sym[1].split(":", 1)[1]
    us = set()
    for sub in find(sym, "symbol"):
        m = re.match(re.escape(base) + r"_(\d+)_\d+$", sub[1])
        if m and int(m.group(1)) > 0:
            us.add(int(m.group(1)))
    return sorted(us) or [1]


def pl9823():
    """PL9823-F5 from the WS2812B symbol, renumbered to the board footprint: 1 DIN, 2 VDD, 3 GND, 4 DOUT."""
    s = flat_symbol("LED", "WS2812B")
    s[1] = Q("BussterJr:PL9823-F5")
    renum = {"DIN": "1", "VDD": "2", "VSS": "3", "DOUT": "4"}
    for sub in find(s, "symbol"):
        sub[1] = Q(sub[1].replace("WS2812B", "PL9823-F5", 1))
        for p in find(sub, "pin"):
            first(p, "number")[1] = Q(renum[first(p, "name")[1]])
    for p in find(s, "property"):
        if p[1] == "Value":
            p[2] = Q("PL9823-F5")
        if p[1] == "Description":
            p[2] = Q("5 mm through-hole addressable RGB LED (pins: 1 DIN, 2 VDD, 3 GND, 4 DOUT)")
        if p[1] in ("Footprint", "Datasheet"):
            p[2] = Q("")
    return s


# ---------------- what each board part becomes ----------------
def lib_for(ref, value):
    if ref.startswith("LED"):
        return "BussterJr:PL9823-F5"
    if ref == "C2":
        return "Device:C_Polarized"
    if ref == "F1":
        return "Device:Polyfuse"
    if ref == "Q1":
        return "Device:Q_SCR_KAG"
    if ref == "D3":
        return "Device:D_Zener"
    if ref.startswith("C"):
        return "Device:C"
    if ref.startswith("R"):
        return "Device:R"
    if ref.startswith("D"):
        return "Device:D_Schottky"
    if ref == "U1":
        return "Interface_Expansion:MCP23017x-x-SP"
    if ref == "U2":
        return "74xx:74AHCT125"
    if ref == "J2":
        return "Connector_Generic:Conn_01x08"
    if ref == "J3":
        return "Connector_Generic:Conn_01x03"
    if ref.startswith("SW") or ref == "J4":
        return "Connector_Generic:Conn_01x02"
    if ref.startswith("H"):
        return "Mechanical:MountingHole_Pad" if value.endswith("GND") else "Mechanical:MountingHole"
    raise KeyError(ref)


