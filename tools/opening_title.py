"""opening_title.py t03.iso t02d.iso out.iso : engrave the English title on the last frames of opening.rtf,
where the movie cross-fades into the stone title art and fades out (frames match the track-2 title image).
The engraving's opacity follows how much of the stone art each frame shows (top-band brightness ratio),
so it fades with the picture."""
import sys
import numpy as np
from PIL import Image
from rtf import clips, split
from rainbow import parse_block, decode_strip, yuv_to_rgb
from subpatch import patch_frame
from title_patch import engraved, TITLE_POS


def decode(buf, strips):
    qb = qc = None; rows = []
    for p, e in strips:
        t, q, pl, _ = parse_block(buf, p); qb = q or qb
        Y, U, V, qc = decode_strip(pl, qb, qc); rows.append(yuv_to_rgb(Y, U, V))
    return np.vstack(rows).astype(float)


if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read(); out = bytearray(d)
    t2 = open(sys.argv[2], 'rb').read(); st = []; p = TITLE_POS
    while len(st) < 15:
        e = parse_block(t2, p)[3]; st.append((p, e)); p = e
    ref = decode(t2, st)[:45]                       # stone band above 天外魔境, where the text goes
    cl = clips(d); i = [c[0] for c in cl].index('opening')
    frames, _ = split(d, cl[i][1] + 2048, cl[i+1][1] if i + 1 < len(cl) else len(d))
    base = engraved(240)
    done = skipped = 0
    for k in range(len(frames) - 200, len(frames)):
        b = (decode(d, frames[k])[:45] * ref).sum() / (ref ** 2).sum()
        if b < 0.06:  # red-logo frames before the cross-fade read as ~0.04 (glow), not stone art
            continue
        ov = base.copy(); ov.putalpha(base.getchannel('A').point(lambda v: v * min(b, 1.0)))
        try:
            patch_frame(d, out, frames[k], None, first=0, overlay=ov, soften=1.5 * min(b, 1.0))
            done += 1
        except RuntimeError:  # no room: leave the frame as is (only happens on near-black frames)
            skipped += 1
    print('opening frames engraved', done, 'skipped', skipped)
    open(sys.argv[3], 'wb').write(out)
