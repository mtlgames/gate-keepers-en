# Skill gotchas

One line each: the skill file it belongs in, then the fact.

- SKILL.md Step 0: `setup_repo.py --rom` pins one file; on a multi-disc game add the other discs' lines to `rom.sha1` by hand.
- SKILL.md Step 0: `doctor.py` takes one `--smoke` command and needs the hook committed first; a two-disc repo wraps it (`tools/doctor_check.py`) and boots the second disc beside it.
