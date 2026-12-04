"""dump_images.py track.iso outdir : render every run of consecutive Rainbow blocks as a PNG
(YUV runs in colour; palette-RLE F0-F3 runs as greyscale indices since the palette lives in the program)."""
import sys, os, re
import numpy as np
from PIL import Image
from rainbow import parse_block, decode_strip, yuv_to_rgb

def valid(d, p):
    if p + 4 > len(d) or d[p] != 0xFF or d[p+1] not in (0xF0, 0xF1, 0xF2, 0xF3, 0xF8, 0xFF):
        return False
    size = int.from_bytes(d[p+2:p+4], 'big')
    return 2 < size < 0x8000 and d[p+size+2:p+size+10] == b'\0' * 8

def rle(d, p):
    """palette RLE strip -> 256x16 uint8 (Mednafen rainbow.cpp RLE branch)"""
    t = d[p+1]; size = int.from_bytes(d[p+2:p+4], 'big') - 2
    shift = 4 - (t & 3); mask = (1 << shift) - 1
    i = p + 4; out = []
    while size > 0 and len(out) < 4096:
        boot = d[i]; i += 1; size -= 1
        if boot == 0xFF: i += 1; size -= 1
        if not boot & mask:
            cnt = d[i]; i += 1; size -= 1
            if cnt == 0xFF: i += 1; size -= 1
            cnt += 1
        else:
            cnt = boot & mask
        out += [boot >> shift] * cnt
    out = (out + [0] * 4096)[:4096]
    return np.array(out, np.uint8).reshape(16, 256)

if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read(); outdir = sys.argv[2]; os.makedirs(outdir, exist_ok=True)
    qb = None; p = 0; n = 0
    for m in re.finditer(rb'\xff[\xf0-\xf3\xf8\xff]', d):
        if m.start() < p or not valid(d, m.start()):
            continue
        p = m.start(); rows = []; qc = None; kind = d[p+1]
        while valid(d, p):
            t = d[p+1]
            try:
                if t in (0xF8, 0xFF):
                    t, q, pl, e = parse_block(d, p); qb = q or qb
                    if qb is None: break
                    Y, U, V, qc = decode_strip(pl, qb, qc); rows.append(yuv_to_rgb(Y, U, V))
                else:
                    rows.append(np.stack([(rle(d, p).astype(int) * (255 // ((1 << (4 + (t & 3))) - 1))).clip(0, 255)] * 3, -1).astype(np.uint8))
                    e = p + int.from_bytes(d[p+2:p+4], 'big') + 10
            except Exception:
                break
            p = e
            while p < len(d) and d[p] == 0 and p - e < 16: p += 1
        if len(rows) >= 2:
            Image.fromarray(np.vstack(rows)).save(f'{outdir}/{m.start():07x}_{kind:02x}_{len(rows)}.png'); n += 1
    print(n, 'images')
