# Bugs

Every line of the playtesters' reports, and what became of it: `[x]` fixed or ruled, with the reason; `[ ]` open.
`tools/release.py` refuses a release while a line is open. Evidence: `work/playtest/`.

## First round, 2026-12-24 (build of d4a7628)

### A: new game, chapters 1-2

- [x] a step 0054 - blocker, the original's own bug - battle, map - game exception (pc 801E0EC4-ED0, the emulator stops). Shortest way, no cheat needed: cursor on a unit, no menu open, cross (shows the unit's move range), move the cursor ...  
  ruled (D27): only after loading a savestate in PCSX-Redux, which takes the game's first pass through 80030000 for its own fast boot; the same presses from a cold boot go on, on the original and on our build
- [x] a step 0017 - text (a normal name can't be entered) - name entry - both parts together hold only 6 letters: every letter typed in "Last" from the third on silently deletes the last letter of "First" (Shun, Shu, Sh, S; steps ...  
  fixed (2c4a3f8): five letters for each name (scene `name_long`)
- [x] a step 0015-0016 - text - name entry - one of the letter pages (small letters, no red arrow at the bottom) doesn't type: circle on a letter enters nothing and throws the player to another page with the cursor on the first key ("a" ...  
  fixed (2c4a3f8): only the two pages of letters are left, the page of kanji by reading is gone
- [x] a step 0059 - text, cause open - battle, unit window at the bottom - after many help texts the name plate turned into a piece of the last help text and stayed so with all menus closed (0060-0062), until the window was drawn anew ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] a step 0002 - text - title, PUSH START - stray vertical mark of a few pixels at the right edge of the copyright line, right of "GONZO" (x 309, y 204 of 320x240); the original at the same step has nothing there - "(C)1998 GONZO      ...  
  fixed (2c4a3f8): the word Yes stood in the strip of the copyright line on the sheet; moved
- [x] a step 0004 - wording - title, OPTION without a save - doesn't tell a player what is missing (no save data on the card / clear the game first); "block" is a memory card term - "There is no system block."  
  fixed (2c4a3f8): "No system data found."

### B: chapters 3-5

- [x] b step 0077 (state before the crash) - blocker - battle 5 (Haneda), turn 1, map - the emulator stops with an exception (pc 801E0EC4, 801E0ED0 or 00000000): press cross on a unit to see its range, move the cursor off it, press cross ...  
  ruled (D27): only after loading a savestate in PCSX-Redux, which takes the game's first pass through 80030000 for its own fast boot; the same presses from a cold boot go on, on the original and on our build
- [x] b step 0029, 0031, 0032 (story 3), 0058, 0059 (story 4), 0068 to 0072 (story 5) - text - ACTION menu in the visits - the entries Talk / Go are replaced by pieces of the message texts printed before, and they change as the talk goes ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] b step 0076 (sheet1 f000780 on) - text - member choice before battle 5 (Haneda) - the prompt asks for two members while only one can go (the third plate is dark, "Sortie" comes after one girl); a digit 1 is drawn behind "two", at ...  
  fixed (2c4a3f8): a prompt of its own when only one member can go; the game's digit is no longer drawn
- [x] b step 0076 (sheet1 f001404 and f001560, then to the end) - text - member choice before battle 5, only by paging right through the girls (third press: Reiko, fourth: June) - Shun's name in the plate on the right is drawn over by ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] b step 0062 (sheet1 f001854) - text - member choice before battle 4, after right, right, circle (Misao chosen, Reiko's page shown) - part of the Secretary's text is drawn over by another text - "Chir Ise two members to sortie with ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] b step 0013 - text - battle 2, turn 1, Ruriko, Action list, help (select) on Jump - the help text is drawn over the name in the UNIT plate; the garbage stays after the help is closed, through the technique list and back to the map, ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them

### C: chapters 5-8, both routes (c1, c2)

- [x] c1 0016 - blocker - battle 5, turn 1 - the game stops with an exception (emulator paused, pc 801E0EC4/801E0EC8). From state c1 0016 (Shun has moved, his menu is open): cross, cross (the move range opens again), down, down (cursor ...  
  ruled (D27): only after loading a savestate in PCSX-Redux, which takes the game's first pass through 80030000 for its own fast boot; the same presses from a cold boot go on, on the original and on our build
- [x] c1 0020 - blocker - battle 5, same stop, general form - cross on a unit shows its move range (a look, also for one who has acted); move the cursor off the unit and press cross again to close it -> exception. Cursor one tile right ...  
  ruled (D27): only after loading a savestate in PCSX-Redux, which takes the game's first pass through 80030000 for its own fast boot; the same presses from a cold boot go on, on the original and on our build
- [x] c1 0013 - text - sortie screen before battle 5, prompt bottom right - letters turn to garbage while browsing the members with right, more with each girl (tiles 2-5) - "Choose Kno 1 / members to sortialls / with left and righ:." ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] c2 0039 - text - sortie screen before battle 8, same prompt - garbled after right, circle (Kaoru chosen, Misao shown; sheet1, tile 6). Before battle 6 it stayed clean through the whole list (c2 0021) - "members S2sortie / with ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] c1 0012 - text - sortie screen before battle 5, same prompt - a stray "1" stands behind "two", and only ONE girl can be chosen here: after June alone it asks "O: Sortie" (0013, tile 6). Battles 6 and 8 really take two and show no ...  
  fixed (2c4a3f8): a prompt of its own when only one member can go; the game's digit is no longer drawn
- [x] c1 0005 - text - Story 5, 2nd-Year Class, ACTION menu - Talk / Go garbled for the whole visit, also with the MOVE list open (clear single shot 0005.png; starts in 0003, sheet1, tiles 9 and 10) - "ippd ſ / 1is"  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] c1 0006 - text - Story 5, Hallway after Specs, then 1st-Year Class and gym, ACTION menu after "(Still, I wonder what Kaoru-chan's up to in the gym.)" (sheet2) - Talk / Go garbled with other letters - "p to i / .)"  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] c2 0003 - text - Story 5, first ACTION menu in the Hallway after answering Specs with No (with Yes it is clean, c1 0002) - Talk / Go garbled - "e a st / ar"  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] c2 0010 - text - Story 5, 3rd-Year Class, Hallway and 1st-Year Class, ACTION menu after the talk with June (clear single shot 0010.png) - Talk / Go garbled with new letters - "e aıte / . Li"  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] c2 0012 - text - Story 5, Gymnasium, ACTION menu after "(What a good, honest kid... that Kaoru-chan.)" (sheet2, tiles 2 and 3) - Talk / Go garbled - "ining! / tra"  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] c1 0032 - text - Story 6, Hallway and 1st-Year Class, ACTION menu - Talk / Go garbled from the first menu of the chapter on - "e eve / in'"  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] c1 0036 - text - Story 6, Special Course, ACTION menu after the talk with Fei - Talk / Go change to other garbage in the middle of the visit - "d no / nei"  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] c2 0032 - text - Story 7, Hallway and 1st-Year Class, ACTION menu - Talk is garbled after June's "...if you'll excuse me, Captain-san." while Go is still right (sheet1, tiles 3 and 6); Go follows after "(They're kinda ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] c2 0034 - text - Story 7, Special Course and 2nd-Year Class, ACTION menu - garbled in every room up to the alarm, the letters change with the talks (sheet1, tiles 1, 5 and 12) - "cuse / hr", "! h6e / hr", "! h6e / (Th"  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them

### D: chapters 8-10 (d1, d2)

- [x] step d1 0004 - text - story 8, ACTION menu in every room (first after the second talk with Ruriko in the 2nd-Year Class: sheet2, frames 5814, 6120) - "Talk" and "Go" are overwritten by scraps of the dialogue and stay so in every ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] step d2 0019 - text - story 10, 1st-Year Class, the same fault after Kaoru's talk (sheet2, frame 6732): "Talk" and "Go" show two whole lines of her talk, so they look like real choices; "Huh?" / "ah" from d2 0022 on. The first ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] step d2 0004 - text - story 8, Library, the same fault after June's talk (sheet1, frame 1224), scraps of "please leave"; right until then, also after Reiko's talk - "e, ple" / "eas"  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] step d1 0042 - text - story 9, Hallway, the same fault in the first ACTION menu of the chapter, right after a battle and a new scene (sheet2, last two shots), scraps of "blonde" and "maybe" - "onde" / "yb"  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] step d1 0016 - text - choice of who goes, before battle 9, and the same before battle 10 (d2 0007) - the game draws the number still to choose (1) after the written-out "two" and contradicts it (program 80013C34) - "Choose two 1 ...  
  fixed (2c4a3f8): a prompt of its own when only one member can go; the game's digit is no longer drawn

### E: chapters 11-13

- [x] e step 0002 (sheet3, tiles 2-3, f006240-f006480), 0003.png, 0004 - text - ACTION menu, Jul 21, from the first talk with Kaoru (1st-Year Class) on - the menu shows pieces of an older talk line ("A trip into space would be so nice.") ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] e step 0027 (sheet2 tile 12, sheet3 tiles 1, 3, 4, 8, 9, 11), 0028, 0029 (sheet2 tiles 7, 8, 10, 11) - text - ACTION menu, Aug 1, Hallway and all classrooms - same fault in another scene, here already at the first menu after the ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] e step 0047 (0047.png; from state 0046, gap 194: `select down select`) - text - battle 13, turn 1, Gate Skill list of the Gate Robo, help (select) read for the skills in a row - when the help of the fourth, Burst Round, opens, the ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] e step 0011 (sheet1, tiles 1-2) - text - member choice before battle 11, after paging Ruriko (both pages), Kaoru, Misao, Reiko, Fei - the first letters of "with" in the prompt are overwritten by other letters (whole in step 0010) - ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them

### F: chapters 13-15

- [x] f step 0071-0072 - blocker - battle 14, turn 1, map - the game stops with an exception (pc 801E0EC4, the data block `ctx`). Shortest way: in the players turn with no menu open, cross on Shun (shows his move range), move the cursor ...  
  ruled (D27): only after loading a savestate in PCSX-Redux, which takes the game's first pass through 80030000 for its own fast boot; the same presses from a cold boot go on, on the original and on our build
- [x] f step 0003-0036 - text - story 13, every ACTION menu (from Sep 1, Hallway) - the two entries "Talk" and "Go" show pieces of earlier messages instead of their labels, in every room and also after waiting; the entries still work. ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] f step 0047-0048 - text - choice of the team before battle 15 - paging through the members with right damages the prompt, letters are replaced by parts of others and stay so - "i  :h lef_ Knd right." for "with left and right."  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] f step 0048 - text - choice of the team, after the second girl is chosen ("O: Sortie / X: Choose again") - the name of the first girl on the right is damaged, "X:" stands over its "m" - "Misao SakiX:ori"  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] f step 0068 - text - choice of the team before battle 14, the shortest way through (circle, right, circle) - the hero's name on the right is replaced by pieces of the member page (rank, a name, birthday); one shot earlier the ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] f step 0046 - wording - choice of the team - the prompt can be read as if left and right went on the sortie - "Choose two members to sortie with left and right."  
  fixed (2c4a3f8): "Use left and right to choose two members to sortie."

### G: chapters 13-17 (g1, g2)

- [x] step g1 0003 - text - story 13, ACTION menu (Hallway, 1st-Year Class) - the two entries "Talk" and "Go" show scraps of dialogue instead, from the first menu on; the entries still work - "< abo / ut"  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] step g2 0002 - text - story 15, ACTION menu (1st-Year Class) - the first two menus read "Talk / Go"; after two pages of talk ("(That's funny...", "(Oh, well, I'll try someplace else. She'll probably be back...") every later menu ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] step g1 0032 - text - story 16, ACTION menu (Special Course) - same fault: right until the page "(I wonder what she's up to today...)" is shown, then "Talk" holds the first letters of that page; "Go" is right in that menu and ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] step g2 0031 - text - story 17, ACTION menu (1st-Year Class, 2nd-Year Class) - same fault after the talk with Kaoru - "e!Ne / ve"  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] step g1 0020 - text - member choice before battle 16 - the hint is damaged as soon as the first girl is changed (right): scraps of other words drawn into it - "Choose two members to sortie with lefrend right."  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] step g2 0019 - text - member choice before battle 17 - the same hint takes more scraps with each girl shown (from June on) - "Choose two rthmbers to sortie Dr:h left and right."  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] step g1 0038 - wording - story 16, second visit to Ruriko (answer "I wanted to see your face, Rurippe.") - stiff; the answer itself reads better than the line it gives - "I just got to wanting to see your face, Rurippe."  
  fixed (2c4a3f8), read again by the review agent (`work/qa/story/recheck_playtest.md`)
- [x] step g1 0011 - wording - story 13, visit to Ruriko - "again and again" would be natural - "You keep coming back and back, and I'm all worn out from being angry..."  
  fixed (2c4a3f8), read again by the review agent (`work/qa/story/recheck_playtest.md`)
- [x] step g2 0033 - wording - story 17, briefing on the X-15 - stammer with a small letter, elsewhere with a capital ("N-No, I'm fine", "S-Sorry", "W-With you"); the script has both kinds ("N-no" 14 times, "N-No" 26) - "N-no way! The ...  
  ruled (D28): left as it is. At the start of a sentence the script has both, 154 with a capital, 59 without; both are usual in English and nobody misreads either

### H: chapters 18-21 (h1, h2)

- [x] step h1 0019 - blocker (in the Japanese original too) - battle 19, turn 1 - the game crashes (exception, pc 801E0EC4): with the cursor on a member who has not acted, cross shows her move range; move the cursor off her (one down ...  
  ruled (D27): only after loading a savestate in PCSX-Redux, which takes the game's first pass through 80030000 for its own fast boot; the same presses from a cold boot go on, on the original and on our build
- [x] step h1 0003 - text - ACTION menu (first in 1st-Year Class after Talk > Francine, sheet1 from f001680 on) - the entries Talk / Go are overwritten with pieces of the message lines shown before; it stays so in every room (Rooftop ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] step h2 0015 - text - choice of two members before battle 21, sheet1 f003190 (the question O: Sortie / X: Choose again) - Shun's name on his UNIT plate is replaced by pieces of the question itself; also h1 0015 (before battle ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] step h2 0015 - text - choice of two members before battle 21, sheet1 from f001740 on - the Secretary's box is overwritten more as the list is browsed: first the last e of "sortie", then "and" (f002900); also h1 0031 and h1 0032 ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] step h1 0005 - wording - Rooftop, Francine - calls Shun "partner" and "Leader" in one line; she says only "Leader" elsewhere, and the Japanese has no "partner" (text 11111DA) - "No, it is nothing at all, partner! Never mind zat, ...  
  fixed (2c4a3f8), read again by the review agent (`work/qa/story/recheck_playtest.md`)

### I: chapters 22-25 (i1, i2)

- [x] step i1 0015 - blocker - battle map (seen in battle 22 and battle 1) - cross on one of your units shows its move range; move the cursor to a cell without a unit, press cross again: the game stops with an exception (pc 801E0EC4). ...  
  ruled (D27): only after loading a savestate in PCSX-Redux, which takes the game's first pass through 80030000 for its own fast boot; the same presses from a cold boot go on, on the original and on our build
- [x] step i2 0003 - text - stories 22 and 24, ACTION menu - it shows pieces of other text instead of "Talk" and "Go"; the entries still work. In story 24 it is broken the FIRST time it opens (from step i2 0002: 12 circles, gap 280), ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] step i2 0024 - text - sortie screen before battle 25 - the help "Choose two members to sortie with left and right." breaks while the player browses the girls, after only three presses. From step i2 0023: right, circle (No to ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] step i1 0033 - text - sortie screen before battle 24 - after choosing Ruriko and Kaoru, the name plate of slot 01 (Shun Ukiya, right column) is overwritten with pieces of other texts; right one press earlier. From step i1 0032: ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] step i1 0020 - wording - story 22, school hallway - the date plate jumps back a year: the scene before is Jan 13, 1970, and stories 23 and 24 show "Feb 5, 1970" for the same day. The ORIGINAL has the same slip (昭和44年2月5日 after ...  
  fixed (2c4a3f8) and ruled (D28): the date code of story 22 now says 1970, a slip of the original
- [x] step i1 0030 - wording - story 22, 3rd-Year Class, Reiko - her drawl is drawn out on an s, which reads as a hiss; elsewhere she stretches vowels ("theeese", "waaays") - "better friends with my classmatesss." / "So I'm going to do ...  
  fixed (2c4a3f8), read again by the review agent (`work/qa/story/recheck_playtest.md`)

### J: chapters 26-28, disc 2

- [x] step j1 0007 - text - choice of who goes, before battle 27 (start s26, after saving to file 2) - one press of right (Ruriko to Kaoru) turns Shun's name on the right into a piece of other text, and it stays so for all girls, up to ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] step j1 0007 - text - same screen, help box - from the third press of right on the last row is damaged, and more at the seventh - "with left a:r f right.", then "with lef-awr f right." for "with left and right." (sheet 1, frames ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them

### K: OPTION on both discs, saves (k1-k4)

- [x] step k1 0044 - blocker - OPTION, CHRONICLE, second episode opened after one was read - the screen stays black, only a reset helps; tried with the same episode and with another one after leaving and re-entering the chronicle; the ...  
  ruled (D27): the original does the same from a cold boot; the game waits for ever for the sound chip (SsVabTransCompleted, called at 8001A8A8). In the known issues of the README
- [x] step k3 0008 - text - story 4, ACTION menu after the first talk with Ruriko in 2nd-Year Class (sheet 2, frames 4560 and 4800) - pieces of the talk stand where Talk and Go should; it stays so after more talks and in the next room ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] step k1 0041 - text - OPTION, CHRONICLE, list after an episode has been read to its end - titles garbled, with pieces of the talk in them; right again after leaving the chronicle and coming back; the original's list is clean ...  
  fixed (2c4a3f8): the cells of a label are pinned (`F_PIN` in `asm/text.asm`) and no message may take them
- [x] step k2 0005 - text - OPTION, SONG STROLL, words of "Eternal Boy" (also "Land Where Dreams Dance", k2 0013) - the white that follows the singing stops before the end of several lines, the last letters stay dark until the line ...  
  fixed (2c4a3f8): the white follows the width of the English line
- [x] step k1 0028 - wording - ALBUM, June, Bonus 1 - "boyfriend", while the glossary and the text of her Bonus 2 (read in gfx/profiles.py, not on screen) call Johnny her fiance; check the Japanese - "Treasure: A combat knife from her ...  
  ruled (D28): the Japanese page says 彼氏, boyfriend; the word fiance comes in her second page, as there

## Second round, 2026-12-24 (build of 2c4a3f8, with the fixes of the first)

What nobody had reached (chapter 23, battle 28, epilogue, ending, staff roll, clear save, saving, deleting, ADJUST) and the places
of the first round again. No label was seen damaged any more: stories 5-7 and 22-24, choices of members, twenty help texts in a row.

### L: finale, ending, staff roll, clear save, option mode on disc 2 (l1, l2)

- [x] step 0035 - text - story 29, epilogue text on black - a Japanese character to the right of the last line - "Keepers were told to disband...      児"
  fixed: the text ends in a line break again, as in the original, so the mark for "press a button" falls on a line that isn't drawn

### M: new game, names, saves, chapters 0, 1, 8 and 9 (m1, m2)

No issue. The coloured sliver at the top edge in battles is there on the original too.

### N: chapters 5-7 again (n1)

- [x] note, step 0038 - wording - story 6 - "Thanks! It's all thanks to you that we beat every last enemy"
  fixed: "Thanks! Because of you, we beat every last enemy at Haneda Airport."

### O: chapters 22-24 again, with chapter 23 (o1, o2)

- [x] o1 step 0001 - wording - story 22, Hallway, plate "Feb 5, 1970" - the thought contradicts the date above it - "(Still, January's already almost over. ...)"
  fixed: "January's over already."
- [x] note, o2 step 0023 - Shun's status page shows "1952" without a day
  ruled: as in the original, which knows no birthday for the player (`status_date`)

### Sheets of the tour after the first round (review agent, 99 sheets, each read twice)

- [x] movie_MO00_06 - the copyright lines of the opening stand in a visible box
  fixed: only the strokes of the Japanese letters are filled, and the lines come when the original's come (`strokes` in `tools/movietext.py`)
- [x] scene_epilogue_03 - the character of L's report
  fixed: see there
- [x] talk_story_06_06 - "a color anyone can tell is a toy at a glance"
  fixed: "so anyone can tell at a glance that they're toys."
- [x] talk_story_06_06, seen again after that fix - a small mark above the C of "Course" (t_10536CE_3336_1)
  ruled: the tail of the y of "lively" in the line above, looked at in the shot at full size; `boxpixels.py` finds no stray pixel
- [x] talk_story_15_07 - a lone "I?" at the start of line 3
  fixed: the sentences changed places
- [x] talk_story_18_02, 19_03, 19_08 - "fit as a fiddler", "ze high jump", "the captain", choices with a full stop
  ruled: Francine muddles idioms and says "ze" once a line (`docs/style-reference.md`); small letters where "captain" is no form of address
