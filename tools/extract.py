"""Write every text of the game to script/ (formats and codes: tools/gktext.py).

    python -X utf8 tools/extract.py           # write script/; English already there stays
    python -X utf8 tools/extract.py --check   # only compare: exit 1 if a file is missing or its Japanese differs

script/story/story_NN.json, script/battle/battle_NN.json (NN = scene number of the debug tool), script/program.json,
script/option.json. Each is a list of {id, kind, speaker, jp, en, ...}:
    1FFOOOO    story file FF (scene FF+1), offset OOOO         2BB0III talk, 2BB1III attack, 2BB2III unit of battle BB
    8001xxxx, 800Cxxxx  address in the program; ptr = pointer words, code = lui:low instruction pairs that use it
    31402OOOO  archive file 20/2 (0x14/02), offset OOOO
"""
import json
import struct
import sys
from pathlib import Path

import arc
import gktext as gk
import scn

SCRIPT = Path(__file__).resolve().parents[1] / "script"
STORY_NAMES = 0x800C489C, 88   # speaker number of a story message -> pointer to the name
UNIT_NAMES = 0x800C1738, 16    # the same for battle talk, 0-15; the talk window's code (800388E8) has the rest
TALK_NAMES = {16: 0x80013284, 17: 0x80013294, 18: 0x800132A0, 53: 0x800132B0, 54: 0x800132C0, 56: 0x800132CC,
              68: 0x800132DC}


def entry(id_, kind, raw, codes=gk.PLAIN, speaker=None, **more):
    e = {"id": id_, "kind": kind}
    if speaker:
        e["speaker"] = speaker
    return {**e, "jp": gk.decode(raw, codes), "en": "", **more}


def dump():
    """{path below script/: [entry]}"""
    exe, main, entries = arc.load()
    table = scn.decoder_table(exe)
    out = {}

    def name(address):
        o = arc.off(address)
        return gk.decode(exe[o:min(e for e in (exe.find(b"||", o), exe.find(b"\0", o)) if e >= 0)]).strip("　")

    def names(address, count):
        return [name(p) for p in struct.unpack_from(f"<{count}I", exe, arc.off(address))]

    story_names = names(*STORY_NAMES)
    battle_names = dict(enumerate(names(*UNIT_NAMES))) | {n: name(a) for n, a in TALK_NAMES.items()}
    for g, i, _, s, n in entries:
        d = arc.payload(main, s, n) if g in (14, 35) else None
        if g == 35:
            out[f"story/story_{i + 1:02d}.json"] = [
                entry(f"1{i:02X}{p:04X}", "choice" if op == 0xB4 else "message", raw, gk.CODES[op],
                      None if who is None else story_names[who])
                for p, op, raw, who in gk.story_strings(d, table)]
        elif g == 14:
            out[f"battle/battle_{i:02d}.json"] = [
                entry(gk.battle_id(i, x), x.kind, x.raw,
                      speaker=battle_names[x.speaker] if x.kind in ("talk", "retreat") else None)
                for x in gk.battle_strings(d)]
    strings = gk.program_strings(exe, gk.glyphs(main, entries))
    refs = gk.references(exe, strings)
    out["program.json"] = [
        entry(f"{a:08X}", gk.group(a), raw, ptr=[f"{x:08X}" for x in refs[a][0]],
              code=[f"{hi:08X}:{lo:08X}" for hi, lo in refs[a][1]])
        for a, raw in strings.items() if raw.replace(b"\x81\x40", b"")]
    out["option.json"] = [entry(f"31402{p:04X}", kind, raw)
                          for p, (kind, raw) in gk.option_strings(gk.archive_file(main, entries, 20, 2)).items()]
    return {path: rows for path, rows in out.items() if rows}


def facts(rows):
    return [{k: v for k, v in e.items() if k not in ("en", "notes", "status")} for e in rows]


def compare(new):
    """Problems between script/ and the game: files or Japanese that differ."""
    found = {p.relative_to(SCRIPT).as_posix(): p for p in SCRIPT.rglob("*.json")}
    bad = [f"missing {p}" for p in new.keys() - found.keys()] + [f"not from the game: {p}" for p in found.keys() - new.keys()]
    for path in new.keys() & found.keys():
        if facts(json.loads(found[path].read_text(encoding="utf-8"))) != facts(new[path]):
            bad.append(f"{path} differs from the game")
    return sorted(bad)


def write(new):
    """Every file, keeping the English and notes of each id. Nothing is written if one would be lost."""
    files = {}
    for path, rows in new.items():
        p = SCRIPT / path
        old = {e["id"]: e for e in json.loads(p.read_text(encoding="utf-8"))} if p.exists() else {}
        for e in rows:
            was = old.pop(e["id"], {})
            if was.get("en") and was["jp"] != e["jp"]:
                sys.exit(f"{path} {e['id']}: its Japanese changed but it has English; nothing written")
            e.update({k: was[k] for k in ("en", "notes", "status") if k in was})
        if any(e.get("en") for e in old.values()):
            sys.exit(f"{path}: English on ids that no longer exist; nothing written")
        files[p] = json.dumps(rows, ensure_ascii=False, indent=1) + "\n"
    for p, text in files.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")


def main():
    new = dump()
    if "--check" in sys.argv:
        bad = compare(new)
        print("\n".join(bad) or "script/ matches the game")
        return bool(bad)
    write(new)
    print(len(new), "files,", sum(map(len, new.values())), "texts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
