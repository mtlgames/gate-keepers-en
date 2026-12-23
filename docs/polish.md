# Polish

Minor review notes, fixed or waived in one pass before phase 8 (`- [ ] id - note`).

- [x] technique banner - the names of the squad's techniques stand left in the banner, enemy attacks are centred. Fixed: centred in the banner, left in the list and on the status page, as in the original (`F_LEFT`, asm/text.asm)
- [x] 31402149E, 80011AD8, 80014D20, 80011E20, 80015B24, 80015B38, 80010518, 80010CDC - minor wording from the last reading of chapter 01 (menus, titles, names). Fixed as suggested
- [x] battle banner - "Invader Attack" stood left; centred like "Mission Start"
- [x] 80013510 - "End this phase?": "No" stuck out of the left edge of its cursor. Fixed: both answers stand in the middle of theirs, as in the original
- [x] MO01-14 - the narrator's subtitle came over the caption "What the...?" for 0.4 s; MO00-01 touched the "Producers" credit. Fixed: starts after the caption, the credit stands 3 rows higher; `tools/subs.py` reports such a line now
- [x] album, Feng Feiling - a stroke of the Japanese name was left above her plate. Fixed; `gfx/option.py` stops now if a plate's place isn't empty
