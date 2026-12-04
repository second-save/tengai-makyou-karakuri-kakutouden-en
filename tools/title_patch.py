"""title_patch.py t02d.iso out.iso preview.png : engrave an English title above the kanji logo of the title image."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from dump_images import valid
from subpatch import patch_frame
from rainbow import parse_block

TITLE_POS = 0x3465C          # 15-strip title image in track 2 (offsets relative to the end of the pregap)
FIRST = 0                    # text goes in the stone band above 天外魔境 (rows 9..41): the game draws its
                             # menu and PUSH RUN BUTTON as tiles over rows 160+ (seen in Mednafen)
TOP = 9                      # the TV/emulator hides the first ~4 rows
SUP = '/System/Library/Fonts/Supplemental/'
LINES = [('FAR EAST OF EDEN', SUP + 'Georgia Bold.ttf', 0, 15, 2),        # text, font, ttc index, px, letter spacing
         ('Cyber Karakuri Fighting Legend', SUP + 'Georgia Bold.ttf', 0, 10, 1)]


def engraved(height):
    """carved look matching the kanji: dark letters with a light lower-right rim, softened."""
    mask = Image.new('L', (256, height), 0); dr = ImageDraw.Draw(mask)
    y = TOP
    for text, font, index, size, sp in LINES:
        f = ImageFont.truetype(font, size, index=index)
        widths = [dr.textlength(c, font=f) + sp for c in text]
        x = (256 - sum(widths) + sp) / 2
        top = f.getbbox('A')[1]       # place the cap height at y, not the font ascent
        for c, w in zip(text, widths):
            dr.text((x, y - top), c, font=f, fill=255); x += w
        y += size + 3
    rim = Image.new('RGBA', (256, height), (225, 205, 170, 0))
    rim.putalpha(mask.transform(mask.size, Image.AFFINE, (1, 0, -1, 0, 1, -1)).point(lambda v: v * 0.8))
    ink = Image.new('RGBA', (256, height), (8, 10, 18, 0)); ink.putalpha(mask)
    out = Image.new('RGBA', (256, height), (0, 0, 0, 0))
    out.alpha_composite(rim); out.alpha_composite(ink)
    return out


if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read(); out = bytearray(d)
    strips = []; p = TITLE_POS
    while valid(d, p) and len(strips) < 15:
        e = parse_block(d, p)[3]; strips.append((p, e)); p = e
    assert len(strips) == 15
    rgb = patch_frame(d, out, strips, None, first=FIRST, overlay=engraved(16 * (15 - FIRST)), soften=1.5)
    open(sys.argv[2], 'wb').write(out)
    # preview: decode the whole patched image
    from rainbow import decode_strip, yuv_to_rgb
    qb = qc = None; rows = []
    for p, e in strips:
        t, q, pl, _ = parse_block(bytes(out), p); qb = q or qb
        Y, U, V, qc = decode_strip(pl, qb, qc); rows.append(yuv_to_rgb(Y, U, V))
    Image.fromarray(np.vstack(rows)).resize((768, 720), Image.NEAREST).save(sys.argv[3])
