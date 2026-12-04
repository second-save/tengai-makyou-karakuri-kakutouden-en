"""select_names.py t02.iso out.iso preview.png : English name plates on the player select screen.

The plates are VDC1 sprite cells 256..511, packed (vdcpack, mode 1 = 8-word planes); found from a Mednafen save
state at track-2 0x7C5B8 (select overlay, track-2 0x55000 = RAM 0x40000). Track 2 holds 7 copies of this block
(one per overlay that shows plates); the plate cells are the same in all of them, other cells differ in one copy,
so only the plate cells are replaced, in every copy.
Each plate = 96x32 = three 32x32 sprites (cells c, c+1 / c+2, c+3), box border colour 14, fill 1, lettering
on the ramp 1 < 2 < 3 < 4 < 15 (anti-aliased yellow). The box is kept, the lettering is redrawn."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from vdcpack import decode, encode
from tiles import sprites
from title_menu import to_cell

COPIES = (0x48778, 0x62E50, 0x7C5B8, 0x15CC8C, 0x1E0180, 0x21FAEC, 0x2B46BC)
PLATES = [((0, 16, 32), 'Ziria'), ((4, 20, 36), 'Sengoku|Manjimaru'), ((8, 24, 40), 'Kabuki|Danjuro'),
          ((12, 28, 44), 'Kinu & Shiro'), ((64, 80, 96), 'Tsunade'), ((68, 84, 100), 'Mantou'),
          ((72, 88, 104), 'Nekohime|& Otama'), ((76, 92, 108), 'Kikugoro'), ((128, 144, 160), 'Golden|Kanpie'),
          ((132, 148, 164), 'Yomi')]
RAMP = np.array([1, 2, 3, 4, 15], np.uint8)
FONT = '/System/Library/Fonts/Supplemental/Georgia Bold.ttf'
X0, X1, Y0, Y1 = 3, 93, 2, 30          # box interior (fill colour 1)


def lettering(text):
    """coverage 0..1 over the box interior, one or two lines ('|'), largest size that fits"""
    lines = text.split('|'); w, h = X1 - X0, Y1 - Y0
    for size in range(22, 7, -1):
        f = ImageFont.truetype(FONT, size)
        boxes = [f.getbbox(l) for l in lines]
        lh = max(b[3] - b[1] for b in boxes) if len(lines) == 1 else f.getbbox('Hg')[3] - f.getbbox('Hg')[1]
        gap = 1
        if max(b[2] - b[0] for b in boxes) <= w - 6 and lh * len(lines) + gap * (len(lines) - 1) <= h - 4:
            break
    img = Image.new('L', (w, h), 0); dr = ImageDraw.Draw(img)
    top = (h - lh * len(lines) - gap * (len(lines) - 1)) / 2
    for i, (l, b) in enumerate(zip(lines, boxes)):
        y = top + i * (lh + gap) - (b[1] if len(lines) == 1 else f.getbbox('Hg')[1])
        dr.text(((w - (b[2] - b[0])) / 2 - b[0], y), l, font=f, fill=255)
    return np.array(img) / 255.0


def cells_of(t, c):
    return np.vstack([np.hstack([t[c], t[c + 1]]), np.hstack([t[c + 2], t[c + 3]])])


if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read(); out = bytearray(d)
    previews = None
    for pos in COPIES:
        mode, data, n = decode(bytes(out), pos)
        t = sprites(data); cells = [data[i:i+128] for i in range(0, len(data), 128)]
        plates = []
        for parts, name in PLATES:
            plate = np.hstack([cells_of(t, c) for c in parts])
            assert (plate[1, 1:95] == 14).all() and (plate[Y0:Y1, X0 - 1] == 14).all(), (hex(pos), name)  # a plate box
            plate[Y0:Y1, X0:X1] = RAMP[np.clip(np.rint(lettering(name) * 4), 0, 4).astype(int)]
            for j, c in enumerate(parts):
                s = plate[:, 32 * j:32 * j + 32]
                cells[c:c + 4] = [to_cell(s[:16, :16]), to_cell(s[:16, 16:]), to_cell(s[16:, :16]), to_cell(s[16:, 16:])]
            plates.append(plate)
        previews = previews or plates
        packed = encode(mode, b''.join(cells))
        assert len(packed) <= n, ('plates do not fit', hex(pos), len(packed), n)
        out[pos:pos + n] = packed + bytes(n - len(packed))
        assert decode(bytes(out), pos)[1] == b''.join(cells)
        print('%x: name plates packed %d of %d bytes' % (pos, len(packed), n))
    open(sys.argv[2], 'wb').write(out)
    pal = np.zeros((16, 3), np.uint8); pal[[0, 1, 2, 3, 4, 14, 15]] = [[60, 60, 60], [0, 0, 0], [90, 30, 0], [170, 80, 0], [220, 170, 0], [200, 30, 20], [255, 255, 60]]
    sheet = np.vstack([np.pad(p, ((2, 2), (2, 2))) for p in previews])
    Image.fromarray(pal[sheet]).resize((sheet.shape[1] * 4, sheet.shape[0] * 4), Image.NEAREST).save(sys.argv[3])
