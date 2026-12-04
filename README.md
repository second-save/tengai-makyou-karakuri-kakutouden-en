# Tengai Makyou: Dennou Karakuri Kakutouden — English patch (PC-FX)

English subtitles and menus for **天外魔境 電脳絡繰格闘伝** (*Far East of Eden: Cyber Karakuri Fighting Legend*,
Hudson Soft, 1995), the full-motion-video fighting game for the NEC PC-FX.

All of the game's dialogue is voiced FMV, so the translation is burned straight into the video as subtitles.
The original Japanese voices are untouched.

| Opening | Title |
|---|---|
| ![Opening banners](docs/opening_banners.gif) | ![Title screen](docs/title.gif) |

| Fights | Character intros and win quotes |
|---|---|
| ![Fight move labels](docs/fight.gif) | ![Ziria intro](docs/sub_ziria.gif) |

## What's translated

- **Every character's FMV:** intros, win and loss quotes, and the announcer, for all 10 fighters.
- **Opening movie:** each character's name is captioned under their banner. The banners themselves are kept.
- **Title screen:** *Far East of Eden — Cyber Karakuri Fighting Legend* is engraved over the stone art, which fades in
  with the title as in the original.
- **Menus:** Start, Options, Arcade, Practice and Team Battle, and the whole Options screen.
- **Player select:** every name plate.
- **Fights:** the move labels that pop up over each fighter (Attack, Guard, Dodge, Taunt, Recover, Special, Magic)
  and the round results (Victory, Great Win, Close Win, Draw, Defeat, Routed).
  The 天外魔境 plaque above the fight is the game's logo and is kept.
- **Ending credits:** cast and staff, with the names romanized (given name first).

自来也 is written Ziria, his official English name.

## Screenshots

| | |
|---|---|
| ![Title](docs/title.png) | ![Mode select](docs/mode_select.png) |
| ![Player select](docs/player_select.png) | ![VS screen](docs/vs_screen.png) |
| ![Fight intro with subtitle](docs/fight_intro_sub.png) | ![Fight quote with subtitle](docs/fight_quote_sub.png) |
| ![Opening, Ziria](docs/opening_ziria.png) | ![Opening, Sengoku Manjimaru](docs/opening_sengoku.png) |
| ![Opening, Nekohime & Otama](docs/opening_nekohime.png) | |
| ![Fight: Guard / Special](docs/fight_guard_special.png) | ![Fight: Attack / Guard](docs/fight_attack_guard.png) |
| ![Ziria intro](docs/sub_ziria.png) | ![Ziria win quote](docs/sub_ziria_win.png) |
| ![Nekohime intro](docs/sub_nekohime.png) | ![Nekohime intro GIF](docs/sub_nekohime.gif) |

The title, menus, opening and fight shots were captured in Mednafen. The character scenes are rendered from the patched disc's video data.

## Applying the patch

You need your own copy of the game as the Redump-style **cue/bin set** (13 tracks):

```
Tengai Makyou - Dennou Karakuri Kakutouden (Japan).cue
Tengai Makyou - Dennou Karakuri Kakutouden (Japan) (Track 01).bin
...
Tengai Makyou - Dennou Karakuri Kakutouden (Japan) (Track 13).bin
```

Download the patch zip from [Releases](../../releases). It contains one xdelta patch per track (02 to 13). Track 01 is unchanged.

- **macOS / Linux:** install xdelta3 (`brew install xdelta` or `apt install xdelta3`), then run
  `./apply.sh "/path/to/your/game folder"`.
- **Windows:** put `xdelta3.exe` next to `apply.bat`, then run `apply.bat "C:\path\to\your\game folder"`.
  Alternatively, apply each `Track NN.xdelta` to the matching `.bin` with Delta Patcher.

The patched game is written to `Tengai Makyou - Dennou Karakuri Kakutouden (English)/`. Open its `.cue` in your emulator.

SHA-1 of the original tracks the patches expect:

| Track | SHA-1 |
|---|---|
| Track 01 | `bf8c92c5f578e74fc27e1ed808f6a0069669415e` |
| Track 02 | `4d82f15292cbdacb2a11c57774fb448c5ca1e28b` |
| Track 03 | `44fa7157843531706f9c6e99733bd1c21144742e` |
| Track 04 | `0a8ca79512747fba5ceb4e0c707e9bd50e9bdd36` |
| Track 05 | `acef1fc977ffb477e56a473cb6752a87c2cc6e86` |
| Track 06 | `c791b7c06d66a7cd2e156afe3dbc825f7f74f7a6` |
| Track 07 | `06c074183308d447f83c595eeb3aa0107c777509` |
| Track 08 | `3c4e21d1b172e2499e10f8c374fa8be1ea504aef` |
| Track 09 | `63e82c218ee5c23c8ab1e2c48b9cf37493eecb77` |
| Track 10 | `8f15bc3e3cbf52d5e3d331b8c6d2ac6feac3e1f8` |
| Track 11 | `7b0628ad6d5ddcac1d147af9477e621eaa2a912a` |
| Track 12 | `3c9ca7d7a2039ae624b0e91a036339ed26e5c620` |
| Track 13 | `3d3b41911326268ce4a5293617471e19f9442b28` |

## Playing

Tested in [Mednafen](https://mednafen.github.io/) 1.32.1, which needs the PC-FX BIOS (`pcfx.rom`) in its firmware folder.
Mednafen puts the PC-FX buttons on the numeric keypad by default. On a keyboard without one, remap them with
Alt+Shift+1 in the emulator, or edit the `pcfx.input.port1.gamepad.*` lines in `mednafen.cfg`.

## Known limitations

- The round call at the start of each round (一本目, "first round") is still in Japanese.
- The ending credits have not been seen in the emulator yet (it takes a cleared game). Some name readings are
  unconfirmed and marked `# REVIEW` in `tools/credits_patch.py`.
- The round result labels (Victory, Defeat...) have not been seen in the emulator yet; the move labels have.
- A few lines were translated from unclear audio. They are marked `# REVIEW` in `work/subs_*.tsv`, and corrections are welcome.
- Shouts and grunts during moves are not subtitled.

## How it was made

`NOTES.md` documents the disc layout, the RTF movie container, the HuC6271 "Rainbow" video codec, the ADPCM audio and
the graphics packer the menus use. The Python tools in `tools/` decode and re-encode all of them:

- `subpatch.py` burns subtitles into the video, re-encoding only the affected strips into the space the originals used.
  The timing and the disc layout stay the same.
- `opening_title.py` and `opening_names.py` engrave the title and caption the opening movie.
- `title_patch.py`, `title_menu.py`, `menu_patch.py`, `options_head.py`, `select_names.py` and `fight_labels.py`
  handle the title, menus, Options screen, name plates and fight labels; `credits_patch.py` the ending credits.
- `rebuild_bin.py` writes the data back into the raw `.bin` and regenerates the EDC/ECC.

The translations live in `work/subs_t04.tsv` to `work/subs_t13.tsv`, one file per character track. Each line gives the
clip, the start and end times, and the text.

No game data is included in this repository.

## License

The tools, notes and translation are released under the [MIT License](LICENSE). Tengai Makyou: Dennou Karakuri Kakutouden is © Hudson Soft / Red; this project contains no game data.
