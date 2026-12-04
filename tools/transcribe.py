# transcribe.py audio_root out.tsv : Japanese transcript of every clip wav with whisper.cpp (brew whisper-cpp),
# large-v3-turbo q8_0 on the GPU (Python whisper: CPU swaps on an 8 GB Mac, MPS fp16 outputs garbage).
# Output: track, clip, start s, end s, 0 (no_speech_prob column kept for the old format), text
import sys, glob, os, csv, subprocess, tempfile
MODEL = os.path.expanduser('~/.cache/whisper/ggml-large-v3-turbo-q8_0.bin')
tmp = tempfile.mkdtemp()
wavs = []
for f in sorted(glob.glob(sys.argv[1] + '/t*/*.wav')):
    w = os.path.join(tmp, os.path.basename(os.path.dirname(f)) + '_' + os.path.basename(f))
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', f, '-ar', '16000', '-ac', '1', w], check=True)
    wavs.append(w)
# -mc 0: no text carried between windows (as condition_on_previous_text=False); one call loads the model once
subprocess.run(['whisper-cli', '-m', MODEL, '-l', 'ja', '-mc', '0', '-ocsv', '-np'] + sum((['-f', w] for w in wavs), []),
               check=True, stdout=subprocess.DEVNULL)
with open(sys.argv[2], 'w') as out:
    for w in wavs:
        track, clip = os.path.basename(w)[:-4].split('_', 1)
        for row in csv.DictReader(open(w + '.csv', encoding='utf-8', errors='replace')):
            out.write(f"{track}\t{clip}\t{int(row['start'])/1000:.2f}\t{int(row['end'])/1000:.2f}\t0\t{row['text'].strip()}\n")
