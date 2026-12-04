"""tiles.py data.iso start len out.png [sprite] : view raw data as HuC6270 4bpp tiles (BG 8x8, or sprite 16x16), greyscale."""
import sys
import numpy as np
from PIL import Image

def bg_tiles(b):
    n = len(b) // 32; a = np.frombuffer(b[:n*32], np.uint8).reshape(n, 32)
    out = np.zeros((n, 8, 8), np.uint8)
    for r in range(8):
        for p, off in enumerate((2*r, 2*r+1, 16+2*r, 17+2*r)):
            bits = np.unpackbits(a[:, off:off+1], axis=1)
            out[:, r, :] |= bits << p
    return out

def sprites(b):
    n = len(b) // 128; a = np.frombuffer(b[:n*128], '<u2').reshape(n, 4, 16)
    out = np.zeros((n, 16, 16), np.uint8)
    for p in range(4):
        for x in range(16):
            out[:, :, x] |= (((a[:, p, :] >> (15 - x)) & 1) << p).astype(np.uint8)
    return out

if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read(); s = int(sys.argv[2], 0); l = int(sys.argv[3], 0)
    t = sprites(d[s:s+l]) if len(sys.argv) > 5 else bg_tiles(d[s:s+l])
    sz = t.shape[1]; per = 512 // sz; rows = (len(t) + per - 1) // per
    t = np.concatenate([t, np.zeros((rows*per - len(t), sz, sz), np.uint8)])
    img = t.reshape(rows, per, sz, sz).transpose(0, 2, 1, 3).reshape(rows*sz, per*sz) * 17
    Image.fromarray(img).save(sys.argv[4])
