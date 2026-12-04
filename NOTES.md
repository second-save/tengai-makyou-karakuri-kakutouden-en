# Tengai Makyou: Dennou Karakuri Kakutouden (PC-FX) — English subtitle hack notes

## Disc layout
| Track | Content |
|---|---|
| 01 | Audio ("don't play this in a CD player" warning) |
| 02 | Boot/program. 225-sector pregap in the .bin; `PC-FX:Hu_CD-ROM` header, program = 32 sectors loaded at 0x8000. Only text is the options menu (敵の腕前 / 勝利本数 / ボタン設定). |
| 03 | `FST` table: `opening.rtf` (stereo audio, 15-strip/240-line frames), `ending.rtf` (3 frames + 182 s audio) |
| 04–13 | One per character (`RTT` table `tr00`..`tr09`), ~43 clips each named `sNNxx` (e.g. s1001 = Ziria intro) |

All story/dialogue is **voiced FMV**: there is no dialogue text in the program, so subtitles have to be burned into the video.

## RTF clip
- Header on a sector boundary: `RTF\0` + name; index table from +0x30 up to the stream start:
  `(u16 size, u16 type)` pairs. Entry 0 `(10240,0)` = preload. Then per 30 Hz *tick*:
  a video entry (type 3 = frame stored in stream, type 0 = previous frame held, not stored)
  followed by audio entries `(526, ch)`. A `(0,0)` video entry mid-table is also a held tick (tracks 09/12).
- Stream = video frame blocks followed by 526-byte ADPCM chunks. ADPCM can contain a fake `FF FF` header
  (t04 s1011): a real frame's FF FF strip is always followed by an FF F8 strip (`rtf.is_frame`).
  `tools/check_split.py track.iso...` checks every clip's frame count against its index table (all 0 mismatches).
- Tick = 1052 samples @ 31468 Hz = 33.43 ms. Video is effectively ~20 fps (type 0 holds).

## Video (HuC6271 "Rainbow" JPEG-like strips) — `tools/rainbow.py`
- Frame = N strips of 256x16 (10 for fight clips = 160 lines, 15 for the opening).
  First strip `FF FF size` + 2x64 quant tables, the rest `FF F8 size`.
- **Block occupies exactly size+10 bytes** on disc (payload is byte-stuffed `FF 00`, then 8 zero bytes).
- 16 MCUs per strip: Y blocks in order TL, BL, TR, BR; then U, V (4:2:0). Fixed Huffman tables (from Mednafen).
- DC-Y code 0xF = null run (columns filled with the register colour: fight clips use cols 0-1 and 14-15 → 192 px visible picture).
- DC-Y code 0x10+s = quant scale: tables = base*s>>2, **state persists into later strips** until the next FF FF.
  The game's frames set s=0 in strip 0 → q=1 (near-lossless).
- IDCT = Mednafen jrevdct = 4x an orthonormal IDCT.
- Encoder round-trips original strips bit-exactly in content (size ±3 bytes due to the scale code).

## Audio — `tools/rtf.py`
KING ADPCM (Mednafen soundbox.cpp algorithm), **high nibble first**, predictor clamped to 15 bits, 31468 Hz.
Fight clips: mono, one chunk per tick. Opening: stereo (chunk types 1/2 alternate).

## Subtitle method — `tools/subpatch.py`
Decode the bottom 2 strips of each frame shown during a subtitle, alpha-composite the text,
re-encode with the smallest quant scale whose output fits the original payload, then zero-pad.
Offsets, size fields and the index table stay untouched, so streaming timing is unchanged.
`tools/rebuild_bin.py` writes the data back into the raw .bin and regenerates EDC/ECC
(checked against untouched original sectors).

## Title screen and options menu (track 02)
- Title = 15-strip Rainbow image at track-2 data offset 0x3465C (offsets after the 225-sector pregap).
  `tools/title_patch.py` engraves "FAR EAST OF EDEN / Cyber Karakuri Fighting Legend" in the stone band above 天外魔境 (rows 9-41).
  The bottom third is NOT free: the game draws 戦闘開始 / 流儀設定 / PUSH RUN BUTTON / copyright there as tiles (seen in Mednafen).
- Title/mode menu words (戦闘開始, 流儀設定, 勝ち抜き戦, 練習試合, 紅白試合) are VDC0 sprites: 64 cells packed at
  track-2 0x31310 (3325 bytes, format in `tools/vdcpack.py`: per-word 2 flag bits for low/high byte + XOR delta per plane,
  written straight to the VDC port by overlay routine 0x4294c). Each word = 96x16 = 3 sprites of 32x16 (cells c+16k, c+16k+1).
  `tools/title_menu.py` redraws them as START / OPTIONS / ARCADE / PRACTICE / TEAM BATTLE (colours 1 outline, 5 body); fits in 2621 bytes.
  Verified in Mednafen, title and mode select.
- `tools/opening_title.py` engraves the same English title on the last 79 frames of opening.rtf (cross-fade into the
  stone art, hold, fade-out), opacity following the stone art's brightness. Verified in Mednafen.
- `tools/opening_names.py t03_en.iso t03_en_names.iso` captions the 10 character name banners of the opening
  (frame ranges in the script; verified in Mednafen). Build track 03: opening_title.py → opening_names.py → `rebuild_bin.py orig03.bin t03_en_names.iso out.bin`.
- Build track 02: title_patch.py t02d.iso t02d_en.iso → title_menu.py t02d_en.iso t02d_en_spr.iso →
  menu_patch.py t02d_en_spr.iso t02d_en_menu.iso → options_head.py t02d_en_menu.iso t02d_en_opt.iso prev.png →
  select_names.py t02d_en_opt.iso t02d_en_sel.iso prev.png → fight_labels.py t02d_en_sel.iso t02d_en_fight.iso prev.png →
  credits_patch.py t02d_en_fight.iso t02d_en_credits.iso → `rebuild_bin.py orig02.bin t02d_en_credits.iso out.bin 225`.
- Fight labels (moves 攻撃 防御 回避 挑発 回復 技 術, results 勝利 圧勝 辛勝 引き分け 敗北 惨敗): two vdcpack mode-3 streams
  of 64 cells read back to back, results then moves, at track-2 0x237414 and 0x3473F4 (each after a 786-byte table).
  Label = sprites k, k+4 side by side; colours fill 1, edge 12, outline 15. The game reads the second stream where
  the first ends, so `fight_labels.py` repacks each to its exact length (`vdcpack.encode(..., size)` stores spare zero
  bytes explicitly). Shortening the stream, or decoding from the table before it, hangs the game at fight start.
  Moves verified in Mednafen (attract demo); results not yet seen.
- Attract demo: left idle, the title runs a CPU fight after ~150 s, so `mednafen -qtrecord out.mov disc.cue` records a
  fight with no input (kill with SIGTERM to finalize).
- Ending credits: ending overlay = track-2 0x1F2000 (u32 size 0x38C48, then code; RAM 0x40000). One credit line per
  u32 pointer in the table at 0x1F6E9C..0x1F71B0, into a pool of NUL-terminated Shift-JIS strings (0x1F4BD0..0x1F5333);
  a piece starting with '@@' continues the previous line ('@@©' and '@@㈱' live at RAM 0x451B4 / 0x451B9).
  `tools/credits_patch.py` rebuilds the pool in English and repoints the table (line count, so timing, unchanged);
  roles/names indented 2/6 full-width spaces instead of 4/8 to fit the bytes. Not seen in the emulator (needs a cleared game).
  Overlays start with a u32 size then `00 a8` (jr): track-2 sectors 0x42 0x4a 0x5a(title) 0x8a(options) 0xaa(select)
  0x2e4 0x304 0x364 0x3e4(ending) 0x464 0x484. How the boot program picks them was not found.
- Options menu: Shift-JIS lines ending in `\n\0`, one pointer per line, printed with "%s" into a text window;
  two copies (0x3E114 without the rounds line, 0x462E2 with it; button names Ⅰボタン.. at 0x40360 / 0x486C8).
  Font: full-width 12 px, half-width ASCII 8 px, so same-byte-length English wraps and scrolls the window (seen in
  Mednafen). `tools/menu_patch.py` rebuilds each line so options start at the original pixel columns, ends it early.
- Options heading 流儀設定 = 4 sprites 32x32 (cells 16j..16j+3) at x=64, vdcpack at track-2 0x47994
  (options overlay: track-2 0x45000 = RAM 0x40000). `tools/options_head.py` draws OPTIONS.
- No other dialogue/menu text exists as strings in the program.
- Player select (overlay track-2 0x55000 = RAM 0x40000): name plates = VDC1 sprite cells 256..511, vdcpack mode 1 at
  track-2 0x7C5B8 (found by matching a save state's VRAM; mode 1 = 8-word XOR planes, so a mode-3 search misses it).
  10 plates of 3 sprites 32x32, cell lists in `tools/select_names.py`. 対/VS emblem is on VDC0 (patterns 480-512), untouched.
- Save state reading: gzip; entries are <len byte><name><u32 size><data>: 'RAM' (2 MB), 'VRAM' x2 (VDC0, VDC1), 'SAT' x2.

## Tools
- `tools/rtf.py track.iso outdir` — dump every clip's audio to WAV
- `tools/transcribe.py audio_root out.tsv` — whisper.cpp (`brew install whisper-cpp`, model
  `~/.cache/whisper/ggml-large-v3-turbo-q8_0.bin`), all 467 clips in ~27 min → `work/transcript_ja_cpp.tsv`.
  (Python whisper turbo swaps on an 8 GB Mac; its MPS fp16 outputs garbage.) Turbo invents
  "ご視聴ありがとうございました" on music/grunt clips: ignore those. Names are often misheard: trust the announcer banners.
- `tools/subpatch.py track.iso subs.tsv out.iso` — burn subtitles (TSV: clip, start s, end s, text, `|` = newline)
- `tools/render_clip.py track.iso clip out.mp4` — preview a clip with audio
- `tools/rebuild_bin.py orig.bin patched.iso out.bin`
- `tools/extract.py in.bin out.iso` — raw 2352 → 2048 user data (track 02: skip 225 pregap sectors)

## Translation
`work/subs_tNN.tsv` per character track, all 10 done: 04 Ziria, 05 Sengoku Manjimaru, 06 Kabuki Danjuro, 07 Kinu (dog Shiro),
08 Tsunade, 09 Mantou, 10 Nekohime & Otama, 11 Kikugoro, 12 Golden Kanpie (黄金のカンピエ), 13 Yomi (Root Clan).
Per clip: x01 intro, ~x09-x14 win/lose quotes, s7x00/s8x00 announcer "This match goes to X!"; move shouts/grunts not subtitled.
Lines fit ~38 chars x 2 (checked against the font, max 188 px). `# REVIEW` comments mark unclear audio.
subpatch skips frames whose strips have no room (black fades); if any frame of a line has no room it raises the whole
line one strip (black bottom band, e.g. t11 s2401). A couple of 2-frame impact flashes stay unsubtitled.
`tools/sub_sheet.py track_en.iso subs.tsv out.png` = contact sheet of every subtitle line (`work/sheets/`).
Test disc: `build/test_disc/Tengai Makyou EN test.cue` (tracks 02-13 patched; 01 symlinked to the original).

## Open items
- Mednafen (BIOS present since 2026-11-30): test disc boots, opening, title (English title OK) and demo fight play fine.
  In-fight subtitles not yet seen in the emulator: reaching a fight needs input, and scripts can't send keys
  without macOS Accessibility permission. Record with `mednafen -qtrecord out.mov -qtrecord.vcodec png <cue>`.
  VRAM/RAM inspection: run with `-autosave 1`, quit with SIGINT, read the gzip state in ~/.mednafen/mcs (sections
  VDC0/VDC1 VRAM+SAT, MAIN RAM, KING KRAM, VCE palette). Note command-line settings persist into mednafen.cfg.
  `tools/v810dis.py file off len base` = minimal V810 disassembler (title overlay lives at RAM 0x40000 = track-2 0x2D000).
- Is the null-colour side area visible on screen? If so, subtitles could use the full 256 px width.
- Whisper transcripts need human review before translation.
- Opening song lyrics (stereo track 3) and the options menu are optional extras.

Options screen and player-select name plates in English: verified in Mednafen by the user (2026-12-03).
Cat is always "Otama" (user decision 2026-12-03).
