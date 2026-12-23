# Skill gotchas

One line each: the skill file it belongs in, then the fact.

- SKILL.md Step 0: `setup_repo.py --rom` pins one file; on a multi-disc game add the other discs' lines to `rom.sha1` by hand.
- graphics.md §Survey: draw a TIM with every palette, not only the first: three UI sheets here were black in palette 0 and held the save messages, chapter titles and disc-change text. Best palette per 32x32 block (highest contrast) shows them all on one sheet.
- graphics.md §Survey: keep the survey as a TSV with `none` rows, and test that its rows cover every image file once. It caught what a prose list had missed.
- pipeline.md §Recon: short strings (one or two kanji) sit in the PS1 small-data area ($gp, end of the data segment), far from the other text. Follow the pointer tables there; a sweep with a minimum length misses them.
- platform-ps1.md: `ffmpeg -f psxstr` after `str2352.py` plus `fps=1/3,tile` makes a contact sheet of every movie in seconds, without an emulator.
- SKILL.md Step 0: `doctor.py` takes one `--smoke` command and needs the hook committed first; a two-disc repo wraps it (`tools/doctor_check.py`) and boots the second disc beside it.
