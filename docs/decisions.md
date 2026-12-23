# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D9 are the user's standing answers for unattended runs, given at the start of the project.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-24 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western name order (given name first). |
| D2 | 2026-12-24 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-24 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-24 | Abbreviations | engine work first (default), abbreviate | Not asked; the skill's default applies: full names and terms, engine work before shortening. |
| D5 | 2026-12-24 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version. |
| D6 | 2026-12-24 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through every checkpoint. |
| D7 | 2026-12-24 | Existing saves, cards or savestates | - | None provided; build the debug tool as usual. |
| D8 | 2026-12-24 | Review agent | claude, codex, opencode, antigravity | `claude:claude-opus-5-6:high`, run with the skill's `scripts/review_agent.py`. |
| D9 | 2026-12-24 | Publishing | - | Commits are pushed to main. Never `gh release create`, never change the repo's visibility; the run ends at a built and verified release zip. |
| D10 | 2026-12-24 | Source of the official names (the agent's default under D2, not asked) | anime release names, literal | Two web searches found no earlier English patch of the game. Names follow the English anime release as listed on Wikipedia; `glossary.md` marks two to check (June/Jun, Machine General/Kaiser Kikai). |
| D11 | 2026-12-24 | Signs in scenery (the agent's default under D5, not asked) | redraw all, readable ones only | Redraw every sign that can be read in the original. Marks too small to read stay as they are. Company logos stay. |
| D12 | 2026-12-24 | Drawing English (the agent's default, not asked) | full-width letters, fixed 6 px letters, proportional font | Proportional letters drawn for this project, in the game's own text sprites (`docs/re/font-engine.md`): 14-17 letters where the Japanese has six characters, 45 or so in a story line. |
| D13 | 2026-12-24 | Names and places over 72 pixels (the agent's default under D4, not asked) | widen, abbreviate, reword | Reword, never abbreviate: "Kasumigaseki", "Ballpark", "Command Post". The boxes of speakers, places, commands, unit names and techniques stay at six cells, because their sprites stand between others without a gap. |
| D14 | 2026-12-24 | Dates and birthdays (the agent's default, not asked) | Showa years, Western years | Western: "Apr 21, 1969". The game says 昭和44年4月21日. |
| D15 | 2026-12-24 | Entering a name (the agent's default under D1, not asked) | surname first as in the game, given name first | Given name first wherever the name is shown or stored. The entry screen keeps the game's field order, each field labelled ("Last:", "First:"; its prompts use the same two words). Five letters for each part, as many as the screen has places; the pages show A-Z and a-z. |
| D16 | 2026-12-24 | Memory card titles (the agent's default, not asked) | half-width, full-width | Full-width letters: the console's own card screen shows the title and has no other kind. |
| D17 | 2026-12-24 | Two names with several English spellings (the agent's default, not asked) | June / Jun; Machine General / Kaiser Kikai | June Thunders. Kaiser Kikai everywhere: "Machine General" is 78 px wide, name plates have 72, and one name in talk and another on the plate would confuse; it also stands well beside Count Akuma. |
| D19 | 2026-12-24 | Specs' leering lines about Fei, who is twelve (1170A46, 11709AB) and the like (the agent's default, not asked) | word for word, softened | Softened to an innocent crush; the scene works the same. Nothing sexual is said about the children in the squad anywhere. |
| D18 | 2026-12-24 | Titles with honorifics (the agent's default under D1, not asked) | Mr. Captain, Captain-san | Honorifics stay after titles too: Captain-san, Secretary-san; 先輩 = Senpai, Specs' lisp = Shenpai, Fei's タイチョさん = Cap'n-san. |
| D20 | 2026-12-24 | Names in the staff roll and opening (the agent's default under D3, not asked) | leave unsure ones in Japanese, romanize all | All romanized. Best guesses, from the characters alone: T. Shimohitojiri, Kuga Nate, Mitaka Nakazawa, Tomoyuki Ho, Makoto Inoie, Takashi Sai, Yudai Kisan, Akinobu Kuroda, Koji Fuefuki, Choonsoku. |
| D21 | 2026-12-24 | Song titles (the agent's default, not asked) | romanized, translated | Translated, the same in the option mode, the roll and the lyrics: glossary, Songs. |
| D22 | 2026-12-24 | Name tags and signs in pictures (the agent's default under D11, not asked) | all, large ones | Gym shirts and wide tags in English. Tags of a few pixels or half covered stay, as do the world map's 3-pixel captions; each reason stands at the top of `gfx/tags.py`, `sheets.py`, `scenery.py`, `maps.py`. |
| D23 | 2026-12-24 | Text in the movies (the agent's default under D3 and D5, not asked) | subtitles below, replace | Replaced in the picture: credits, logo and captions of MO00, MO01, MO05, MO19, MO32 (`tools/movietext.py`). Book spines, street signs and the plan of the base's lifts in the opening stay. |
| D24 | 2026-12-24 | What is only spoken (the skill's default for voiced movies, not asked) | nothing, movies, movies and endings, everything | English subtitles for every spoken line of the movies and the eight partner endings (`voice/lines.json`). None for the opening song (its words stand in option mode's lyrics), the album members repeating a menu entry aloud (`OPT_XA.XA`: the entry is on the screen in English), laughs, shouts without words and cries in battle. The English radio talk in the prologue is subtitled with the words the soldiers say, not from the Japanese subtitles. |
| D25 | 2026-12-24 | How English gets into the movies (the agent's choice, not asked) | code all movies again with the subtitles in the picture, draw them while playing | Speech: drawn by the game while it plays, white letters with a black edge at the foot of the picture, so 26 movies stay as they are and the patch small. Text that is in the picture (D23): only the 8x8 blocks it touches are coded again; every other pixel is the original's (`docs/re/voice.md`). |
