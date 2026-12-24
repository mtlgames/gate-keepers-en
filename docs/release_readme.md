# Gate Keepers (PlayStation) - English translation patch v{VERSION}

Unofficial fan translation of **Gate Keepers** (ゲートキーパーズ), a strategy RPG on two discs, Kadokawa Shoten / ESP, 1999.
This zip holds two patches and this file. No game data is included, and patched discs are not distributed: you need your
own dump of both Japanese discs.

## The discs it applies to

SLPS-02246 and SLPS-02247, one MODE2/2352 track each.

{BASE}

The patched discs:

{PATCHED}

## How to patch

1. Check that your two `.bin` files match the first list. Other dumps don't work.
2. Apply `GateKeepers_EN_v{VERSION}_Disc1.xdelta` to disc 1 and `GateKeepers_EN_v{VERSION}_Disc2.xdelta` to disc 2 with
   [xdelta3](https://github.com/jmacd/xdelta-gpl/releases) or a program built on it, such as Delta Patcher. On the command line:

   ```
   xdelta3 -d -s "Gate Keepers (Japan) (Disc 1).bin" GateKeepers_EN_v{VERSION}_Disc1.xdelta "Gate Keepers (English) (Disc 1).bin"
   xdelta3 -d -s "Gate Keepers (Japan) (Disc 2).bin" GateKeepers_EN_v{VERSION}_Disc2.xdelta "Gate Keepers (English) (Disc 2).bin"
   ```
3. Beside each patched `.bin`, make a text file of the same name that ends in `.cue`. For disc 1:

   ```
   FILE "Gate Keepers (English) (Disc 1).bin" BINARY
     TRACK 01 MODE2/2352
       INDEX 01 00:00:00
   ```

   and the same for disc 2 with its own name in the first line.
4. Open the `.cue` of disc 1 in your emulator and start the game.

## Playing

- **Start from a fresh boot**, not from a savestate: a savestate made with the Japanese discs, or with another version of the
  patch, holds old text and code.
- Circle confirms, cross cancels, start opens the menu in battle, select explains the marked entry.
- Memory card saves of the Japanese version load. The player's name in them stays Japanese and in the Japanese order; for an
  English name start a new game. A name has at most five letters in each part.
- The game goes on to disc 2 after chapter 26. If your emulator doesn't take the new disc, save when the game offers it,
  start disc 2 and load that save.

Tested in PCSX-Redux with a Japanese BIOS (SCPH-5500): every chapter and the ending were played by AI playtesters, with a cheat
that shortens the battles. Not tested on a real console.

## Translation status

| Part | Status |
|---|---|
| Story, choices, battle dialogue | Translated |
| Menus, help, techniques, places, system messages | Translated |
| Title cards, signs, name tags, other pictures with text | Translated; tags and marks of a few pixels stay as they are |
| Movies | English subtitles for all speech; titles and captions in the picture translated |
| Partner endings (voice only) | English subtitles |
| Name entry | Latin letters |
| Option mode: movies, album, songs with their words, chronicle | Translated |
| Credits | Romanized |
| Songs in the opening and ending | Not subtitled; their words stand in the option mode |
| Voices | Japanese |

## Known issues

- Ten staff names in the credits, and a few movie lines understood by ear, are best guesses.
- Some street signs inside the movies stay Japanese.
- Option mode, Chronicle: a second episode opened right after one was read can leave a black screen (reset). The Japanese disc
  does the same in the emulator.
- PCSX-Redux only: after loading a savestate, closing a move range with the cursor off the unit can stop the emulator. The
  Japanese disc does the same. Memory card saves are safe.

Report bugs at https://github.com/mtlgames/gate-keepers-en/issues - a memory card or savestate helps most.

## Credits

Translation, hacking and tools: minhnhattonthat. Made with extensive AI assistance (Claude by Anthropic). Corrections are very
welcome. Pictures drawn with Saira Extra Condensed, Crimson Text, Racing Sans One and Patrick Hand (SIL Open Font License 1.1).
Gate Keepers is (c) 1998 GONZO, (c) 1999 Kadokawa Shoten / ESP; this project is not affiliated with them.
