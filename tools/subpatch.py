"""Burn subtitles into an RTF clip in place (every block keeps its offset and size field).

python3 subpatch.py track.iso subs.tsv out.iso
subs.tsv lines: clip <TAB> start_s <TAB> end_s <TAB> English text ("|" = line break)
"""
import sys, struct, csv, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from rainbow import parse_block, decode_strip, encode_strip, yuv_to_rgb, rgb_to_yuv
from rtf import clips, split, CHUNK, RATE

TICK = 2 * CHUNK / RATE          # one timeline tick = one 526-byte mono chunk = 1052 samples
FONT = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Narrow Bold.ttf', 12)
SUB_STRIPS = 2                   # bottom strips that carry text (2 x 16 = 32 lines)


def frame_ticks(d, h, data_start):
    """tick index at which each stream video frame is shown, from the clip's index table:
    (size, type) pairs; type 3 = frame in stream, type 0 (incl. (0,0)) = frame held, 526 = audio."""
    w = struct.unpack('<%dH' % ((data_start - h - 0x30) // 2), d[h+0x30:data_start])
    ticks, tick = [], -1
    for i in range(2, len(w) - 1, 2):   # entry 0 (10240, 0) is a preload size, not a frame
        size, typ = w[i], w[i+1]
        # (0, 0) mid-table is a tick with no frame; trailing (0, 0) padding only adds ticks after the last frame
        if size != CHUNK and typ in (0, 3):
            tick += 1
            if typ == 3:
                ticks.append(tick)
    return ticks


def render(text, width, height):
    """RGBA overlay: white text with black outline, centred, lines split on '|'."""
    img = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    lines = text.split('|')
    lh = height // max(len(lines), 2)
    for i, line in enumerate(lines):
        tw = dr.textlength(line, font=FONT)
        y = (height - lh * len(lines)) // 2 + i * lh
        dr.text(((width - tw) / 2, y), line, font=FONT, fill=(255, 255, 255, 255),
                stroke_width=1, stroke_fill=(0, 0, 0, 255))
    return img


def patch_frame(d, out, strips, text, first=None, overlay=None, soften=0):
    """strips: [(pos, end)] of one frame. Re-encodes strips[first:] (default: the bottom SUB_STRIPS)
    after compositing an RGBA overlay (default: rendered subtitle text) at the top of that region.
    Re-encoding always runs to the end of the frame, because the quant scale each strip sets
    persists into the following strips."""
    qb = qc = None; dec = []
    for p, e in strips:
        t, q, pl, _ = parse_block(d, p)
        qb = q or qb
        nl = []
        Y, U, V, qc = decode_strip(pl, qb, qc, nl)
        dec.append((p, t, q, pl, Y, U, V, nl))
    tgt = dec[len(dec) - SUB_STRIPS if first is None else first:]
    rgb = np.vstack([yuv_to_rgb(x[4], x[5], x[6]) for x in tgt])
    base = Image.fromarray(rgb).convert('RGBA')
    if overlay is None:
        nulls = set(tgt[0][7])
        x0 = 16 * min((c for c in range(16) if c not in nulls), default=0)
        x1 = 16 * (max((c for c in range(16) if c not in nulls), default=15) + 1)
        base.alpha_composite(render(text, x1 - x0, 16 * SUB_STRIPS), (x0, 0))
    else:
        if soften:  # blur the background under the overlay: fewer bits for texture, more for the letters
            from PIL import ImageFilter
            m = overlay.getchannel('A').filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2))
            base.paste(base.filter(ImageFilter.GaussianBlur(soften)), (0, 0), m.resize(base.size) if m.size != base.size else m)
        base.alpha_composite(overlay, (0, 0))
    rgb2 = np.array(base.convert('RGB'))
    writes = []  # applied only once every strip fits: the quant scale carries across strips, so no partial frames
    for k, (p, t, q, pl, *_rest) in enumerate(tgt):
        nl = set(_rest[3])
        Y, U, V = rgb_to_yuv(rgb2[k*16:(k+1)*16])
        # best quality first: each scale step, then the same scale with growing dead zones
        for scale, dz in [(s, z) for s in range(16) for z in (0.5, 0.8, 1.2, 1.7)]:
            new, _ = encode_strip(Y, U, V, qb, scale, nl, dz)
            if len(new) <= len(pl):
                break
        else:
            raise RuntimeError('strip at %x does not fit' % p)
        if os.environ.get('SUBPATCH_DEBUG'):
            print('strip %x scale %d dz %.1f (%d/%d bytes)' % (p, scale, dz, len(new), len(pl)))
        start = p + 4 + (128 if t == 0xFF else 0)
        writes.append((start, new + b'\0' * (len(pl) - len(new))))
    for start, data in writes:
        out[start:start + len(data)] = data
    return rgb2


def main():
    src, subs_path, dst = sys.argv[1:4]
    d = open(src, 'rb').read(); out = bytearray(d)
    subs = {}
    for row in csv.reader(open(subs_path, encoding='utf-8'), delimiter='\t'):
        if row and not row[0].startswith('#'):
            subs.setdefault(row[0], []).append((float(row[1]), float(row[2]), row[3]))
    cl = clips(d)
    for i, (name, h, n) in enumerate(cl):
        if name not in subs:
            continue
        end = cl[i+1][1] if i + 1 < len(cl) else len(d)
        frames, _ = split(d, h + 2048, end)
        ticks = frame_ticks(d, h, frames[0][0][0])
        assert len(ticks) == len(frames), (name, len(ticks), len(frames))
        shown = 0; skipped = []
        for start, stop, text in subs[name]:
            ks = [k for k in range(len(frames)) if ticks[k] * TICK < stop and
                  (ticks[k+1] if k + 1 < len(ticks) else ticks[k] + 1) * TICK > start]
            # a black band at the bottom has no room for text: then raise the whole line one strip,
            # so it never jumps between positions; frames with no room either way stay as they are
            for first in (None, -SUB_STRIPS - 1):
                bad = []
                for k in ks:
                    try:
                        patch_frame(d, out, frames[k], text, None if first is None else len(frames[k]) + first)
                    except RuntimeError:
                        bad.append(k)
                if not bad:
                    break
            shown += len(ks) - len(bad); skipped += bad
        print(name, 'frames patched', shown, 'of', len(frames), 'skipped (no room)', skipped or '')
    open(dst, 'wb').write(out)


if __name__ == '__main__':
    main()
