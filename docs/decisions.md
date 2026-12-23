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
