"""Build a synthetic export with the deck's layout and check the links.

Run: python3 tools/test_talk_export_links.py
"""
import json, os, re, subprocess, sys, tempfile
from pptx import Presentation
from pptx.util import Emu

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PX = 9525 // 2  # 1920 px slide on a 10 in (9144000 EMU) wide page -> ~4762 EMU/px


def box(slide, x, y, w, h, t=""):
    s = slide.shapes.add_textbox(Emu(x * PX), Emu(y * PX), Emu(w * PX), Emu(h * PX))
    s.text_frame.text = t
    return s


def build(path):
    deck = json.load(open(os.path.join(ROOT, "deck/project/deck.json")))
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(1920 * PX), Emu(1080 * PX)
    blank = prs.slide_layouts[6]
    for sid in deck["order"]:
        html = open(os.path.join(ROOT, f"deck/project/slides/{sid}.html")).read()
        sl = prs.slides.add_slide(blank)
        box(sl, 96, 88, 640, 170, "Title " + sid)
        box(sl, 1700, 26, 124, 30, re.search(r">(\d+ / \d+)<", html).group(1))
        for j, r in enumerate(re.findall(r">(slides \d+–\d+)<", html)):
            y = 150 + j * 82
            box(sl, 800, y, 1024, 70)                 # row background
            box(sl, 822, y + 12, 44, 44, str(j + 1))  # number
            box(sl, 886, y + 12, 600, 44, "part")     # name
            box(sl, 1612, y + 14, 190, 40, r)         # range
        for j, m in enumerate(re.findall(r">(\d+ min)<", html)):
            y = 260 + j * 76
            box(sl, 96, y, 1728, 66)
            box(sl, 118, y + 10, 44, 44, str(j + 1))
            box(sl, 1600, y + 12, 200, 40, m)
    prs.save(path)
    return deck


def target(shape, prs):
    a = shape.click_action
    if a.target_slide is None:
        return None
    return list(prs.slides).index(a.target_slide) + 1


LAB = 'white-space: pre; overflow-wrap: normal; text-align: right; overflow-y: visible;">'


def build_html(path):
    deck = json.load(open(os.path.join(ROOT, "deck/project/deck.json")))
    out = ["<html><body>"]
    for n, sid in enumerate(deck["order"], 1):
        html = open(os.path.join(ROOT, f"deck/project/slides/{sid}.html")).read()
        rows = re.findall(r">(slides \d+–\d+|\d+ min)<", html)
        body = "".join(f'<div data-node-path="1.{k}" style="display: flex;"><p>{r}</p></div>' for k, r in enumerate(rows))
        label = re.search(r">(\d+ / \d+)<", html).group(1)
        out.append(f'<section class="deck-slide" id="{n}"><div style="{LAB}{label}</div>{body}</section>')
    open(path, "w").write("".join(out) + "</body></html>")


def check_html():
    d = tempfile.mkdtemp()
    src, dst = os.path.join(d, "in.html"), os.path.join(d, "out.html")
    build_html(src)
    subprocess.run([sys.executable, os.path.join(ROOT, "tools/talk_export_links.py"), src, dst], check=True)
    errors = []
    for sec in re.findall(r'<section class="deck-slide" id="(\d+)">(.*?)</section>', open(dst).read()):
        n, body = int(sec[0]), sec[1]
        k = int(re.search(r"(\d+) / \d+", body).group(1))
        want = 2 if n - k + 1 == 1 else n - k + 1
        lab = re.search(r'<a href="#(\d+)" title="Back', body)
        if want != n and (not lab or int(lab.group(1)) != want):
            errors.append(f"html slide {n}: label")
        for m in re.finditer(r'<div data-node-path="1\.(\d)"[^>]*>(<a href="#(\d+)")?[^<]*<p>([^<]*)</p>', body):
            r = re.match(r"slides (\d+)", m.group(4))
            want = int(r.group(1)) if r else [3, 10, 23, 32, 38, 44, 50, 56, 61][int(m.group(1))]
            got = int(m.group(3)) if m.group(3) else None
            if (want == n and got) or (want != n and got != want):
                errors.append(f"html slide {n}: row {m.group(4)} -> {got}")
    if errors:
        sys.exit("\n".join(errors))
    print("html links correct")


def main():
    d = tempfile.mkdtemp()
    src, dst = os.path.join(d, "in.pptx"), os.path.join(d, "out.pptx")
    build(src)
    subprocess.run([sys.executable, os.path.join(ROOT, "tools/talk_export_links.py"), src, dst], check=True)
    prs = Presentation(dst)
    slides = list(prs.slides)
    errors = []
    for i, sl in enumerate(slides, 1):
        shapes = list(sl.shapes)
        label = shapes[1]
        k = int(label.text_frame.text.split("/")[0])
        want = 2 if i - k + 1 == 1 else i - k + 1
        got = target(label, prs)
        if want != i and got != want:
            errors.append(f"slide {i}: label -> {got}, want {want}")
        if target(shapes[0], prs) is not None:
            errors.append(f"slide {i}: title linked")
        for s in shapes[2:]:
            t = s.text_frame.text
            m = re.match(r"slides (\d+)", t)
            if m:
                want = int(m.group(1))
                got = target(s, prs)
                if want == i and got is not None:
                    errors.append(f"slide {i}: current row linked")
                if want != i and got != want:
                    errors.append(f"slide {i}: row {t} -> {got}")
    plan_targets = sorted({target(s, prs) for s in list(slides[1].shapes)[2:]})
    print("plan rows go to", plan_targets)
    if errors:
        sys.exit("\n".join(errors))
    print("pptx links correct")
    check_html()


if __name__ == "__main__":
    main()
