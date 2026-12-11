#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Make a Game Bub UF2 from an official one with another program image.

The official UF2's blocks of the system data partition (0x600000..) are kept
as they are; its app partition (factory, 0x100000, 5 MB) is replaced with the
given app image (espflash save-image output), and the commit extension tag is
set to the given commit. Same flags, family and extension tags otherwise.

usage: uf2_swap_app.py official.uf2 app.bin commit out.uf2
"""
import struct
import sys

APP_OFF, APP_SIZE = 0x100000, 0x500000
SYS_OFF = 0x600000
PAYLOAD = 256
EXT_COMMIT = 0x8A4E54

official, app_path, commit, out = sys.argv[1:5]
d = open(official, "rb").read()
app = open(app_path, "rb").read()
assert len(app) <= APP_SIZE, "app overflows partition"

blocks = [d[i:i + 512] for i in range(0, len(d), 512)]
hdr = struct.unpack("<8I", blocks[0][:32])
flags, family = hdr[2], hdr[7]
sz0 = hdr[4]
ext_raw = blocks[0][32 + sz0:508]

# Parse extension tags (flag 0x8000): [size:1][tag:3] data, padded to 4
tags = []
p = 0
while True:
    word = struct.unpack("<I", ext_raw[p:p + 4])[0]
    if word == 0:
        break
    size, tag = word & 0xFF, word >> 8
    tags.append((tag, ext_raw[p + 4:p + size]))
    p += (size + 3) & ~3
tags = [(t, commit.encode() if t == EXT_COMMIT else v) for t, v in tags]
assert any(t == EXT_COMMIT for t, _ in tags)
ext = b""
for t, v in tags:
    rec = struct.pack("<I", (len(v) + 4) | (t << 8)) + v
    ext += rec + b"\0" * (-len(rec) % 4)
ext += b"\0" * 4

segs = []
for off in range(0, len(app), PAYLOAD):
    segs.append((APP_OFF + off, app[off:off + PAYLOAD]))
kept = 0
for b in blocks:
    _, _, _, addr, sz, _, _, _ = struct.unpack("<8I", b[:32])
    if addr >= SYS_OFF:
        segs.append((addr, b[32:32 + sz]))
        kept += 1
    else:
        assert APP_OFF <= addr < APP_OFF + APP_SIZE, hex(addr)

n = len(segs)
outb = bytearray()
for i, (addr, data) in enumerate(segs):
    data = data + b"\0" * (PAYLOAD - len(data))
    body = data + ext
    assert len(body) <= 476
    body += b"\0" * (476 - len(body))
    outb += struct.pack("<8I", 0x0A324655, 0x9E5D5157, flags, addr, PAYLOAD, i, n, family)
    outb += body + struct.pack("<I", 0x0AB16F30)
open(out, "wb").write(outb)
print(f"{n} blocks: app {len(app)} bytes, {kept} system data blocks kept, flags {flags:#x}")
