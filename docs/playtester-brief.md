# Playtester brief - Gate Keepers (PS1, 2 discs)

You play the English build turn by turn and report what a player would trip over. Play only: no edits to the repo, no git, no
subagents, no build. The moment you find an issue, append its line (format under Report) to `SESSION/report.md` with your
file-write tool; at the end return the whole report as your final message. If the write is refused, don't retry: go on and
return the report.

## Inputs (in your dispatch)
A session dir of your own, a start (`work/playtest/start/sNN` = story NN just loaded from a save, or a cold boot), a goal, a budget
of calls. `glossary.md` has the names (read it in parts, 60 lines at a time). `docs/synopsis.md` tells each chapter (read only
yours). A tool may answer a long output with a stub: read files in parts. `docs/bugs.md`: known bugs, don't report them again.

## The loop (bash, from the repo root)
```
SK=$(python tools/skill.py); P="python -X utf8 $SK/scripts/play.py work/playtest/<you>"
# once; disc 1 up to story 25, disc 2 from story 26 on:
$P --rom build/gatekeepers_en_disc1.cue --sav work/playtest/start/s05.mcd --state work/playtest/start/s05.sstate \
   --bios tools/bios/scph5500.bin --script tools/debug/cheat.lua --var GOD=1 --var WEAK=1 --var WIN=1 --wait 30
$P circle --wait 200                                              # one press; prints the shot: read it, then decide
$P $(printf 'circle %.0s' $(seq 24)) --gap 240 --every 240        # talk: 24 pages, two contact sheets of 12 shots each
$P --back 1                                                       # undo a call (wrong choice)
```
Set SK and P again in every call. Never read a picture in the same batch as the command that makes it.
- **circle** confirms and turns pages, **cross** cancels, **start** opens the battle menu (Objective, Members, End Phase), **select**
  shows help for the marked entry. Leave 40 frames or more between presses, or they get lost.
- **Talk:** a line of three rows types for up to 240 frames; a press meanwhile completes it. Batches of 24 with `--gap 240 --every 240`
  show every page whole. Read the pages: do the lines answer each other, is the speaker right, does the picture fit?
- **Story menus:** ACTION (Talk / Go), then who or where; and two answers in the message box. A batch of circles picks the
  first entry, which is fine for most; **stop at a few**, choose the other entry, and judge whether the answer fits the choice.
  Visits to the girls are many: play some, and leave by Go.
- **Before a battle:** a save screen ("Save?": say Yes, save to a file once, then cross and answer "Resume the game?"),
  the choice of who goes (circle on two girls), the chapter card, a banner, talk.
- **Battle:** the cursor stands on a unit; circle opens Move / Action / Radio / Wait / Status. Action needs an open gate for gate
  skills (Open). Each of the first two turns: move somebody, attack somebody if one is near, open Status and the technique list
  once, read the help (select), end the phase and watch the enemy's. **The cheat is on**: your party can't lose HP, every
  enemy falls to one hit, and **L2 and R2 held together (`l2+r2*20`) win the battle at once**, when no talk is open. Use it after
  two turns or so, and in every battle where you have seen the menus already after its opening talk and one attack. A jump
  in the talk after such a win (nobody mentions the fight's end) comes from the cheat, not from the game.
- Stuck (the same screen three times): cross, start, `--back`, another way. Say so if a player would be stuck too.

## Watch for
- Japanese on the screen; garbage or missing letters; text cut off, over its box, over another text; an empty box; a line
  that stops in the middle of a sentence and doesn't go on.
- English that reads wrong: typing mistakes, a name not as in the glossary, a label that doesn't say what the entry does, an
  answer that doesn't fit the choice, a line that contradicts the one before.
- Freezes, black screens that stay, a cursor or button that does nothing, a wrong or missing sound of the flow (a scene twice).

**Fine as it is:** everything in the list "Standing non-bugs" of `docs/visual-qa-brief.md` (read lines 33-73 first). Also: members who
have joined but say little (the start saves are edited: levels, friendship and past visits are made up, so a girl may call
something "last time" that you didn't play), a strip of another picture at the right edge of battle screens, the title's "15"
beside file 1 in the save list (it goes round).

## Report
### Route
What you reached, calls used, last step.
### Issues
Most severe first, one line each: `- [ ] step NNNN - severity - screen - what is wrong - "the text as shown"`. The step is the one whose
shot shows it. Severity: blocker (freeze, can't go on), text (Japanese, overflow, garbage, wrong name), wording (reads badly,
misleads). Nothing found is a good report too: don't pad it.
### Notes
Controls and screens that the next playtester should know.
