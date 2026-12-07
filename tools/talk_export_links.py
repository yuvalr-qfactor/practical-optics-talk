#!/usr/bin/env python3
"""Add in-deck section links to a PowerPoint or HTML export of the talk.

The Slides viewer cannot jump between slides, so the exported copy gets the links:
  * Plan slide (slide 2): each of its nine rows -> first slide of that part.
  * Section header slides: every row that is not the current section -> that
    part's first slide (target read from the row's "slides a–b" text).
  * The "k / n" label on every slide -> its section header (the plan for the
    cover and the plan).

Nothing is hard-coded: section starts come from the "k / n" labels (a slide
with k = 1 starts a section), so reordering the deck needs no edit here.

Usage: talk_export_links.py IN.pptx|IN.html OUT
"""
import re
import sys

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

LABEL = re.compile(r"^\s*(\d+)\s*/\s*(\d+)\s*$")
RANGE = re.compile(r"^\s*slides\s+(\d+)\s*[–-]\s*(\d+)\s*$")
MINUTES = re.compile(r"^\s*\d+\s*min\s*$")
NUMBER = re.compile(r"^\s*(\d)\s*$")


def leaves(shapes):
    for s in shapes:
        if s.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from leaves(s.shapes)
        else:
            yield s


def text(s):
    return s.text_frame.text.strip() if s.has_text_frame else ""


def vcenter(s):
    return s.top + s.height / 2


def row_shapes(shapes, anchor, min_left=0):
    """Shapes on anchor's row: they cover its vertical centre, are at most
    3x its height (excludes titles and backgrounds) and start at min_left or
    further right (excludes the title column on section slides)."""
    y = vcenter(anchor)
    return [s for s in shapes
            if s.top is not None and s.height is not None
            and s.height <= 3 * anchor.height
            and s.top <= y <= s.top + s.height
            and s.left >= min_left]


def link(shape, slide):
    shape.click_action.target_slide = slide


def pptx_links(src, dst):
    prs = Presentation(src)
    slides = list(prs.slides)

    labels = {}
    for i, sl in enumerate(slides, 1):
        for s in leaves(sl.shapes):
            m = LABEL.match(text(s))
            if m and s.top is not None and s.top < 0.15 * prs.slide_height:
                labels[i] = (s, int(m.group(1)), int(m.group(2)))
                break
    missing = [i for i in range(1, len(slides) + 1) if i not in labels]
    if missing:
        sys.exit(f"no 'k / n' label on slides {missing}")

    starts = [i for i in sorted(labels) if labels[i][1] == 1]  # cover, then the 9 part headers
    plan = 2
    n_links = 0

    # labels -> section header (plan for section 0)
    for i, (s, k, _) in labels.items():
        target = i - k + 1
        if target == starts[0]:
            target = plan
        if target != i:
            link(s, slides[target - 1])
            n_links += 1

    # plan slide rows: anchor on the "N min" cell, part number in the same row
    shapes = list(leaves(slides[plan - 1].shapes))
    for a in shapes:
        if not MINUTES.match(text(a)):
            continue
        row = row_shapes(shapes, a)
        nums = [int(NUMBER.match(text(s)).group(1)) for s in row if NUMBER.match(text(s))]
        if len(nums) != 1 or nums[0] >= len(starts):
            sys.exit(f"plan slide: cannot read part number in row of {text(a)!r}")
        for s in row:
            link(s, slides[starts[nums[0]] - 1])
            n_links += 1

    # section header rows: anchor on "slides a–b"
    for i in starts[1:]:
        shapes = list(leaves(slides[i - 1].shapes))
        for a in shapes:
            m = RANGE.match(text(a))
            if not m or int(m.group(1)) == i:
                continue
            for s in row_shapes(shapes, a, min_left=0.35 * prs.slide_width):
                link(s, slides[int(m.group(1)) - 1])
                n_links += 1

    prs.save(dst)
    print(f"{dst}: {len(slides)} slides, sections start at {starts}, {n_links} shapes linked")


# ---------------------------------------------------------------- HTML export
H_SECTION = re.compile(r'(?=<section class="deck-slide" id="\d+")')
H_ID = re.compile(r'<section class="deck-slide" id="(\d+)"')
H_LABEL = re.compile(r'(white-space: pre; overflow-wrap: normal; text-align: right; overflow-y: visible;">)(\d+) / (\d+)</div>')
H_ROW = re.compile(r'<div data-node-path="1\.(\d)" style="([^"]*)">')


def html_unlink(s):
    """Remove links added by an earlier run, so a linked copy can be relinked."""
    s = re.sub(r'<a href="#\d+"[^>]*style="position:absolute; inset:0;[^"]*"></a>', "", s)
    s = re.sub(r'(<div data-node-path="1\.\d" style="[^"]*?) position: relative;">', r'\1">', s)
    s = re.sub(r'<a href="#\d+" title="Back to the section start"[^>]*>(\d+ / \d+)</a>', r"\1", s)
    return s


def html_links(src, dst):
    s = html_unlink(open(src, encoding="utf-8").read())
    parts = H_SECTION.split(s)
    head, slides = parts[0], parts[1:]
    if not slides:
        sys.exit("no <section class=\"deck-slide\"> in the HTML export")
    num, k_of = [], {}
    for part in slides:
        n = int(H_ID.match(part).group(1))
        num.append(n)
        m = H_LABEL.search(part[:part.index("</section>")])
        if not m:
            sys.exit(f"HTML slide {n}: no 'k / n' label")
        k_of[n] = int(m.group(2))
    starts = [n for n in num if k_of[n] == 1]
    plan = 2
    home = lambda n: plan if n - k_of[n] + 1 == starts[0] else n - k_of[n] + 1
    count = {"rows": 0, "labels": 0}
    out = [head]
    for n, part in zip(num, slides):
        end = part.index("</section>")
        sec, rest = part[:end], part[end:]
        if n == plan or n in starts[1:]:
            cur = starts.index(n) - 1 if n in starts else -1

            def row(m):
                k = int(m.group(1))
                if k == cur or k + 1 >= len(starts):
                    return m.group(0)
                count["rows"] += 1
                return (f'<div data-node-path="1.{k}" style="{m.group(2)} position: relative;">'
                        f'<a href="#{starts[k + 1]}" aria-label="Go to section {k + 1}" '
                        'style="position:absolute; inset:0; z-index:2; cursor:pointer; border-radius:12px;"></a>')
            sec = H_ROW.sub(row, sec)
        if home(n) != n:
            def lab(m):
                count["labels"] += 1
                return (f'{m.group(1)}<a href="#{home(n)}" title="Back to the section start" '
                        f'style="color:inherit; text-decoration:none; cursor:pointer;">{m.group(2)} / {m.group(3)}</a></div>')
            sec = H_LABEL.sub(lab, sec, count=1)
        out.append(sec + rest)
    open(dst, "w", encoding="utf-8").write("".join(out))
    print(f"{dst}: {len(num)} slides, sections start at {starts}, {count}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, dst = sys.argv[1:]
    (html_links if src.lower().endswith((".html", ".htm")) else pptx_links)(src, dst)
