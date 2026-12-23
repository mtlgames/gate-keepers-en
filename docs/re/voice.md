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
- MO00 has a narrator over the song from 18.6 s; MO32, the copy played from option mode, does not.
- MO24-MO31: the same first 38 seconds, then the girl calls at 64 s. 24 Ruriko, 25 Kaoru, 26 Misao, 27 Reiko, 28 June (a laugh, no words), 29 Francine, 30 Fei, 31 Yukino (silent).
- The endings: 176 Kaoru, 177 Francine, 178 Ruriko, 179 Misao, 17A Reiko, 17B June, 17C Fei, 17D Yukino. A picture, no text on the screen; 37 to 86 seconds.
- The radio talk in MO01 is in English; its burned-in subtitles now have the words the soldiers say (`tools/movietext.py`).

## How the lines were made
- Voices parted from music and noise (HTDemucs), then two speech recognisers over each stretch (Whisper large-v3 and anime-whisper), the noisy ones again in short windows with and without the separation. No person has listened to them.
- Start and end: first and last loud moment of the voice track; the text stays up to 0.4 s longer.
- Speakers: the frame at each line (who moves the mouth), else pitch: Shun 180-300 Hz, Kageyama 110-190, the deep voice in MO01 70-110, the Commander about 80, the announcer 240-380.
- **guess** (sound alone, the recognisers disagreed): MO04-02 シャッター開放, MO04-04 オープン・ザ・ゲート, MO05-01 機動隊か, MO15-02 高圧爆射, MO15-03 慣性誘導システム, MO18-03 レーダーシステム, MO18-07 主電源室.
