import sys
import numpy as np
from PIL import Image
from rainbow import *

def frames(d, pos, n):
    """yield lists of (Y,U,V) strips; a frame starts at each FF FF block"""
    qb = qc = None; strips = []; out = 0
    while out < n:
        p = d.index(b'\xff', pos)
        if d[p+1] not in (0xf8, 0xff) or (d[p+1] == 0xff and d[p+2:p+4] < b'\x00\x82'):
            pos = p + 1; continue
        t, q, pl, pos = parse_block(d, p)
        if t == 0xFF:
            if strips: yield strips; out += 1
            strips = []; qb = q; qc = None
        Y, U, V, qc = decode_strip(pl, qb, qc)
        strips.append((Y, U, V))

if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    for i, f in enumerate(frames(d, int(sys.argv[2], 0), int(sys.argv[3]))):
        Image.fromarray(np.vstack([yuv_to_rgb(*s) for s in f])).save(f'{sys.argv[4]}_{i:03d}.png')
