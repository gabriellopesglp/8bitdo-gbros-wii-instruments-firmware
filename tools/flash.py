#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-2.1-or-later
# Port para HID do protocolo eBitDo do fwupd (LGPL-2.1-or-later),
# Copyright 2016 Richard Hughes <richard@hughsie.com> e colaboradores.
"""
Flasher 8BitDo bootloader (protocolo eBitDo) via hidapi.
Baseado em fu-ebitdo-device.c do fwupd. Portado para HID porque no macOS a
interface do bootloader e HID (classe 0x03) e o libusb nao consegue reivindica-la.

Uso:
  python3 flash.py                          # probe: le versao + serial
  python3 flash.py --flash FILE.dat         # grava o firmware
  python3 flash.py --restore                # regrava o .dat oficial v2.28
"""
import argparse
import os
import struct
import sys
import time

import hid

VID, PID = 0x2DC8, 0x5750
EP_SIZE = 64
PKT_HDR_SIZE = 8

PKT_TYPE_USER_CMD = 0x00

CMD_FW_UPDATE_DATA = 0x00
CMD_FW_UPDATE_HEADER = 0x01
CMD_FW_UPDATE_OK = 0x02
CMD_FW_GET_VERSION = 0x04
CMD_FW_SET_ENCODE_ID = 0x06
CMD_ACK = 0x14
CMD_VERIFICATION_ID = 0x19

SUBTYPE_UPDATE_FIRMWARE_DATA = 0x16
GET_VERIFICATION_ID = 0x1A

_HERE = os.path.dirname(os.path.abspath(__file__))
RESTORE_FILE = os.path.normpath(os.path.join(_HERE, "..", "firmware", "gbros_2.28_original.dat"))

APP_KEY_INDEX = [
    0x186976E5, 0xCAC67ACD, 0x38F27FEE, 0x0A4948F1,
    0xB75B7753, 0x1F8FFA5C, 0xBFF8CF43, 0xC4936167,
    0x92BD03F0, 0x5573C6ED, 0x57D8845B, 0x827197AC,
    0xB91901C9, 0x3917EDFE, 0xBCD6344F, 0xCF9E23B5,
]


def build_pkt(type_, subtype, cmd, payload=b""):
    buf = bytearray(EP_SIZE)
    buf[1] = type_
    buf[2] = subtype
    if len(payload) > 0:
        cmd_len = len(payload) + 3
        payload_len = len(payload)
        pkt_len = len(payload) + 7
    else:
        cmd_len = 1
        payload_len = 0
        pkt_len = 5
    buf[3:5] = cmd_len.to_bytes(2, "little")
    buf[5] = cmd
    buf[6:8] = payload_len.to_bytes(2, "little")
    if payload:
        buf[PKT_HDR_SIZE:PKT_HDR_SIZE + len(payload)] = payload
    buf[0] = pkt_len
    return bytes(buf)


def parse_pkt(pkt):
    payload_len = int.from_bytes(pkt[6:8], "little")
    return dict(pkt_len=pkt[0], type=pkt[1], subtype=pkt[2],
                cmd_len=int.from_bytes(pkt[3:5], "little"), cmd=pkt[5],
                payload_len=payload_len, payload=bytes(pkt[PKT_HDR_SIZE:PKT_HDR_SIZE + payload_len]))


class Ebitdo:
    def __init__(self):
        infos = hid.enumerate(VID, PID)
        if not infos:
            raise RuntimeError("bootloader 2dc8:5750 nao encontrado")
        self.h = hid.device()
        self.h.open_path(infos[0]["path"])
        self.h.set_nonblocking(1)

    def send(self, subtype, cmd, payload=b""):
        self.h.write(build_pkt(PKT_TYPE_USER_CMD, subtype, cmd, payload))

    def recv(self, timeout_ms=3000):
        deadline = time.time() + timeout_ms / 1000.0
        while time.time() < deadline:
            d = self.h.read(EP_SIZE)
            if d:
                return bytes(d)
            time.sleep(0.005)
        raise TimeoutError("sem resposta do dispositivo")

    def send_recv(self, subtype, cmd, payload=b"", timeout_ms=3000):
        self.send(subtype, cmd, payload)
        return self.recv(timeout_ms)

    def get_fw_version(self):
        d = parse_pkt(self.send_recv(SUBTYPE_UPDATE_FIRMWARE_DATA, CMD_FW_GET_VERSION))
        if not (d["type"] == PKT_TYPE_USER_CMD
                and d["subtype"] == SUBTYPE_UPDATE_FIRMWARE_DATA
                and d["cmd"] == CMD_FW_GET_VERSION):
            raise RuntimeError(f"resposta inesperada get-version: {d}")
        return struct.unpack("<I", d["payload"][:4])[0]

    def get_serial(self, out_len=36):
        # subtype = GET_VERIFICATION_ID (0x1a), cmd = 0x00
        pkt = self.send_recv(GET_VERIFICATION_ID, 0x00)
        d = parse_pkt(pkt)
        if not (d["type"] == PKT_TYPE_USER_CMD and d["subtype"] == CMD_VERIFICATION_ID):
            raise RuntimeError(f"resposta inesperada verification-id: {d}")
        if d["cmd_len"] != out_len:
            raise RuntimeError(f"cmd_len {d['cmd_len']} != {out_len}")
        raw = pkt[5:5 + out_len]
        return list(struct.unpack("<9I", raw[:36]))


def expect_ack(pkt, where):
    d = parse_pkt(pkt)
    if not (d["type"] == PKT_TYPE_USER_CMD
            and d["subtype"] == SUBTYPE_UPDATE_FIRMWARE_DATA
            and d["payload_len"] == 0
            and d["cmd"] == CMD_ACK):
        raise RuntimeError(f"falha em {where}: {d}")
    return d


def flash(dat_path):
    if not os.path.exists(dat_path):
        print(f"ERRO: arquivo nao existe: {dat_path}")
        return 1
    data = open(dat_path, "rb").read()
    header = data[:28]
    payload = data[28:]
    version, addr, plen, pid = struct.unpack("<IIII", header[:16])
    print(f".dat  : {dat_path} ({len(data)}B)")
    print(f"  version={version}  addr=0x{addr:08x}  payload_len={plen}  pid={pid}")
    print(f"  header=28B  payload={len(payload)}B")
    if len(payload) != plen:
        print("AVISO: tamanho do payload difere do header!")

    e = Ebitdo()
    cur = e.get_fw_version()
    print(f"  versao atual no dispositivo: {cur}")
    serial = e.get_serial()
    print(f"  serial: {[hex(x) for x in serial]}")

    # 1) header
    expect_ack(e.send_recv(SUBTYPE_UPDATE_FIRMWARE_DATA, CMD_FW_UPDATE_HEADER, header), "header")
    print("  header OK (ACK)")

    # 2) payload em blocos de 32
    n = (len(payload) + 31) // 32
    t0 = time.time()
    for i in range(n):
        chunk = payload[i * 32:(i + 1) * 32]
        expect_ack(e.send_recv(SUBTYPE_UPDATE_FIRMWARE_DATA, CMD_FW_UPDATE_DATA, chunk),
                   f"bloco {i} @0x{i*32:05x}")
        if i % 512 == 0 or i == n - 1:
            print(f"  bloco {i+1}/{n}  ({time.time()-t0:.1f}s)")
    print(f"  payload OK ({n} blocos, {time.time()-t0:.1f}s)")

    # 3) encode id (deriva so do serial) -- sem ACK
    serial_new = [serial[i] ^ APP_KEY_INDEX[serial[i] & 0x0F] for i in range(3)]
    enc = b"".join(struct.pack("<I", v) for v in serial_new)
    e.send(SUBTYPE_UPDATE_FIRMWARE_DATA, CMD_FW_SET_ENCODE_ID, enc)
    print(f"  encode-id enviado: {[hex(v) for v in serial_new]}")

    # 4) marca sucesso
    e.send(SUBTYPE_UPDATE_FIRMWARE_DATA, CMD_FW_UPDATE_OK)
    try:
        print(f"  update-ok resposta: {parse_pkt(e.recv(1500))}")
    except Exception as ex:
        print(f"  update-ok sem resposta (dispositivo reiniciando): {ex}")

    print("FLASH CONCLUIDO.")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--flash", metavar="FILE.dat", help="grava o firmware")
    ap.add_argument("--restore", action="store_true", help="regrava o .dat oficial v2.28")
    args = ap.parse_args()

    infos = hid.enumerate(VID, PID)
    if not infos:
        print("bootloader 2dc8:5750 NAO encontrado. Entre em update mode (segure o botao de parear amarelo ao conectar o cabo).")
        return 2
    print(f"[BOOTLOADER] {VID:#06x}:{PID:#06x}  path={infos[0]['path']!r}")

    if args.restore:
        return flash(RESTORE_FILE)
    if args.flash:
        return flash(args.flash)

    # probe
    try:
        e = Ebitdo()
        v = e.get_fw_version()
        print(f"  versao: {v}  (v{v//100}.{v%100:02d})")
        s = e.get_serial()
        print(f"  serial: {[hex(x) for x in s]}")
    except Exception as ex:
        print(f"  erro: {ex}")
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
