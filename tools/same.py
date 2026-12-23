"""Japanese lines that stand more than once and have different English, for one speaker or several.

    python -X utf8 tools/same.py [--min 8]      # lines of at least 8 characters; groups, most copies first
"""
import argparse
import collections
import re

import batches


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--min", type=int, default=8)
    a = ap.parse_args()
    groups = collections.defaultdict(lambda: collections.defaultdict(list))
    for e in batches.index().values():
        jp = re.sub(r"\[nl\]|[\s　]", "", e["jp"])
        if len(jp) >= a.min and e.get("en"):
            groups[jp][re.sub(r"\s+", " ", e["en"].replace("[nl]", " ").strip())].append((e["id"], e.get("speaker", "")))
    bad = [(jp, en) for jp, en in groups.items() if len(en) > 1]
    for jp, en in sorted(bad, key=lambda g: -sum(map(len, g[1].values()))):
        print(f"# {jp}")
        for text, ids in sorted(en.items(), key=lambda t: -len(t[1])):
            print(f"  {len(ids)}x {text}   [{' '.join(f'{i}:{s}' for i, s in ids[:6])}]")
    print(f"{len(bad)} lines with more than one English")


if __name__ == "__main__":
    main()
