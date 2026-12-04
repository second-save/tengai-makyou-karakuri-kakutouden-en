"""options_head.py t02.iso out.iso preview.png : replace the 流儀設定 heading of the options screen with OPTIONS.

The heading is 4 sprites of 32x32 (cells 16j..16j+3 = TL, TR, BL, BR), shown side by side from x=64
(measured in Mednafen), packed (vdcpack) at track-2 0x47994; each kanji fills the top-left 24x24.
OPTIONS is drawn across the 128x24 strip in the kanji's colours: 5 body, 3 lower-right edge shading, 1 outline."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from vdcpack import decode, encode
from tiles import sprites
from title_menu import to_cell

POS = 0x47994
FONT = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 25)


def heading(text):
    img = Image.new('L', (128, 32), 0); dr = ImageDraw.Draw(img)
    w = dr.textlength(text, font=FONT); assert w <= 124, w
    top = FONT.getbbox('O')[1]
    dr.text(((126 - w) / 2, 2 - top), text, font=FONT, fill=255)
    body = np.array(img) >= 128
    pad = np.pad(body, 1)
    ring = np.zeros_like(body)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ring |= pad[1 + dy:33 + dy, 1 + dx:129 + dx]
    edge = body & ~pad[2:34, 2:130]  # no body pixel down-right: shaded edge
    return np.where(body, np.where(edge, 3, 5), np.where(ring, 1, 0)).astype(np.uint8)


if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read(); out = bytearray(d)
    mode, data, n = decode(d, POS)
    cells = [data[i:i+128] for i in range(0, len(data), 128)]
    px = heading('OPTIONS')
    assert not px[26:].any()  # stays inside the kanji's 24-row area (+ outline)
    for j in range(4):
        s = px[:, 32 * j:32 * j + 32]
        cells[16 * j:16 * j + 4] = [to_cell(s[:16, :16]), to_cell(s[:16, 16:]), to_cell(s[16:, :16]), to_cell(s[16:, 16:])]
    packed = encode(mode, b''.join(cells))
    assert len(packed) <= n, ('heading does not fit', len(packed), n)
    out[POS:POS + n] = packed + bytes(n - len(packed))
    t = sprites(decode(bytes(out), POS)[1])
    back = np.hstack([np.vstack([np.hstack([t[16*j], t[16*j+1]]), np.hstack([t[16*j+2], t[16*j+3]])]) for j in range(4)])
    assert (back == px).all()
    print('heading packed %d of %d bytes' % (len(packed), n))
    open(sys.argv[2], 'wb').write(out)
    pal = np.array([[10, 25, 10], [15, 15, 15], [80, 80, 80], [140, 140, 140], [200, 200, 200], [255, 255, 255]] + [[255, 0, 255]] * 10, np.uint8)
    Image.fromarray(pal[back]).resize((128 * 6, 32 * 6), Image.NEAREST).save(sys.argv[3])
