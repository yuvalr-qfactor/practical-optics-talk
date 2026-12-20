"""Check build_toc.py on a copy of the deck after a reorder and an added slide.

Run: python3 tools/test_build_toc.py
"""
import json, os, re, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = [sys.executable, os.path.join(ROOT, "tools/build_toc.py")]


def run(d):
    return subprocess.run(BUILD + [d], check=True, capture_output=True, text=True).stdout


def main():
    d = os.path.join(tempfile.mkdtemp(), "project")
    shutil.copytree(os.path.join(ROOT, "deck/project"), d)
    assert "changed: nothing" in run(d), "deck as published should already be up to date"

    deck = json.load(open(f"{d}/deck.json"))
    order = deck["order"]
    order.remove("airy")                                   # move a slide back one section
    order.insert(order.index("6b6d2a04"), "airy")
    order.insert(order.index("fib-which"), "new-x")        # add a slide with no bar or label
    open(f"{d}/slides/new-x.html", "w").write('<section id="new-x"><h2>New</h2>\n<aside>n</aside>\n</section>')
    json.dump(deck, open(f"{d}/deck.json", "w"))
    out = run(d)
    print(out.strip())

    pos = {s: i for i, s in enumerate(order)}
    starts = sorted(pos[s["start"]] for s in deck["sections"].values())
    bounds = list(zip(starts, starts[1:] + [len(order)]))
    errors = []
    for si, (a, b) in enumerate(bounds):
        for i in range(a, b):
            h = open(f"{d}/slides/{order[i]}.html").read()
            k, n = i - a + 1, b - a
            if not re.search(rf">{k} / {n}</p>", h):
                errors.append(f"{order[i]}: label")
            segs = re.findall(r'flex:1; height:10px; border-radius:5px; background:(#\w+)', h)
            if len(segs) != n or (i and segs[k - 1] != "#D9822B"):
                errors.append(f"{order[i]}: bar {segs}")
            if si and k == 1:
                want = [f"slides {x + 1}–{y}" if y > x + 1 else f"slide {x + 1}" for x, y in bounds[1:]]
                if re.findall(r">(slides? \d+(?:–\d+)?)</p>", h) != want:
                    errors.append(f"{order[i]}: ranges")
                if f">Section {si:02d}</p>" not in h:
                    errors.append(f"{order[i]}: eyebrow")
                cur = re.findall(r'background:#2B6CB0; border-radius:12px"><p[^>]*>(\d+)</p>', h)
                if cur != [str(si)]:
                    errors.append(f"{order[i]}: highlighted row {cur}")
    if "changed: nothing" not in run(d):
        errors.append("second run changed files")
    if errors:
        sys.exit("\n".join(errors))
    print("toc rebuild correct")


if __name__ == "__main__":
    main()
