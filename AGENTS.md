# Gate Keepers (PS1, 2 discs) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json); `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Build:    `python -X utf8 build.py`        -> build/gatekeepers_en_disc1.cue, build/gatekeepers_en_disc2.cue (checks the dumps against `rom.sha1` first); `--marker` -> build/marker_disc1|2.cue, every text shows its id
- Boxes:    `python -X utf8 tools/boxcheck.py` (limits of every text group against `docs/boxes.tsv`; `--boot` also builds and boots the marker discs); messages against the font, pixel by pixel: `tools/debug/boxpixels.py`
- Check:    `python -X utf8 tools/check.py`  (dump hashes + tests + lint; the pre-commit hook runs this; needs `pip install pytest numpy pillow`)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/gatekeepers_en_disc1.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke` (and disc 2; the originals: `python -X utf8 tools/doctor_check.py`)
- Any scene, text or save from a cold boot (`--build` = our build, `--marker` = the marker discs; how: top of each file; never ask the user for a save):
  - Scenes: `python -X utf8 tools/debug/scenes.py` (all, with states and shots in `work/states/`); one: `emu.py CUE --out DIR --script tools/debug/warp.lua --var "SCENE='story_05'" --var STOP=1 --frames 9000`
  - Text: `python -X utf8 tools/debug/viewer.py show 1010161 2010014 800101D4` (story, battle, program string), `all`; saves: `tools/debug/save.py`
- Release:  `python -X utf8 tools/release.py --version X.Y` (builds, runs every check, patches, `release/*.zip`; `--force` makes a version again; never publish without the user). Japanese left on the discs: `tools/jpleft.py`, kept on purpose: `docs/jp_kept.tsv`
- Playtest: `docs/playtester-brief.md`; start at any story: `python -X utf8 tools/debug/playstart.py 14`, cheats `tools/debug/cheat.lua`; findings: `docs/bugs.md`
- Pictures: `python -X utf8 tools/gfx.py` (draws every group of `gfx/`, checks the survey; `show 0/8` = original beside English); movies: `tools/movietext.py`, back into the STR: `tools/strmovie.py [check]`; see them in the game: `python -X utf8 tools/debug/look.py SCENE... [--disc 2]`
- Speech:   `python -X utf8 tools/subs.py show MO17` (the subtitles of `voice/lines.json`; without arguments: the check); in the game: `tools/debug/subcheck.py [MO17]`, staff roll: `tools/debug/rollcheck.py`; how: `docs/re/voice.md`
- Phase 7:  `python -X utf8 tools/check_insert.py` (texts, boxes, pictures, speech, titles in the source, and `tools/built.py`: both discs in `build/` are exactly what the source gives, so build first; `docs/ranges.tsv` = all the build may change)
- Phase 8:  `python -X utf8 tools/tour.py run` (every scene, text, name, movie on both discs beside the original; only what changed), `sheets` (contact sheets, one `qa_gate.py` manifest a disc in `work/qa/disc1|2/`), then `tools/check_qa.py` (all of phase 8; its `tools/qa_all.py` merges both discs' records into `work/qa/manifest.tsv` + `work/qa/verdicts`, the gate the harness checks: never edit those by hand). Reviews: `vqa.py` with `docs/visual-qa-brief.md`
- Clean:    `python -X utf8 "$(python tools/skill.py)/scripts/clean.py"` (lists rebuildable/downloadable files; `--yes` deletes)
- Fresh clone: `git config core.hooksPath tools/hooks`, then the skill's `scripts/fetch_emu.py` for each of `pcsx psx-bios mkpsxiso armips xdelta3`

## Paths
- Original discs: `rom/Gate Keepers (Japan) (Disc 1|2).bin/.cue` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`).
- Emulator: this repo's own PCSX-Redux in `tools/pcsx/` (build `qa-2`, URL in its `SOURCE.txt`; gitignored), BIOS `tools/bios/scph5500.bin`. Disc tools: `tools/mkpsxiso/` (v2.30), `tools/armips/` (v0.11.0), `tools/xdelta3/` (v3.1.0). Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/` (JSON, `jp` beside `en`; `python -X utf8 tools/extract.py` rewrites it and keeps the English). Codec and codes: `tools/gktext.py`; English engine `asm/text.asm`, encoder `tools/entext.py`, insertion `tools/insert.py` (`docs/re/font-engine.md`). Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Never run `gh release create` or change the repo's visibility: the unattended run ends at a verified release zip.
- NEW GAME on disc 2 stops the emulator with an exception (pc 800A7CF0) at the "DISC" message: reach disc 2 scenes by save or warp (`docs/re/engine.md`).

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
