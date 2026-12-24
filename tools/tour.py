"""The QA tour of phase 8: everything the finished discs show, shot from cold boots, on sheets for the reviewers.

    python -X utf8 tools/tour.py run [NAME...] [--jobs 10]   # plays what changed since its last run (all kinds, or names)
    python -X utf8 tools/tour.py sheets                      # sheets and coverage logs from the runs, both manifests
    python -X utf8 tools/tour.py check                       # exit 1 while a run is missing, failed or older than its inputs
    python -X utf8 tools/tour.py list                        # the jobs
A NAME is a job ("en/1/battle_attack") or the beginning of one ("en/1/walk_", "names/", "talk/story_05").

Jobs: en/DISC/SCENE and jp/DISC/SCENE  every scene of scenes.py and the walks of warp.lua, ours and the original
      talk/SCENE       every text of a story or battle in its box (viewer.py), our discs
      gallery/KIND     backgrounds with their place names, portraits, speakers; jp-gallery/KIND the original's
      names/NN         every attack name in the banner, every enemy name in its window
      stress/CASE      widest, shortest names, level 99, full file list (docs: STRESS below)
      subs, roll       tools/debug/subcheck.py and rollcheck.py; movie/MOnn the movies with text in the picture
A job is skipped while its key is unchanged: the hash of the program and of all archive files it can show. Texts of
stories and battles count only for the jobs whose log says they were loaded, so a changed line plays that scene again.

Sheets: work/qa/disc1|2/tour/*.png, manifests beside them (one a disc: qa_gate.py knows one image each;
after the reviews qa_all.py makes one of both, work/qa/manifest.tsv). Scenes are pairs, ours left, the original right. Coverage: work/qa/cover/*/log.txt for textcover.py, from what tools/debug/seen.py
and boxpixels.py found in the pictures, not from what the game read.
"""
import argparse
import functools
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import arc  # noqa: E402
import entext  # noqa: E402
import gfx  # noqa: E402
import gktext as gk  # noqa: E402
import insert  # noqa: E402
import scenes  # noqa: E402
import seen  # noqa: E402
import viewer  # noqa: E402
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
import pool  # noqa: E402

QA = ROOT / "work/qa"
RUNS = QA / "run"
CUES = {"en": "build/gatekeepers_en_disc{}.cue", "jp": "rom/Gate Keepers (Japan) (Disc {}).cue"}
WARP = "tools/debug/warp.lua"
SECOND = range(26, 30)  # stories and battles of disc 2
GALLERY = {
    "backgrounds": [f"9FFFFF A3{n:02X}{n:02X}" for n in range(44)],
    "portraits": [f"A31111 9F{0x5F + n:02X}00" for n in range(34)],
    "speakers": [f"9E{n:02X}" for n in range(88)],
}
MOVIES = {"MO00": (1, "option_movie_play", 7000), "MO01": (1, "battle_00", 9000), "MO05": (1, "movie_05", 5000),
          "MO19": (1, "movie_12", 5000), "MO32": (2, "option_movie_special", 8000)}
WIDE, SHORT = ("WWWWW", "WWWWW"), ("A", "B")
W, S = ("NAME='%s'" % entext.stored_name(*x)[0].split(b"||")[0].hex() for x in (WIDE, SHORT))
PAIRS = {x: "FAMILY=%d" % entext.stored_name(*x)[1] for x in (WIDE, SHORT)}
STRESS = {f"{tag}_{scene}": (scene, [name, family, *more]) for tag, name, family, more in (
    ("wide", W, PAIRS[WIDE], ["LEVEL=99"]), ("short", S, PAIRS[SHORT], ["LEVEL=1"]))
    for scene in ("status_00", "status_00_2", "battle_unit_menu", "battle_members", "battle_attack", "save_files", "save_done",
                  "load_confirm", "save_overwrite", "story_05", "battle_objective")}
LAST_FRAME = "final.png"


# ------------------------------------------------------------------------------------------------------------- jobs

def scene_rows():
    """{(disc, scene): (address, value, frames)}, with the walks."""
    out = {(d, n): (a, v, fr) for d in (1, 2) for n, a, v, fr in scenes.rows(d)}
    for n in range(9):
        out[1, f"walk_album_{n}"] = (scenes.MODE, 5, 20000)
    out[1, "walk_movies"] = out[1, "walk_chronicle"] = (scenes.MODE, 5, 20000)
    for n in range(1, 29):
        out[2 if n in SECOND else 1, f"walk_map_{n:02d}"] = (scenes.BATTLE, n, 20000)
        out[2 if n in SECOND else 1, f"objective_{n:02d}"] = (scenes.BATTLE, n, 20000)
    for n in range(1, 4):
        out[1, f"battle_unit_menu_help_{n}"] = (scenes.BATTLE, 1, 20000)
        out[1, f"battle_radio_help_{n}"] = out[1, f"battle_action_help_{n}"] = (scenes.BATTLE, 14, 20000)
    out[1, "battle_turn_help_1"] = out[1, "battle_turn_help_2"] = out[1, "battle_mission_start"] = (scenes.BATTLE, 1, 20000)
    out[1, "battle_sortie_chosen"] = out[1, "battle_items_help_2"] = (scenes.BATTLE, 14, 20000)
    out[1, "battle_sortie_one"], out[1, "battle_sortie_all"] = (scenes.BATTLE, 9, 20000), (scenes.BATTLE, 14, 20000)
    out[1, "name_no_last"] = out[1, "name_no_first"] = out[1, "name_cancel"] = out[1, "name_long"] = (scenes.MODE, 3, 20000)
    return out


@functools.cache
def edits():
    """(program, {(group, index): file}) of the build, without the pictures. Not to be changed."""
    program, new, problems = insert.edits()
    if problems:
        raise SystemExit("\n".join(problems))
    return program, new


# names of the program that no scene shows: plain attacks (Early M16, Kimono Hem, Robo Punch) and units
NAMED = [("80011D00", "attack"), ("80011E34", "attack"), ("80011F7C", "attack"), ("80010000", "unit"), ("8001001C", "unit"),
         ("80010038", "unit"), ("80010060", "unit"), ("80013284", "unit"), ("800132A0", "unit")]


@functools.cache
def names():
    """[(attack name's bytes, enemy name's bytes, [ids])], every spelling of the build once."""
    program, new = edits()
    kinds = {"attack": {}, "unit": {}}
    for i, kind in NAMED:
        at, room = arc.off(int(i, 16)), 20 if kind == "attack" else 12
        kinds[kind].setdefault(bytes(program[at:at + room]).split(b"||")[0].ljust(room, b"\1"), []).append(i)
    for n in range(30):
        for x in gk.battle_strings(new[14, n]):
            if x.kind in kinds and x.raw.strip(b"\1\x81\x40 "):
                room = 20 if x.kind == "attack" else 12  # what the game copies; the numbers stand behind it
                kinds[x.kind].setdefault(bytes(x.raw[:room]), []).append(gk.battle_id(n, x))
    a, u = (list(kinds[k].items()) for k in ("attack", "unit"))
    return [(a[i % len(a)][0], u[i % len(u)][0], a[i % len(a)][1] + u[i % len(u)][1]) for i in range(max(len(a), len(u)))]


def jobs():
    """{name: (command or function, frames it runs at most, for the order)}"""
    out = {}

    def warp(name, lang, disc, scene, frames, *extra):
        cmd = [sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), str(ROOT / CUES[lang].format(disc)),
               "--out", str(RUNS / name), "--script", str(ROOT / WARP), "--var", f"SCENE='{scene}'", "--frames", str(frames)]
        for v in extra:
            cmd += ["--var" if not v.startswith("--") else v.split("=")[0], v if not v.startswith("--") else v.split("=")[1]]
        out[name] = cmd, frames

    for (disc, scene), (addr, val, frames) in scene_rows().items():
        for lang in CUES:
            if not (lang == "jp" and scene == "name_typed"):  # its keys spell a name on our letter page only
                warp(f"{lang}/{disc}/{scene}", lang, disc, scene, frames, "STOP=1", f"SCENE_FLAG=0x{addr:08X}", f"SCENE_VAL={val}")
    for kind, groups in GALLERY.items():
        for lang, name in (("en", f"gallery/{kind}"), ("jp", f"jp-gallery/{kind}")):
            warp(name, lang, 1, "story_05", 40000, "VIEW=1", "SNAP=1", "GALLERY='" + ";".join(groups) + "'")
    for k, (attack, enemy, _) in enumerate(names()):
        warp(f"names/{k:02d}", "en", 1, "battle_attack", 12000, "STOP=1", f"ATTACK='{attack.hex()}'", f"ENEMY='{enemy.hex()}'")
    for case, (scene, extra) in STRESS.items():
        warp(f"stress/{case}", "en", 1, scene, 12000, "STOP=1", *extra)
    for movie, (disc, scene, frames) in MOVIES.items():
        for lang in CUES:
            warp(f"movie/{movie}-{lang}", lang, disc, scene, frames, "--shot-every=40")
    for scene, wanted in viewer.ids().items():
        if wanted:
            out[f"talk/{scene}"] = (lambda s=scene: viewer.everything(argparse.Namespace(build="build", only=s, shots=True, jobs=1))), 90 * len(wanted)
    for name, tool in (("subs", "subcheck.py"), ("roll", "rollcheck.py")):
        out[name] = [sys.executable, "-X", "utf8", str(ROOT / "tools/debug" / tool)], 10 ** 6
    return out


# ------------------------------------------------------------------------------------------------------------- keys

def digest(*parts):
    h = hashlib.sha1()
    for p in parts:
        h.update(p if isinstance(p, (bytes, bytearray)) else repr(p).encode())
    return h.hexdigest()


def part(k):
    """Which jobs an archive file (group, index) matters to: "option" and "battle" for those that enter the mode, "roll" for
    the staff roll, "rest" for all."""
    if k[0] in (20, 21, 22, 23, 24, 25, 26):
        return "option"
    return "battle" if k[0] in (10, 11, 12) else "roll" if k[0] == 34 else "rest"


class Keys:
    """key(job): the hash of what the job can show."""

    def __init__(self):
        program, new = edits()
        program = bytearray(program)  # gfx.edits changes tables in it
        new = {**new, **gfx.edits(program)}
        self.own = {k: digest(v) for k, v in new.items() if k[0] in (14, 35)}
        self.parts = {name: digest(sorted((k, digest(v)) for k, v in new.items() if part(k) == name))
                      for name in ("option", "battle", "roll", "rest")}
        self.rest = digest(bytes(program), self.parts["rest"])
        source = [ROOT / p for p in ("tools/movietext.py", "tools/strmovie.py", "tools/subs.py", "voice/lines.json")]
        self.speech = digest(*(p.read_bytes() for p in source))
        self.jobs = jobs()

    def loaded(self, name):
        """The story and battle files a job loads: from its name, else from the log of its last run."""
        if name.startswith("talk/"):
            kind, n = name[5:].split("_")
            return {(35, int(n) - 1) if kind == "story" else (14, int(n))}
        log = RUNS / name / "log.txt"
        text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
        out = set()
        for mode, battle, story in re.findall(r"mode (\d+) step \d+ battle (\d+) story (\d+)", text):
            out |= {(14, int(battle))} if mode == "2" else {(35, int(story) - 1)} if mode == "8" else set()
        return out

    def __call__(self, name):
        cmd = self.jobs[name][0]
        what = [str(x) for x in cmd if str(ROOT) not in str(x)] if isinstance(cmd, list) else name
        if name.startswith("jp"):
            return digest(what, lua(name))
        parts = [what, self.rest, lua(name), sorted((k, self.own.get(k)) for k in self.loaded(name))]
        log = RUNS / name / "log.txt"
        text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
        if "mode 5 " in text or name.startswith("movie/") or not text and not name.startswith("talk/"):
            parts.append(self.parts["option"])
        if "mode 2 " in text or name.startswith(("talk/battle", "names/", "stress/")) or not text:
            parts.append(self.parts["battle"])
        if re.search(r"roll|epilogue", name):
            parts.append(self.parts["roll"])
        return digest(*parts, self.speech if re.match(r"subs|movie/|roll|.*(movie|epilogue|battle_00)", name) else "")


def lua(name):
    """The scene's own lines of warp.lua, so that a new scene doesn't play all the others again."""
    scene = name.split("/")[-1]
    return "".join(ln for ln in (ROOT / WARP).read_text(encoding="utf-8").splitlines() if re.search(rf"SCENES\.{re.escape(scene)} =", ln))


def marker(name):
    return RUNS / "done" / (name.replace("/", "__") + ".txt")


def play(name, table):
    what = table[name][0]
    if not isinstance(what, list):
        return what()
    log = RUNS / "logs" / (name.replace("/", "__") + ".txt")
    log.parent.mkdir(parents=True, exist_ok=True)
    if "--out" in what:
        shutil.rmtree(RUNS / name, ignore_errors=True)
    code = pool.run_cmd(what, log, 900 if what[-1].endswith("check.py") else 300)
    if code or "--out" not in what:
        return code
    text = (RUNS / name / "log.txt").read_text(encoding="utf-8", errors="replace")
    if name.startswith("movie/"):
        return 0
    return 0 if ("viewer: end" if "gallery" in name else "SCENE_OK") in text else 3


def chosen(table, wanted):
    return [n for n in table if not wanted or any(n == w or n.startswith(w) for w in wanted)]


def run(wanted, workers):
    keys = Keys()
    table = keys.jobs
    todo = chosen(table, wanted)
    alone = [n for n in todo if n == "subs"]  # starts eight emulators of its own
    got = pool.run_pool([n for n in todo if n not in alone], lambda n: play(n, table), workers=workers, key=keys, marker=marker,
                        cost=lambda n: table[n][1])
    got.update(pool.run_pool(alone, lambda n: play(n, table), workers=1, key=keys, marker=marker))
    for n in todo:  # the log of this run names the files it loaded: the key is only right now
        if got[n] == "ok":
            pool.mark(marker(n), keys(n))
    bad = {n: v for n, v in got.items() if v.startswith("FAIL")}
    print(f"{len(got)} jobs: {sum(v == 'skipped' for v in got.values())} unchanged, {len(bad)} failed", *bad.items(), sep="\n")
    return int(bool(bad))


def check():
    keys = Keys()
    old = [n for n in keys.jobs if not pool.current(marker(n), keys(n))]
    print(f"tour: {len(keys.jobs) - len(old)} of {len(keys.jobs)} runs are of this build", *old[:20], sep="\n  ")
    return int(bool(old))


# ----------------------------------------------------------------------------------------------------------- sheets

def frame(path, box=None, zoom=2):
    im = Image.open(path).convert("RGB")
    if box:
        im = im.crop(box)
    elif im.size[1] > 240 or zoom % 1:  # twice the lines
        return im.resize((int(320 * zoom), int(240 * zoom)), Image.LANCZOS)
    return im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)


def sheet(path, tiles, columns, rows):
    """Writes path_01.png ... with tiles [(label, [pictures side by side])]. A sheet is written again even when it is the
    same: its time tells qa_gate.py that it is of this build, its pixels that nothing changed."""
    size = columns * rows
    for k in range(0, len(tiles), size):
        part = tiles[k:k + size]
        cells = [(label, [f() if callable(f) else f for f in pics]) for label, pics in part]
        w = max(sum(p.width + 4 for p in pics) for _, pics in cells) + 6
        h = max(p.height for _, pics in cells for p in pics) + 15
        out = Image.new("RGB", (w * min(columns, len(part)), h * -(-len(part) // columns)), (70, 0, 70))
        draw = ImageDraw.Draw(out)
        for n, (label, pics) in enumerate(cells):
            x, y = n % columns * w, n // columns * h
            draw.text((x + 2, y + 1), label, fill=(255, 255, 255))
            for p in pics:
                out.paste(p, (x, y + 13))
                x += p.width + 4
        target = path.parent / f"{path.name}_{k // size + 1:02d}.png"
        target.parent.mkdir(parents=True, exist_ok=True)
        out.save(target, compress_level=3)


def pair(label, ours, original, zoom=2):
    pics = [lambda p=p: frame(p, zoom=zoom) for p in (ours, original) if p.exists()]
    return label, pics


def distinct(folder, pattern="shot_*.png", share=0.0):
    """The shots of a walk that differ from every one kept before in more than `share` of their pixels."""
    known, out = [], []
    for p in sorted(folder.glob(pattern)):
        a = np.asarray(Image.open(p).convert("L")).astype(np.int16)
        if all(a.shape != k.shape or (np.abs(a - k) > 16).mean() > share for k in known):
            known.append(a)
            out.append(p)
    return out


def group_of(scene):
    """The sheet a scene stands on: screens of one kind together."""
    if scene.startswith("walk_map"):
        return "walk_map"
    m = re.match(r"(gate_\d\d|status|story_menu|story|card|movie|message|album|song|epilogue|staff|save|load|option|name|title|walk_[a-z]+_?\d*)", scene)
    if m:
        return {"load": "save", "title": "name"}.get(m[1], re.sub(r"_\d\d$", "", m[1]) if m[1].startswith("gate") else m[1])
    return "battle_map" if re.match(r"battle_\d\d", scene) else "battle"


def draw_sheets(disc):
    """One disc's sheets, by kind. Returns the jobs for a process pool."""
    out = QA / f"disc{disc}/tour"
    work, groups = [], {}
    for d, scene in scene_rows():
        if d != disc:
            continue
        ours, theirs = (RUNS / f"{lang}/{d}/{scene}" for lang in CUES)
        tiles = groups.setdefault(group_of(scene), [])
        if scene.startswith("walk_"):
            share, zoom = (0.6, 1.5) if "map" in scene else (0.05, 2)
            tiles += [pair(f"{scene} {p.stem}", p, theirs / p.name, zoom) for p in distinct(ours, share=share)]
        else:
            tiles.append(pair(scene, ours / LAST_FRAME, theirs / LAST_FRAME))
    for group, tiles in groups.items():
        work.append((out / f"scene_{group}", tiles, *((2, 5) if group.startswith("walk_map") else (1, 4))))
    for scene in viewer.ids():
        n = int(scene[-2:])
        shots = sorted((QA / "viewer" / scene).glob("t_*.png"))
        if shots and (n in SECOND) == (disc == 2):
            work.append((out / f"talk_{scene}", [(p.stem, [lambda p=p: frame(p, (8, 170, 312, 230))]) for p in shots], 3, 14))
    if disc == 1:
        for kind in ("backgrounds", "portraits"):
            tiles = [pair(f"{kind} {p.stem}", p, RUNS / f"jp-gallery/{kind}" / p.name) for p in sorted((RUNS / f"gallery/{kind}").glob("g_*.png"))]
            work.append((out / f"gallery_{kind}", tiles, 1, 4))
        tiles = [(p.stem, [lambda p=p: frame(p, (8, 170, 312, 190))]) for p in sorted((RUNS / "gallery/speakers").glob("g_*.png"))]
        work.append((out / "gallery_speakers", tiles, 3, 30))
        tiles = []
        for p in sorted((RUNS / "names").glob("*")):
            tiles.append((p.name, [lambda p=p: frame(p / LAST_FRAME, (90, 28, 230, 56)), lambda p=p: frame(p / "mid.png", (8, 172, 162, 230))]))
        work.append((out / "names", tiles, 3, 14))
        tiles = [(p.name, [lambda p=p: frame(p / LAST_FRAME)]) for p in sorted((RUNS / "stress").glob("*"))]
        work.append((out / "stress", tiles, 2, 4))
    subs = [(f"{p.parent.name} {p.stem}", [lambda p=p: frame(p)]) for p in sorted((QA / "subs").glob("*/line_*.png"))
            if on_disc(p.parent.name) == disc]
    work.append((out / "subtitles", subs, 3, 4))
    for movie, (d, *_) in MOVIES.items():
        if d == disc:
            ours, theirs = (RUNS / f"movie/{movie}-{lang}" for lang in CUES)
            shots = distinct(ours, "f*.png", share=0.6 if movie == "MO32" else 0.1)  # MO32: MO00 without its credits
            work.append((out / f"movie_{movie}", [pair(f"{movie} {p.stem}", p, theirs / p.name, 1.5) for p in shots], 2, 5))
    if disc == 2:
        last = None
        tiles = []
        for p in sorted((QA / "roll").glob("f*.png")):  # one shot of each page: the first that stands still
            im = Image.open(p).convert("L").resize((40, 30))
            if last is not None and im.tobytes() == last[1] and last[0] not in [t[0] for t in tiles]:
                if not tiles or im.tobytes() != tiles[-1][2]:
                    tiles.append((p.stem, p, im.tobytes()))
            last = p.stem, im.tobytes()
        work.append((out / "staff_roll", [(n, [lambda p=p: Image.open(p).convert("RGB")]) for n, p, _ in tiles], 4, 4))
    return work


def on_disc(source):
    import subcheck
    return subcheck.scene(source)[0]


def write_sheets(args):
    """Draws the n-th part of a disc's sheets (in its own process: the tiles hold functions, which can't be sent)."""
    disc, part, parts = args
    work = sorted(draw_sheets(disc), key=lambda w: -len(w[1]))
    for path, tiles, columns, rows in work[part::parts]:
        sheet(path, tiles, columns, rows)
    return [w[0].name for w in work]


# --------------------------------------------------------------------------------------------------------- coverage

def credit(job):
    """Which texts a run's pictures may prove: kind -> test of the id. A technique only on its owner's own pages."""
    scene = job.split("/")[-1]
    m = re.match(r"(?:gate|status)_(\d\d)", scene)
    if scene == "story_25":
        return {"place": None}
    if re.match(r"(story|battle|card|movie|message|song|epilogue|walk_map|album)_\d+(_first|_last|_extra)?$|staff|title", scene):
        return {}  # pictures and message boxes: nothing that isn't proven elsewhere
    if job.startswith("gallery/backgrounds"):
        return {"place": None}
    if job.startswith("gallery/speakers"):
        return {"speaker": None, "talk name": None, "unit name": None}
    out = {k: None for k in ("technique help", "gate", "status page", "turn menu", "end of phase", "command", "command help",
                             "battle banner", "sortie prompt", "story prompt", "name entry prompt", "default name", "unit name",
                             "disc message", "movie title", "picture title", "album name", "chapter title", "option", "place", "objective")}
    if m:
        first = 0x80011940 + 0xA4 * int(m[1])
        out["technique"] = lambda i: first <= int(i, 16) < first + 0xA4
        out["weapon"] = None
    elif "robo" in scene:
        out["technique"] = out["weapon"] = None
    return out


def cover(job):
    """The ids proven by the pictures of one run."""
    rules = credit(job)
    texts = [e for e in seen.entries() if e[1] in rules and (rules[e[1]] is None or rules[e[1]](e[0]))]
    if not texts:
        return job, []
    shots = distinct(RUNS / job, "*.png")
    return job, sorted({i for p in shots for i in seen.in_shot(p, texts)})


def cover_names(k):
    attack, enemy, ids = names()[k]
    texts = {e[0]: e for e in seen.entries()}
    folder = RUNS / f"names/{k:02d}"
    mine = [texts[i] for i in ids]
    got = [i for p in (LAST_FRAME, "mid.png") for i in seen.in_shot(folder / p, mine)]
    return f"names/{k:02d}", sorted(set(got))


def cover_talk():
    """Every line of a message box that boxpixels.py finds drawn right."""
    import boxpixels
    texts = insert.messages(False)
    moved = viewer.moved_ids("build")
    original = {v: k for k, v in moved.items()}
    skip = {insert.NARRATION, *viewer.skips()}
    args = [(name, {i: t for i, t in d.items() if i not in skip}, original) for name, d in texts.items() if d]
    for job in args:
        name, _, left = boxpixels.scene(job)
        # objectives: the game's window is as wide as the viewer's, and scenes objective_NN show the first of each battle
        orders = [e for e in seen.entries() if e[1] == "objective" and name == f"battle_{int(e[0][1:3], 16):02d}"]
        orders = [e[0] for e in orders for p in (QA / "viewer" / name).glob(f"t_{moved.get(e[0], e[0])}*.png") if seen.in_shot(p, [e])]
        yield f"talk/{name}", sorted(set(job[1]) - {x[0] for x in left} | set(orders))


def write_cover(got):
    folder = QA / "cover"
    shutil.rmtree(folder, ignore_errors=True)
    # names that several records hold: the same letters in the same box are the same picture
    same = {}
    for i, kind, en in seen.entries():
        if kind in ("attack", "unit", "technique", "weapon"):
            same.setdefault((kind, en), []).append(i)
    twins = {i: ids for ids in same.values() for i in ids}
    for job, ids in got:
        ids = sorted({x for i in ids for x in twins.get(i, [i])})
        out = folder / job.replace("/", "__")
        out.mkdir(parents=True, exist_ok=True)
        (out / "log.txt").write_text("".join(f"TEXT {i}\n" for i in ids), encoding="utf-8", newline="\n")
    (ROOT / "build/strings.tsv").write_text("".join(f"{i}\t{i}\n" for i, _, en in seen.entries() if en.strip()), encoding="utf-8", newline="\n")


def make_sheets():
    for disc in (1, 2):
        shutil.rmtree(QA / f"disc{disc}/tour", ignore_errors=True)
    parts = 5
    en = [f"en/{d}/{s}" for d, s in scene_rows()] + ["gallery/backgrounds", "gallery/speakers"]
    with ProcessPoolExecutor(min(6, os.cpu_count() or 2)) as ex:  # ten ran out of memory (16 GB) beside other work
        drawn = [ex.submit(write_sheets, (d, p, parts)) for d in (1, 2) for p in range(parts)]
        found = [ex.submit(cover, j) for j in en] + [ex.submit(cover_names, k) for k in range(len(names()))]
        talk = list(cover_talk())
        write_cover([f.result() for f in found] + talk)
        for f in drawn:
            f.result()
    for disc in (1, 2):
        folder = QA / f"disc{disc}"
        subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/qa_gate.py"), "init", str(folder / "manifest.tsv"),
                        str(folder / "tour"), "--glob", "*.png", "--build", str(ROOT / f"build/gatekeepers_en_disc{disc}.bin")], check=True)
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["run", "sheets", "check", "list"])
    ap.add_argument("names", nargs="*")
    ap.add_argument("--jobs", type=int, default=10)
    a = ap.parse_args()
    if a.what == "list":
        print("\n".join(chosen(jobs(), a.names)))
        return 0
    return run(a.names, a.jobs) if a.what == "run" else make_sheets() if a.what == "sheets" else check()


if __name__ == "__main__":
    sys.exit(main())
