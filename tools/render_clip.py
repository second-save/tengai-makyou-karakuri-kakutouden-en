"""render_clip.py track.iso clip out.mp4 : decode one clip (video on its 30 Hz tick timeline + audio) to MP4."""
import sys, os, subprocess, tempfile, wave, array
import numpy as np
from rainbow import parse_block, decode_strip, yuv_to_rgb
from rtf import clips, split, adpcm, RATE, CHUNK
from subpatch import frame_ticks

d = open(sys.argv[1], 'rb').read(); name = sys.argv[2]; dst = sys.argv[3]
cl = clips(d); i = [c[0] for c in cl].index(name); h = cl[i][1]
end = cl[i+1][1] if i + 1 < len(cl) else len(d)
frames, audio = split(d, h + 2048, end)
ticks = frame_ticks(d, h, frames[0][0][0])
tmp = tempfile.mkdtemp()
pics = []
for fr in frames:
    qb = qc = None; rows = []
    for p, e in fr:
        t, q, pl, _ = parse_block(d, p); qb = q or qb
        Y, U, V, qc = decode_strip(pl, qb, qc); rows.append(yuv_to_rgb(Y, U, V))
    pics.append(np.vstack(rows))
raw = open(f'{tmp}/v.rgb', 'wb')
for k, pic in enumerate(pics):
    n = (ticks[k+1] if k + 1 < len(ticks) else ticks[k] + 1) - ticks[k]
    for _ in range(n):
        raw.write(pic.tobytes())
raw.close()
s = adpcm(b''.join(d[a:b] for a, b in audio))
w = wave.open(f'{tmp}/a.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
w.writeframes(array.array('h', s).tobytes()); w.close()
hgt = pics[0].shape[0]
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'256x{hgt}',
                '-r', str(RATE / (2 * CHUNK)), '-i', f'{tmp}/v.rgb', '-i', f'{tmp}/a.wav', '-af', 'highpass=f=40',
                '-vf', 'scale=768:-2:flags=neighbor', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac',
                '-shortest', dst], check=True)
print(dst, len(frames), 'frames', ticks[-1] + 1, 'ticks', len(s) / RATE, 's audio')
