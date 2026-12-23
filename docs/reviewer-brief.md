# Translation reviewer brief - Gate Keepers

You review some batches of a Japanese-to-English fan translation (PlayStation, 1999; a school comedy and hero adventure set in 1969).
Read-only: no edits, no git, no subagents. The check tool already enforced ids, codes, width and glossary spellings: judge the
translation. Return the report as your final message; the controller saves it.

## Inputs (paths in your dispatch)
- Pairs file: every translated entry as `>> id | JP` / `EN`, with neighbours as context. Read ALL of it, in passes (Read with offset/limit,
  about 150 lines each), until its last line, `## END - N entries`; state N in your report.
- `docs/style-reference.md` (voices), `glossary.md` (rulings at the top), `docs/synopsis.md` (plot, late reveals).

## What is normal here
- A box holds about 115-125 letters, a battle line somewhat less. English that condenses padding and repetition is right; a lost fact, joke
  or feeling is not. `[nl]` in the Japanese is only a line break; the build breaks the English lines.
- The pairs file has no speakers: tell them by the words (オレ = Shun; 隊長, 先輩, タイチョさん, リーダー = somebody speaking to him). The lines of
  several girls can stand one after another as alternatives; a sudden change of topic is a new scene.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the Japanese and say what it means.
- Consistency: glossary names; forms of address; the same phrase the same way.
- Jokes and wordplay that lost their punch; abbreviations; phrases that read awkwardly in English; slang newer than the sixties.
- Voice, against each speaker's row in the style reference. A line normalised into neutral prose is a fault; so is dialect piled up until it is
  hard to read or mocks the speaker.
- Late reveals hinted at more strongly than the Japanese does.

## Report
### Issues
#### Critical (meaning reversed, broken grammar round a name code, wrong speaker)
#### Important (clear mistranslation, inconsistency, voice flattened, joke dead)
#### Minor (style: these wait for one polish pass; at most 15, the most useful ones)
Each on one line: `id - JP gist - problem - suggested EN: the new line` (a script reads what follows `suggested EN:`, so give the complete new line with nothing after it and no quotes
round it, short enough for the box; one line of the report per id).
### Assessment
Approved | Needs fixes - one sentence why.
