"""sub_sheet.py track_en.iso subs.tsv out.png : contact sheet with the frame shown mid-way through each subtitle line."""
import sys, csv
import numpy as np
from PIL import Image
from rainbow import parse_block, decode_strip, yuv_to_rgb
from rtf import clips, split
from subpatch import frame_ticks, TICK

d = open(sys.argv[1], 'rb').read(); cl = clips(d); names = [c[0] for c in cl]
tiles = []
for row in csv.reader(open(sys.argv[2], encoding='utf-8'), delimiter='\t'):
    if not row or row[0].startswith('#'):
        continue
    i = names.index(row[0]); h = cl[i][1]; end = cl[i+1][1] if i + 1 < len(cl) else len(d)
    frames, _ = split(d, h + 2048, end)
    ticks = frame_ticks(d, h, frames[0][0][0])
    mid = (float(row[1]) + float(row[2])) / 2 / TICK
    fr = frames[max(k for k in range(len(ticks)) if ticks[k] <= mid or k == 0)]
    qb = qc = None; rows = []
    for p, e in fr:
        t, q, pl, _ = parse_block(d, p); qb = q or qb
        Y, U, V, qc = decode_strip(pl, qb, qc); rows.append(yuv_to_rgb(Y, U, V))
    tiles.append(np.vstack(rows))
cols = 4; H = max(t.shape[0] for t in tiles)
sheet = np.zeros(((len(tiles) + cols - 1) // cols * H, cols * 256, 3), np.uint8)
for n, t in enumerate(tiles):
    sheet[n // cols * H:n // cols * H + t.shape[0], n % cols * 256:(n % cols + 1) * 256] = t
Image.fromarray(sheet).save(sys.argv[3])
