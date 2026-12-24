# Gate Keepers English translation

Unofficial English fan translation of **Gate Keepers** (PlayStation, 2 discs, Kadokawa Shoten / ESP, 1999): the source
text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Story, choices, battle dialogue | Translated |
| Menus, help, techniques, places, system messages | Translated |
| Title cards, signs, name tags, other pictures with text | Translated; tags and marks of a few pixels stay as they are |
| Movies | English subtitles for all speech; titles and captions in the picture translated |
| Partner endings (voice only) | English subtitles |
| Name entry | Latin letters, five at most for each part of the name |
| Option mode: movies, album, songs with their words, chronicle | Translated |
| Credits | Romanized |
| Songs in the opening and ending | Not subtitled; their words stand in the option mode |
| Voices | Japanese |

Tested in PCSX-Redux with a Japanese BIOS: every scene and text was shown and compared with the original, and every chapter
and the ending were played by AI playtesters, with a cheat that shortens the battles. Not tested on a real console.

Known issues: ten staff names in the credits and a few movie lines understood by ear are best guesses; some street signs inside
the movies stay Japanese; a second Chronicle episode opened right after one was read can leave a black screen, as on the
Japanese disc (both seen in the emulator). See also [Issues](../../issues).

## The discs it needs

| Disc (Japan), one MODE2/2352 track | Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|---|
| Disc 1, SLPS-02246 | 628,400,304 bytes | `B009BF54` | `9bd423ada898539e424b39421808d4a7` | `4d807bba6664c51d0db49542672d7c4e562136bd` |
| Disc 2, SLPS-02247 | 673,967,952 bytes | `BD926445` | `757e9500ae79831a116a52616679e925` | `f5d98d6362d66060f997a2d38038d73783145830` |

Start from a fresh boot, never from an old savestate: it holds the old text and code. Memory card saves of the Japanese version
load, but the player's name in them stays Japanese.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `voice/`, `gfx/` | Subtitles of what is only spoken; the redrawn pictures, one module a group. |
| `glossary.md` | Binding names, terms and style rules. |
| `build.py`, `asm/`, `tools/` | Build chain: extract, insert, the English text engine, lint, emulator QA, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/gate-keepers-en
cd gate-keepers-en
# copy your dumps to rom/ (the build refuses any other dump, see rom.sha1):
#   Gate Keepers (Japan) (Disc 1).bin  628400304 bytes, SHA-1 4d807bba6664c51d0db49542672d7c4e562136bd
#   Gate Keepers (Japan) (Disc 2).bin  673967952 bytes, SHA-1 f5d98d6362d66060f997a2d38038d73783145830
python -X utf8 build.py                                # -> build/gatekeepers_en_disc1.cue, _disc2.cue
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is its owners' and is included only so
the translation can be checked against it. Gate Keepers is (c) 1998 GONZO, (c) 1999 Kadokawa Shoten / ESP; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
