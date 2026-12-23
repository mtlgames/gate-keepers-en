# Speech

Lines to subtitle: `voice/lines.json` (rules and check: `tools/subs.py`). Audio: `tools/voice.py`. Decision on what gets subtitles: D24.

## Where the voices are
- **verified** (code 80067E6C, 8006818C) Story clip: `A9 n` plays entry n - 0xBD of archive file 30/0 (stories 1-26, `XA.XA` of disc 1) or 30/1 (27 on, `XA.XA` of disc 2). Six bytes an entry: u8 channel, u8 0, u16 start / 32, u16 length / 32 in sectors. 32 channels, 18.9 kHz mono.
- **verified** (`tools/voice.py silent`, all 58 scripts) A message follows every `A9` except the eight partner endings, 0x176-0x17D.
- `OPT_XA.XA`: 32 short clips of the album's members repeating the chosen menu entry (ムービーですね, 終わりですか) and saying hello and goodbye. Loader 8008B8E0, player 8008B9E8.
- `END.XA` (staff roll) and `03.XA` (songs of option mode, disc 2) hold songs.
- Not looked at: the short cries in battle (sound banks, not XA).

## The movies
- Movie numbers of `9D n`: 1-6 = MO01-06, 7-24 = MO14-31. Where each plays: `sources` in `voice/lines.json`.
- MO00 has a narrator over the song from 18.6 s; MO32, a copy without credits on disc 2, does not. **verified (in game)** the first entry of option mode's movie list plays MO00 on both discs; MO32 is entry 25 of the program's table (`800159CC`, 12 bytes each), **not known** what plays it.
- MO24-MO31: the same first 38 seconds, then the girl calls at 64 s. 24 Ruriko, 25 Kaoru, 26 Misao, 27 Reiko, 28 June (a laugh, no words), 29 Francine, 30 Fei, 31 Yukino (silent).
- The endings: 176 Kaoru, 177 Francine, 178 Ruriko, 179 Misao, 17A Reiko, 17B June, 17C Fei, 17D Yukino. A picture, no text on the screen; 37 to 86 seconds.
- The radio talk in MO01 is in English; its burned-in subtitles now have the words the soldiers say (`tools/movietext.py`).

## How the subtitles are drawn (D25)
- At run time, over the untouched movie: `asm/subs.asm`, data by `tools/subs.py`. Each source has one file in archive group 3, which the game never used (`arc.EXTRA`; the index stands in the payload): u16 lines, rows, top, 0; per line u16 first, u16 last (movie frames from 1, or sectors of the clip), u32 offset; then the picture, 256 x 32 in two bits (nothing, black, grey, white) as 16 strips, each a mask of its used rows and those rows.
- Movies are 24-bit colour, decoded in strips of 16 pixels: `movie_strip` (8006A698) writes the letters into each strip before it goes to VRAM. `movie_run` (8006A1FC) loads the file and `movie_read` (8006AA78) keeps the number of the frame read last at 800CD4F4.
- Endings (story 29): `voice_call` (80067E6C) loads the file for clips B9-C0, `voice_position` (80068094) counts sectors, `voice_draw` (8006258C) adds sprites; the texture is at VRAM 640,448, its colours at 640,480. Story 4 uses the same clip numbers for other speech, so the story number is checked.
- 800CD4E8 = the loaded file (0 = none), 800CD4EC line wanted, 800CD4F0 line shown, 800CD4F4 time.
- Checks: `tools/subs.py` (also: no line in the rows and frames of a title in the movie's picture), `--built` (index, words and times in both discs), `tools/debug/subcheck.py` (plays all 31 sources from a cold boot, about a minute, and compares every line's pixels with its picture).

## Text in the picture of a movie
- `tools/strmovie.py` puts the frames of `tools/movietext.py` back: only 8x8 blocks with a changed pixel are coded again, the rest keeps its bits, and every frame its sectors. The format is in the file's head; **verified (test, `tests/test_movies.py`)** by coding original frames again, bit for bit, EDC and ECC included. `strmovie.py check` decodes the finished movies with ffmpeg: nothing outside the text differs.

## How the lines were made
- Voices parted from music and noise (HTDemucs), then two speech recognisers over each stretch (Whisper large-v3 and anime-whisper), the noisy ones again in short windows with and without the separation. No person has listened to them.
- Start and end: first and last loud moment of the voice track; the text stays up to 0.4 s longer.
- Speakers: the frame at each line (who moves the mouth), else pitch: Shun 180-300 Hz, Kageyama 110-190, the deep voice in MO01 70-110, the Commander about 80, the announcer 240-380.
- **guess** (sound alone, the recognisers disagreed): MO04-02 シャッター開放, MO04-04 オープン・ザ・ゲート, MO05-01 機動隊か, MO15-02 高圧爆射, MO15-03 慣性誘導システム, MO18-03 レーダーシステム, MO18-07 主電源室.
