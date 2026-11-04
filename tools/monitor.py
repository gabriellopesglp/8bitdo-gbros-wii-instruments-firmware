#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Gabriel Lopes
"""Monitor do 8BitDo GBros em QUALQUER modo (Switch/ProCtrl ou Xbox/XInput).

Mostra os reports HID ao vivo (cru + decodificado) para validar o patch da
guitarra/bateria no macOS sem precisar do Switch.

Uso:
  python3 monitor.py --list              # lista todos os HID (VID:PID, uso)
  python3 monitor.py                     # monitora 60s o GBros (auto-detect)
  python3 monitor.py 90                  # monitora 90s
  python3 monitor.py 90 0x2dc8:0x3106    # forca um VID:PID especifico
"""
import struct
import sys
import time

import hid

# VIDs que costumam aparecer no GBros/clones (Pro Controller, XInput, boot)
KNOWN_VIDS = {0x2DC8, 0x057E, 0x0483, 0x045E, 0x0F0D}

# report 0x30 (Pro Controller)
BTN3 = ["Y", "X", "B", "A", "SR", "SL", "R", "ZR"]
BTN4 = ["Minus", "Plus", "RStick", "LStick", "Home", "Capture", "", ""]
BTN5 = ["Down", "Up", "Right", "Left", "SR", "SL", "L", "ZL"]

# report XInput (Xbox 360): 16 bits de botoes
BTN16 = [
    (0x0001, "D-Up"), (0x0002, "D-Down"), (0x0004, "D-Left"),
    (0x0008, "D-Right"), (0x0010, "Start"), (0x0020, "Back"),
    (0x0040, "LStick"), (0x0080, "RStick"), (0x0100, "LB"),
    (0x0200, "RB"), (0x0400, "Guide"), (0x1000, "A"),
    (0x2000, "B"), (0x4000, "X"), (0x8000, "Y"),
]


def list_devices():
    print(f"{'VID:PID':>12}  {'if':>3}  {'usage':>11}  prod / path")
    for d in hid.enumerate():
        vid, pid = d["vendor_id"], d["product_id"]
        up, u = d.get("usage_page", 0), d.get("usage", 0)
        prod = d.get("product_string") or ""
        mark = "*" if vid in KNOWN_VIDS else " "
        print(f"{mark}{vid:#06x}:{pid:#06x}  {d.get('interface_number', -1):>3}  "
              f"{up:#06x}/{u:#06x}  {prod}  {d['path']!r}")


def decode_procon(r):
    b3, b4, b5 = r[3], r[4], r[5]
    out = [n for i, n in enumerate(BTN3) if n and (b3 >> i) & 1]
    out += [n for i, n in enumerate(BTN4) if n and (b4 >> i) & 1]
    out += [n for i, n in enumerate(BTN5) if n and (b5 >> i) & 1]
    lx = r[6] | ((r[7] & 0x0F) << 8)
    ly = (r[7] >> 4) | (r[8] << 4)
    rx = r[9] | ((r[10] & 0x0F) << 8)
    ry = (r[10] >> 4) | (r[11] << 4)
    return out, lx, ly, rx, ry


def decode_xinput(r):
    b = r[2] | (r[3] << 8)
    out = [n for m, n in BTN16 if b & m]
    lx, ly, rx, ry = struct.unpack_from("<hhhh", r, 6)
    lt = r[4] if len(r) > 4 else 0
    rt = r[5] if len(r) > 5 else 0
    return out, lx, ly, rx, ry, lt, rt


def decode(r):
    if r and r[0] == 0x30 and len(r) >= 12:
        out, lx, ly, rx, ry = decode_procon(r)
        return f"ProCtrl  btns=[{' '.join(out) or '-':<34}] L=({lx},{ly}) R=({rx},{ry})"
    # XInput 360: aceita com ou sem o byte 0x00 inicial (report id)
    if len(r) >= 15 and r[1] == 0x14:
        base = r
    elif len(r) >= 14 and r[0] == 0x14:
        base = b"\x00" + r
    else:
        base = None
    if base is not None:
        out, lx, ly, rx, ry, lt, rt = decode_xinput(base)
        return (f"XInput   btns=[{' '.join(out) or '-':<34}] L=({lx},{ly}) "
                f"R=({rx},{ry}) LT={lt} RT={rt}")
    return "(formato nao reconhecido - veja o hex cru)"


def main():
    args = sys.argv[1:]
    if "--list" in args:
        list_devices()
        return

    dur = 60.0
    want = None
    for a in args:
        if a.startswith("0x") and ":" in a:
            v, p = a.split(":")
            want = (int(v, 16), int(p, 16))
        else:
            try:
                dur = float(a)
            except ValueError:
                pass

    infos = hid.enumerate()
    cands = [d for d in infos if want and (d["vendor_id"], d["product_id"]) == want]
    if not cands and want is None:
        cands = [d for d in infos if d["vendor_id"] in KNOWN_VIDS]
    if not cands:
        print("!! GBros nao encontrado. Rode: python3 monitor.py --list")
        sys.exit(1)

    pick = cands[0]
    for d in cands:
        if d.get("usage_page") == 0x0001 and d.get("usage") == 0x0005:
            pick = d
            break
    print(f"abrindo {pick['vendor_id']:#06x}:{pick['product_id']:#06x} "
          f"{pick.get('product_string')!r} if={pick.get('interface_number')}")

    h = hid.device()
    try:
        h.open_path(pick["path"])
    except Exception as e:
        print(f"!! falha ao abrir: {e}")
        sys.exit(1)
    h.set_nonblocking(0)
    print(f"monitorando {dur:.0f}s - aperte trastes/strum/botoes (Ctrl+C sai)\n")

    t0 = time.time()
    last = None
    n = 0
    while time.time() - t0 < dur:
        r = h.read(64, timeout_ms=200)
        if not r:
            continue
        r = bytes(x & 0xFF for x in r)
        n += 1
        if r == last:
            continue
        last = r
        hexs = " ".join(f"{b:02x}" for b in r)
        print(f"[{time.time()-t0:5.1f}s] {decode(r)}")
        print(f"          hex: {hexs}")
    h.close()
    print(f"\nfim. ({n} reports recebidos)")


if __name__ == "__main__":
    main()
