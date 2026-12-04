"""opening_names.py t03_en.iso out.iso : caption the character name banners in opening.rtf (frame ranges
found by eye on a contact sheet; the banner art is left as is). Run after opening_title.py."""
import sys
from rtf import clips, split
from subpatch import patch_frame, SUB_STRIPS

NAMES = [(382, 404, 'Ziria'), (427, 448, 'Mantou'), (530, 555, 'Tsunade'), (605, 627, 'Golden Kanpie'),
         (653, 673, 'Kinu & Shiro'), (763, 784, 'Nekohime & Otama'), (897, 918, 'Kabuki Danjuro'),
         (985, 1006, 'Kikugoro'), (1113, 1136, 'Sengoku Manjimaru'), (1240, 1265, 'Yomi')]

if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read(); out = bytearray(d)
    cl = clips(d); i = [c[0] for c in cl].index('opening')
    frames, _ = split(d, cl[i][1] + 2048, cl[i+1][1] if i + 1 < len(cl) else len(d))
    for a, b, name in NAMES:
        for first in (None, -SUB_STRIPS - 1):  # raise the whole caption one strip if any frame has no room
            bad = []
            for k in range(a, b + 1):
                try:
                    patch_frame(d, out, frames[k], name, None if first is None else len(frames[k]) + first)
                except RuntimeError:
                    bad.append(k)
            if not bad:
                break
        print(name, 'frames', a, '-', b, 'skipped', bad or '')
    open(sys.argv[2], 'wb').write(out)
