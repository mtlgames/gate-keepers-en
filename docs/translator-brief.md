# Translator brief - Gate Keepers (PlayStation, 1999)

You translate part of the Japanese script of Gate Keepers into English for a fan patch: a school comedy and hero adventure of
1969, told in dialogue boxes, with tactical battles. The hero is Shun Ukiya, captain of a squad of girls with superpowers.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next.
Do all translation yourself; do not dispatch subagents. Edit nothing but your own `.out.tsv` files.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut.

## Read first
1. `docs/style-reference.md` - character voices and approved example pairs. Match this voice.
2. `glossary.md` - rulings, style rules and running phrases at the top and end; `build/terms_<batch>.txt` has the names of your batch.
3. `docs/synopsis.md` - who is who, late reveals, and the chapter of your batch. Don't give a reveal away early.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>kind<TAB>limit<TAB>Japanese`. `[nl]` parts the lines of one box: translate the box as one utterance.
limit is the number of letters that fit, an estimate for all lines together (for `choice`: one answer). Lines are in story order; use
neighbours for context. **The speaker column can be wrong** in branch scenes: judge by the words (オレ = Shun).
Kinds: message and talk = dialogue; choice = answers the player picks, parted by `[opt]`, keep their number and order; retreat = a
character's line when beaten; objective = the mission window; technique help and command help = help boxes of four short lines.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Straight quotes, `...`, `--`; also ○ × △ □ ♪ ♥ ° exist, no other special letters.
**The build breaks the lines.** Write plain sentences and `[nl]` only where a line must end (a list, a poem's verses).

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK. Test one line with
`python -X utf8 tools/batches.py fit --id ID "text"`. "4 lines, the box shows 3" means: shorten by that much.
A glossary complaint can be a false hit; then choose a wording that has the term anyway, or report it as `UNSURE`.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt wordplay so the joke
  still lands (no translator notes). Spoken, natural American English of the sixties; no newer slang.
- Aim for 60-115 letters in a full box. Japanese often repeats itself over three lines: say it once, well, rather than cramming.
- Keep the speaker audible with the devices of the style reference. A line any speaker could have said is a mistake. But one device a line
  is enough: don't stack dialect until it is hard to read.
- Use names and terms exactly as in the glossary. Never abbreviate. If a line can't fit without losing meaning, keep the meaning and
  report `LONG: id`.
- Honorifics stay: `[family]くん` = `[family]-kun`, かおるちゃん = Kaoru-chan, 麗子さん = Reiko-san, 生沢先輩 = Ikusawa-senpai, パンダさん = Mr. Panda (Fei).
- Codes: `[family]`, `[given]`, `[w0]`-`[w7]` (a number that counts down) and `[opt]`: copy every one exactly as often as the Japanese has it.
  No a/an right before a name; no "1st" endings on a number code.
- Period references (films, songs, TV, adverts, politics of 1969): keep the real title in its English form; make a catchphrase work as English.
- Exclamations ！？ -> `!?`. Lines of dots alone -> `...`. Sentences that trail off end in `...`.
- When the same Japanese line comes again in your batches with the same sense, translate it the same way.

## Mistakes of earlier batches
- Fei: never "no can ..." (mock pidgin). She drops articles and endings: "Too bad Fei can't swim with Cap'n-san."
- Francine: at most one "ze" in a line.
- Words carried over one by one: 判らない can be "I don't understand", 契約者 is the "pact-holder", not a "contractor"; read the line before.
- "!?" after a sentence that is no question reads as an error in English: use "!" there.
- Reiko's drawl (ですねぇ, ますぅ) needs a trace in the English ("weee", "yooou"), once a line.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`, `SPEAKER: id - who really speaks`.
