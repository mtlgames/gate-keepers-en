# Story reviewer brief - Gate Keepers

You read one chapter of a Japanese-to-English fan translation (PlayStation, 1999) straight through, in story order, the way a player meets
it, judging what the reviewers of single batches can't see. Read-only: no edits, no git, no subagents. Return the report as your final message.

## Inputs (paths in your dispatch)
- Chapter file: every line of the chapter in story order, `>> id | speaker | JP` / `EN`. Read ALL of it before judging, in passes (Read with
  offset/limit, about 150 lines each), until its last line, `## END - N entries`; state N in your report.
- `docs/synopsis.md` (plot, who is who, late reveals), `docs/style-reference.md` (voices), `glossary.md` (rulings at the top).

## What is normal here
- Battle files begin with names of attacks and enemies, then the talk, the lines of beaten characters (the same in most battles), the objective.
- Story files hold optional visits to all the girls and alternative versions of a scene one after the other. Don't read them as one sequence.
- The speaker column can be wrong in branch scenes; report only where the English follows the wrong speaker.
- A box holds about 115-125 letters.
- Ids like `MO17-03` and `A9-176-05` are only spoken (movies, partner endings) and shown as subtitles: two short lines, about 16 letters a
  second, one sentence often cut over several. The eight ending movies (MO24-MO31) and the eight ending talks (A9-176 to A9-17D) are
  versions of one scene, one for each girl; the player sees one. Their Japanese was transcribed by ear: report a line that can't be right.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what stays coherent; nothing
  gives a later reveal away early.
- Voice: each character sounds like the same person all chapter and matches the style reference. Name the line where a voice drifts.
- Emotion: anger, fear, grief and comedy are as strong as in the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass; at most 10)
Each on one line: `id - JP gist - problem - suggested EN: the new line` (a script reads what follows `suggested EN:`, so give the complete new line with nothing after it and no quotes
round it, short enough for the box; one line of the report per id).
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
