"""fight_labels.py t02.iso out.iso preview.png : English fight labels (moves: 攻撃 防御 技 ..., results: 勝利 敗北 ...).

Two vdcpack mode-3 streams of 64 sprite cells (16 sprites of 32x32, sprite k = cells 4k..4k+3) read back to back;
track 2 holds two copies of the pair (0x237414 and 0x3473F4, each preceded by a 786-byte table that must not be
touched). The game reads the second stream where the first ends, so each stream is repacked to its exact length.
A label is sprites k, k+4 (, k+8, k+12) side by side, 32 px high; found by matching a demo-fight frame.
Stream 0 = results, stream 1 = moves; both drawn as fill 1, top/left inner edge 12, outline 15 (the palette makes the
moves red with a pink edge)."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from vdcpack import decode, encode
from tiles import sprites
from title_menu import to_cell

CHAINS = (0x237414, 0x3473F4)
RESULTS = [(0, 'VICTORY'), (1, 'GREAT|WIN'), (2, 'CLOSE|WIN'), (3, 'DRAW'), (8, 'DEFEAT'), (9, 'ROUTED')]
MOVES = [(0, 'ATTACK'), (3, 'GUARD'), (8, 'DODGE'), (9, 'TAUNT'), (10, 'RECOVER'), (1, 'SPECIAL'), (2, 'MAGIC')]
WIDE = {3: 4}                                     # 引き分け spans 4 sprites
FONT = '/System/Library/Fonts/Supplemental/Arial Narrow Bold.ttf'


def font_for(texts, width):
    """largest size at which every single-line text fits width-2 x 30, so a group's labels match"""
    for size in range(30, 8, -1):
        f = ImageFont.truetype(FONT, size)
        if all(f.getbbox(t)[2] - f.getbbox(t)[0] <= width - 3 for t in texts) and f.getbbox('ATG')[3] - f.getbbox('ATG')[1] <= 28:
            return f


def body(text, w, f):
    """bool mask w x 32: one line, or two lines ('|') at a smaller size that fits"""
    lines = text.split('|')
    if len(lines) == 2:
        for size in range(f.size, 8, -1):
            f = ImageFont.truetype(FONT, size)
            cap = f.getbbox('ATG')[3] - f.getbbox('ATG')[1]
            if max(f.getbbox(l)[2] - f.getbbox(l)[0] for l in lines) <= w - 3 and 2 * cap + 2 <= 30:
                break
    cap = f.getbbox('ATG')[3] - f.getbbox('ATG')[1]; top = (32 - (cap * len(lines) + 2 * (len(lines) - 1))) / 2
    img = Image.new('L', (w, 32), 0); dr = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        b = f.getbbox(l)
        dr.text(((w - (b[2] - b[0])) / 2 - b[0], top + i * (cap + 2) - f.getbbox('ATG')[1]), l, font=f, fill=255)
    return np.array(img) >= 128


def layers(b):
    pad = np.pad(b, 1); h, w = b.shape
    ring = np.zeros_like(b)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ring |= pad[1 + dy:h + 1 + dy, 1 + dx:w + 1 + dx]
    ring &= ~b
    inner = b & ~(pad[:-2, 1:-1] & pad[1:-1, :-2])     # body pixel with the outline above or to its left
    return ring, inner


def glyph(text, w, f):
    b = body(text, w, f); ring, inner = layers(b)
    return np.where(ring, 15, np.where(inner, 12, np.where(b, 1, 0))).astype(np.uint8)


def sprite(t, k):
    return np.block([[t[4 * k], t[4 * k + 1]], [t[4 * k + 2], t[4 * k + 3]]])


def patch(data, labels, f):
    t = sprites(data); cells = [data[i:i+128] for i in range(0, len(data), 128)]; shown = []
    for k, text in labels:
        ks = [k + 4 * j for j in range(WIDE.get(k, 2) if labels is RESULTS else 2)]
        old = np.hstack([sprite(t, s) for s in ks])
        assert old.any() and set(np.unique(old).tolist()) <= {0, 1, 12, 15}, (text, set(np.unique(old).tolist()))  # a label glyph
        new = glyph(text, 32 * len(ks), f)
        for j, s in enumerate(ks):
            q = new[:, 32 * j:32 * j + 32]
            cells[4 * s:4 * s + 4] = [to_cell(q[:16, :16]), to_cell(q[:16, 16:]), to_cell(q[16:, :16]), to_cell(q[16:, 16:])]
        shown.append(new)
    return b''.join(cells), shown


if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read(); out = bytearray(d)
    fr = font_for([t for k, t in RESULTS if '|' not in t and k not in WIDE], 64)
    fm = font_for([t for _, t in MOVES], 64)
    print('font sizes: results', fr.size, 'moves', fm.size)
    previews = []
    for start in CHAINS:
        pos = start
        for labels, f in ((RESULTS, fr), (MOVES, fm)):
            mode, data, n = decode(bytes(out), pos)
            assert mode == 3 and len(data) == 64 * 128 and encode(mode, data) == bytes(out[pos:pos + n]), hex(pos)
            new, shown = patch(data, labels, f)
            packed = encode(mode, new, n)              # exact length: the next stream starts where this one ends
            out[pos:pos + n] = packed
            assert decode(bytes(out), pos) == (mode, new, n)
            print('%x: %d labels repacked to the original %d bytes' % (pos, len(labels), n))
            if start == CHAINS[0]:
                previews += [(labels is RESULTS, s) for s in shown]
            pos += n
    open(sys.argv[2], 'wb').write(out)
    pr = np.array([[25, 48, 75]] * 16, np.uint8); pr[1] = [40, 200, 40]; pr[12] = [20, 110, 20]; pr[15] = 235
    pm = np.array([[25, 48, 75]] * 16, np.uint8); pm[1] = [161, 7, 0]; pm[12] = [255, 66, 131]; pm[15] = 224
    rows = [(pr if res else pm)[np.pad(s, 2)] for res, s in previews]
    wmax = max(r.shape[1] for r in rows)
    sheet = np.vstack([np.pad(r, ((0, 0), (0, wmax - r.shape[1]), (0, 0)), constant_values=40) for r in rows])
    Image.fromarray(sheet).resize((sheet.shape[1] * 4, sheet.shape[0] * 4), Image.NEAREST).save(sys.argv[3])
