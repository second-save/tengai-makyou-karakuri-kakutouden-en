"""Tengai Makyou Karakuri Kakutouden RTF clip reader: splits a clip into video frames and ADPCM audio.

Track layout (tracks 4-13): sector 0 has an "RTT" table, then each clip starts on a sector with an
"RTF" header (name, frame count at +0x2C), followed by the stream: per frame one Rainbow video frame
(FF FF strip + FF F8 strips) and zero or more 526-byte ADPCM chunks.
"""
import re, struct, sys
from rainbow import parse_block

CHUNK = 526


def clips(d):
    """[(name, header_offset, nframes)] for clip headers on sector boundaries (the stream copies)."""
    out = []
    for m in re.finditer(rb'RTF\0', d):
        p = m.start()
        if p % 2048 == 0:
            out.append((d[p+4:p+12].rstrip(b'\0').decode(), p, struct.unpack('<I', d[p+0x2C:p+0x30])[0]))
    # the RTT table at the track start can contain a sector-aligned entry: keep the last copy of each name
    last = {c[0]: c for c in out}
    return sorted(last.values(), key=lambda c: c[1])


def is_marker(d, p):
    if d[p] != 0xFF or d[p+1] not in (0xF8, 0xFF):
        return False
    size = int.from_bytes(d[p+2:p+4], 'big')
    return size > 130 if d[p+1] == 0xFF else 2 < size < 4000


def is_frame(d, p):
    """ADPCM can contain a fake FF FF header: a real frame's first strip is followed by an FF F8 strip."""
    if not is_marker(d, p) or d[p+1] != 0xFF:
        return False
    e = parse_block(d, p)[3]
    return e + 4 <= len(d) and is_marker(d, e) and d[e+1] == 0xF8


def split(d, start, end):
    """returns (frames, audio): frames = [[(pos, end) of each strip]], audio = [(pos, end)] byte runs
    between video frames.  A frame begins with an FF FF block; FF F8 strips follow back to back
    (only zero padding between them)."""
    frames, audio = [], []
    p = d.find(b'\xff\xff', start)
    while 0 <= p < end:
        if not is_frame(d, p):
            p = d.find(b'\xff\xff', p + 1); continue
        strips = []
        while is_marker(d, p) and (not strips or d[p+1] == 0xF8):
            t, _, _, e = parse_block(d, p)
            strips.append((p, e))
            p = e
        frames.append(strips)
        q = d.find(b'\xff\xff', p)
        while 0 <= q < end and not is_frame(d, q):
            q = d.find(b'\xff\xff', q + 1)
        stop = end if q < 0 or q >= end else q
        audio.append((p, stop))
        p = q
    return frames, audio


STEP = [16,17,19,21,23,25,28,31,34,37,41,45,50,55,60,66,73,80,88,97,107,118,130,143,157,
        173,190,209,230,253,279,307,337,371,408,449,494,544,598,658,724,796,876,963,1060,1166,1282,1411,1552]
IDX = [-1,-1,-1,-1,2,4,6,8] * 2


def adpcm(data):
    """KING ADPCM as in Mednafen soundbox.cpp; this game's streams are high nibble first. returns int16 list."""
    pred = 0; si = 0; out = []
    for byte in data:
        for nib in (byte >> 4, byte & 0xF):
            delta = STEP[si] * ((nib & 7) + 1)
            pred += -delta if nib & 8 else delta
            pred = max(-0x4000, min(0x3FFF, pred))  # KING predictor is 15-bit
            si = max(0, min(48, si + IDX[nib]))
            out.append(pred * 2)
    return out


RATE = 31468  # whisper-verified: lower rates make the speech unintelligible

if __name__ == '__main__':
    # rtf.py track.iso outdir : write <clip>.wav for every clip, print a summary line per clip
    import wave, array, os
    d = open(sys.argv[1], 'rb').read(); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    cl = clips(d)
    for i, (name, h, n) in enumerate(cl):
        end = cl[i+1][1] if i + 1 < len(cl) else len(d)
        fr, au = split(d, h + 2048, end)
        s = adpcm(b''.join(d[a:b] for a, b in au))
        w = wave.open(f'{out}/{name}.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(array.array('h', s).tobytes()); w.close()
        print(name, hex(h), 'frames', len(fr), 'audio %.2fs' % (len(s) / RATE), 'fps %.1f' % (len(fr) / max(len(s) / RATE, .01)))
