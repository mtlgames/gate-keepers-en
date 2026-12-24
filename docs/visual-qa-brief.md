# Visual-QA reviewer brief - Gate Keepers (PS1)

You review contact sheets from the English build's QA tour and give each one a verdict. Read-only on everything except your
one verdict file: no edits to the repo, no git, no subagents.

## Inputs
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- `glossary.md` for the spelling of names and terms.

## Judge
How the sheets are made (`tools/tour.py`). Every tile has a small white label above it: name it in an issue.
- `scene_*`, `gallery_backgrounds`, `gallery_portraits`, `movie_*`: pairs, **our English build on the left, the Japanese original on
  the right**. Two shots of a pair can be some frames apart (a movie, a cursor, a moving unit, a fade): not an issue.
  A tile with one picture only has no original.
- `talk_*`: message boxes only, one tile for each text. In battles the box shows the line before the one the label names.
- `names`: the attack banner, then the enemy's unit window; `gallery_speakers`: the name plate only, its box holds "..".
- `stress`: the widest and the shortest names a player can enter ("WWWWW WWWWW", "A B"), level 99 and 1.
- `subtitles`: spoken lines, drawn over the movie. `staff_roll`: pages of the credits.

An `issue` is any of:
- Japanese still visible in our picture where the original has text that can be read;
- text overflowing a box, clipped by a frame, or running off the screen;
- text off-centre where the original centres it: an option in its box, a label, a title card;
- garbage tiles, wrong or missing letters, a stroke or stray pixels across letters, left-over parts of Japanese characters;
- broken line breaks: a word split over two lines, a text that ends in the middle of a sentence where the next tile does not go on;
- an empty box where text belongs;
- a cursor or icon that covers a letter, two choices on one line, text left over from the screen before;
- a name that differs from `glossary.md`, a typing mistake, wrong grammar;
- a redrawn picture or sign that is worse to read than the original, or lies outside its sign or panel.

A defect that repeats is an `issue` on every sheet it shows on. "Looks systematic", "minor" or "nit" is never a reason for `ok`.

Standing non-bugs, `ok`:
- text still typing out, a box in the middle of a fade, a cursor caught while it blinks, a scene still loading;
- anything that is the same in the original's picture, English words of the original included (ACTION, MOVE, UNIT, MAP, KEY,
  BLOCK, NEW GAME, PUSH START, A.E.G.I.S.), and black borders, or a strip of another picture at the screen's edge;
- signs, posters, name tags and book spines too small or too blurred to read in the original too; company logos (Kadokawa,
  GONZO); the few pixels of a name tag that is half covered;
- unchanged street signs in the movies, and the plan of the base's lifts in the opening;
- names, places, commands and techniques are never abbreviated, so some are worded anew ("Ballpark", "Command Post");
- given name first; honorifics stay (-san, -kun, Senpai); Fei says "Cap'n-san", Specs says "Shenpai";
- dates are Western years (昭和44年 = 1969);
- in `talk_*`: the wrong name on the plate, or a sudden change of subject. The test plays every text of a scene in the order
  of the file, all answers of a choice and all branches in a row, so the plate can still show the speaker of another branch;
- in `talk_battle_*`: "Revised mission", "No change of plan", "No change", "Ah" and a lone "..." are the whole text: the
  Japanese has the same short stand-ins (変更後の作戦, あ, 。);
- the machine voice of Photon Brain, broken by commas in the middle of words as in the Japanese ("IN, TRUDERS");
- "Thomas Clork" and "Noda Films. Inc." in the credits: written so in the original's own Latin letters; the initials
  "T. Shimohitojiri" and "T. Nishimura"; the left column of the credits starts further left than the original's, because full names are wider;
- name tags on uniforms that still have a few Japanese pixels: the tag is too narrow for the English surname (D22);
- the place "Main Stadium" and "Kasumigaseki": the plate has 72 pixels, the full names need more;
- the short "4" beside "Move Points", drawn the same on the Japanese disc; the red claw at the top edge of MO19, f003120;
- the label "Height" standing two or three pixels higher than the number beside it (its g needs the room below);
- the map on the wall in MO19 (多摩方面) and other signs inside moving pictures (D23); faint smudges for some frames where
  Japanese captions were taken out of a movie;
- Francine's muddled idioms ("fit as a fiddler") and one "ze" in a line; "the captain" in small letters where it isn't a
  form of address; choices that are whole sentences with a full stop;
- short months ("Mar 2, 1970"): the longest date fills the plate, so "May 30, 1969" has narrower gaps; the date's first letter
  close to the plate's corner, as in the original;
- in `talk_*`: an empty box, or one with only the name, right after a tile of the same text: the portrait is changing;
- a line that ends just under the shield icon, as long as every pixel of the last letter shows;
- the tail of a g, j, p, q or y that touches the top of a capital in the line below (lines are 12 pixels apart): look for the
  letter it belongs to before calling it a stray mark;
- choices without a full stop (the Japanese has none), "B-But" beside "b-but", "senpai" as a common word in small letters,
  Specs' "-senpai" behind a full name (the Japanese has the plain word there), Yukino's pauses ("Ghosts, of the past?");
- "Early M16", "Kimono Hem" and "Robo Punch" at the left end of the attack banner, "No entry" and the places at the left
  end of the MAP plate: the original's start there too;
- the title cards "Skyscraper Clash!!" and "Knock 'em Out of the Park!!": the second line further right, as in the original;
- "None" as Ruriko's whole text in battle 1 (なし); Specs' plain "Senpai" (先輩 in the Japanese, his "Shenpai" is しぇんぱい);
- small captions on the plans of the jet and the battleship that are Latin letters in the original too ("J79");
- "AEGIS" without dots and shortened wording on signs, cards and labels, where the room is that of a few characters;
- letters of a sign on a map that lose a pixel to the slant of the wall (GONZO BOOKS, TAMA BUS, SPOVITAN D); surnames on gym
  shirts in narrow, dense letters (IKUSAWA, SAKIMORI): two characters wide in the original;
- a subtitle close under a credit line, as long as both can be read; "Please enter one." left in the oval, as in the original;
- road markings seen from behind (STOP), captions of three pixels on the red world map, name tags inside movies (D22, D23);
- "Shun Ukiya" as the speaker in tests of names, portraits and backgrounds, and place names that don't belong to
  the background there: the test pages through both lists;
- in `stress`: letters cut off at the right end of a name of ten W only. Anything else there is an issue.

## Verdicts
One line per id: `id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
