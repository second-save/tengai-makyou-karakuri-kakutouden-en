# check_split.py track.iso... : split() must find exactly the frames each clip's index table lists
import sys
from rtf import clips, split
from subpatch import frame_ticks
bad = 0
for path in sys.argv[1:]:
    d = open(path, 'rb').read(); cl = clips(d)
    for i, (name, h, n) in enumerate(cl):
        end = cl[i+1][1] if i + 1 < len(cl) else len(d)
        fr, _ = split(d, h + 2048, end)
        if not fr:
            continue
        t = frame_ticks(d, h, fr[0][0][0])
        if len(t) != len(fr) or len({len(f) for f in fr}) != 1:
            bad += 1; print(path, name, len(t), len(fr), sorted({len(f) for f in fr}))
print('mismatched clips:', bad)
