#!/usr/bin/env python3
"""Rebuild the navigation parts of every slide from the deck's order and sections.

Run after adding, removing or moving slides or sections. For each slide in
deck/project/deck.json it rewrites:
  * the segmented progress bar at the top (one segment per slide of its section:
    done blue, current orange, to come grey; dark colours on the cover);
  * the "k / n" label at top right (position within the section, the cover and
    the plan being section 0);
  * on each section header slide, the "Section 0N" eyebrow and the list of all
    parts with their slide ranges, the current part highlighted.

Part names come from the Plan slide (the bold name in each of its rows), in
order, so renaming a part means editing the Plan slide and rerunning this.
A slide that lacks the bar or label (e.g. one added in the editor) gets them.
Only files whose content changes are written; their paths are printed.

Usage: build_toc.py [DECK_DIR]   (default: deck/project)
"""
import json
import os
import re
import sys

BLUE, ORANGE, GREY = "#2B6CB0", "#D9822B", "#DDD8CC"
COVER_CURRENT, COVER_TODO, COVER_LABEL, LABEL = "#F6F4EF", "#3A4652", "#C9D3DC", "#5F6875"
PLAN_ID = "roadmap"

BAR = re.compile(
    r'<div style="position:absolute; left:96px; top:36px; width:1588px; height:10px; display:flex; gap:8px">'
    r'(?:<div style="flex:1; height:10px; border-radius:5px; background:#[0-9A-Fa-f]{6}"></div>)*</div>')
LABEL_RE = re.compile(r'<p style="position:absolute; left:1700px; top:26px;[^"]*">\d+ / \d+</p>')
EYEBROW = re.compile(r'(text-transform:uppercase; color:#2B6CB0">Section )\d+(</p>)')
ROWS = re.compile(r'<div style="flex:1; display:flex; flex-direction:column; gap:10px">.*?</p></div></div>(?=\n)', re.S)
PLAN_NAME = re.compile(r'width:500px">([^<]+)</p>')


def bar(k, n, cover):
    cur, todo = (COVER_CURRENT, COVER_TODO) if cover else (ORANGE, GREY)
    seg = '<div style="flex:1; height:10px; border-radius:5px; background:{}"></div>'
    return ('<div style="position:absolute; left:96px; top:36px; width:1588px; height:10px; display:flex; gap:8px">'
            + "".join(seg.format(BLUE if i < k else cur if i == k else todo) for i in range(1, n + 1)) + "</div>")


def label(k, n, cover):
    return ('<p style="position:absolute; left:1700px; top:26px; width:124px; font-family:Inter, Arial, sans-serif; '
            'font-size:24px; line-height:1.2; text-align:right; white-space:nowrap; '
            f'color:{COVER_LABEL if cover else LABEL}">{k} / {n}</p>')


def row(num, name, a, b, current):
    if current:
        bg, c_num, c_name, w, c_rng = "background:#2B6CB0", "#F6F4EF", "#F6F4EF", " font-weight:600;", "#D6E2EF"
    else:
        bg, c_num, c_name, w, c_rng = "background:#FBFAF7; border:1px solid #DDD8CC", "#2B6CB0", "#4A5562", "", "#5F6875"
    rng = f"slide {a}" if a == b else f"slides {a}–{b}"
    return (f'<div style="display:flex; gap:20px; align-items:baseline; padding:12px 22px; {bg}; border-radius:12px">'
            f'<p style="width:44px; font-family:\'Source Serif 4\', Georgia, serif; font-size:32px; font-weight:600; color:{c_num}">{num}</p>'
            f'<p style="flex:1; font-size:30px;{w} color:{c_name}">{name}</p>'
            f'<p style="width:190px; text-align:right; font-size:26px; color:{c_rng}">{rng}</p></div>')


def insert_nav(html, nav):
    """Put the bar and label just before the speaker notes, or before </section>."""
    at = html.find("<aside>")
    if at < 0:
        at = html.rfind("</section>")
    if at < 0:
        sys.exit("slide without </section>")
    return html[:at] + nav + "\n" + html[at:]


def main(deck_dir):
    deck = json.load(open(os.path.join(deck_dir, "deck.json"), encoding="utf-8"))
    order = deck["order"]
    pos = {sid: i for i, sid in enumerate(order)}
    starts = sorted(pos[s["start"]] for s in deck["sections"].values())
    if not starts or starts[0] != 0:
        sys.exit("the first section must start at the first slide")
    bounds = list(zip(starts, starts[1:] + [len(order)]))  # [first, end) per section, 0-based

    path = lambda sid: os.path.join(deck_dir, "slides", sid + ".html")
    plan_html = open(path(PLAN_ID), encoding="utf-8").read()
    names = PLAN_NAME.findall(plan_html)
    if len(names) != len(bounds) - 1:
        sys.exit(f"Plan slide lists {len(names)} parts but the deck has {len(bounds) - 1} sections after the opening")

    changed = []
    for si, (first, end) in enumerate(bounds):
        n = end - first
        for idx in range(first, end):
            sid, k, cover = order[idx], idx - first + 1, idx == 0
            old = html = open(path(sid), encoding="utf-8").read()
            new_bar, new_label = bar(k, n, cover), label(k, n, cover)
            has_bar, has_label = BAR.search(html), LABEL_RE.search(html)
            if has_bar:
                html = BAR.sub(lambda m: new_bar, html, count=1)
            if has_label:
                html = LABEL_RE.sub(lambda m: new_label, html, count=1)
            missing = ("" if has_bar else new_bar + "\n") + ("" if has_label else new_label)
            if missing:
                html = insert_nav(html, missing.rstrip("\n"))
            if si > 0 and k == 1:  # section header slide
                if not ROWS.search(html):
                    sys.exit(f"section header {sid}: no parts list to update (copy one from another section slide)")
                rows = "".join(row(j, names[j - 1], bounds[j][0] + 1, bounds[j][1], j == si)
                               for j in range(1, len(bounds)))
                html = ROWS.sub(lambda m: '<div style="flex:1; display:flex; flex-direction:column; gap:10px">'
                                + rows + "</div>", html, count=1)
                html = EYEBROW.sub(lambda m: f"{m.group(1)}{si:02d}{m.group(2)}", html, count=1)
            if html != old:
                open(path(sid), "w", encoding="utf-8").write(html)
                changed.append(f"slides/{sid}.html")

    print(f"{len(order)} slides, sections start at {[s + 1 for s in starts]}")
    print("changed:", " ".join(changed) if changed else "nothing")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "deck/project")
