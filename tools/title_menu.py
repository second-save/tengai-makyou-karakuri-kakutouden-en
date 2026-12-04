"""title_menu.py t02.iso out.iso preview.png : replace the kanji title/mode menu sprites with English.

The title overlay unpacks 64 sprite cells (vdcpack format) from track-2 offset 0x31310 into VDC0 VRAM.
Each menu word is 96x16 px = 3 sprites of 32x16 (cells c+16k and c+16k+1, k = 0..2), drawn in sprite
colours 1 = dark outline and 5 = body (4 = shading, 2/3 = rare), like the original kanji.
PUSH RUN BUTTON and the copyright line are already English and are kept.
"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from vdcpack import decode, encode
from tiles import sprites

POS = 0x31310
WORDS = {14: 'START', 6: 'OPTIONS',                          # title: 戦闘開始 / 流儀設定
         0: 'ARCADE', 2: 'PRACTICE', 4: 'TEAM BATTLE'}       # mode select: 勝ち抜き戦 / 練習試合 / 紅白試合
FONT = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 12)


def word_image(text):
    """96x16 colour indices: body 5, 1-px outline 1 (8-neighbour), crisp (thresholded) letters."""
    img = Image.new('L', (96, 16), 0); dr = ImageDraw.Draw(img)
    w = dr.textlength(text, font=FONT)
    assert w <= 92, (text, w)
    top = FONT.getbbox('A')[1]
    dr.text(((96 - w) / 2, 3 - top), text, font=FONT, fill=255)
    body = np.array(img) >= 128
    pad = np.pad(body, 1)
    ring = np.zeros_like(body)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ring |= pad[1 + dy:17 + dy, 1 + dx:97 + dx]
    return np.where(body, 5, np.where(ring, 1, 0)).astype(np.uint8)


def to_cell(px):
    """16x16 colour indices -> 128-byte sprite cell (4 planes x 16 little-endian row words, bit 15 = x 0)"""
    out = bytearray()
    for p in range(4):
        for row in px:
            w = 0
            for x in range(16):
                w |= ((int(row[x]) >> p) & 1) << (15 - x)
            out += w.to_bytes(2, 'little')
    return bytes(out)


if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read(); out = bytearray(d)
    mode, data, n = decode(d, POS)
    cells = [data[i:i+128] for i in range(0, len(data), 128)]
    assert to_cell(sprites(cells[12])[0]) == cells[12]       # cell layout round-trips
    for c, text in WORDS.items():
        px = word_image(text)
        for k in range(3):
            cells[c + 16 * k] = to_cell(px[:, 32 * k:32 * k + 16])
            cells[c + 16 * k + 1] = to_cell(px[:, 32 * k + 16:32 * k + 32])
    packed = encode(mode, b''.join(cells))
    assert len(packed) <= n, ('packed menu does not fit', len(packed), n)
    out[POS:POS + n] = packed + bytes(n - len(packed))
    assert decode(bytes(out), POS)[1] == b''.join(cells)
    print('menu packed %d of %d bytes' % (len(packed), n))
    open(sys.argv[2], 'wb').write(out)
    # preview: each word as on screen (outline dark blue, body white), 4x
    pal = np.array([[20, 20, 30], [0, 0, 80], [90, 90, 90], [130, 130, 130], [190, 190, 190], [255, 255, 255]] + [[255, 0, 255]] * 10, np.uint8)
    t = sprites(b''.join(cells))
    rows = [np.hstack([np.hstack([t[c + 16 * k], t[c + 16 * k + 1]]) for k in range(3)]) for c in (14, 6, 0, 2, 4)]
    Image.fromarray(pal[np.vstack([np.pad(r, ((2, 2), (4, 4))) for r in rows])]).resize((104 * 4, 100 * 4), Image.NEAREST).save(sys.argv[3])
