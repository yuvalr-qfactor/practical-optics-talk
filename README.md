# Practical Optics for Physicists — talk

Slide deck "Practical Optics for Physicists"
([artifact](https://claude.ai/artifact/M4XQJJfBg4W4vTU64U256z)), 67 slides in nine parts.

| Path | What |
|---|---|
| `deck/project/` | Deck source from the artifact: `deck.json` (order, sections) and one HTML file per slide |
| `exports/` | Exports from the Slides viewer (Share › Export: PowerPoint and HTML), one `.pptx` and one `.html`; a copy that already has links is fine, the script relinks it |
| `Practical_Optics_for_Physicists_links.pptx` / `.html` | The same exports with section links added (written by the Action) |
| `tools/talk_export_links.py` | Adds the links |
| `tools/test_talk_export_links.py` | Checks the script on synthetic exports built from `deck/` |

## Section links

The Slides viewer cannot jump between slides, so the exported copies get the links:

- the nine rows of the Plan slide go to the first slide of each part;
- on each section header slide, the rows for the other parts go to those parts;
- the "k / n" label at the top right of every slide goes back to its section header
  (to the Plan for the cover and the Plan).

The script reads the section starts from the "k / n" labels, so reordering or adding
slides needs no change to it.

## Live copies for viewers

On every update of `main` the Action publishes the linked copies on GitHub Pages:

- deck: https://yuvalr-qfactor.github.io/practical-optics-talk/
- PowerPoint: https://yuvalr-qfactor.github.io/practical-optics-talk/Practical_Optics_for_Physicists.pptx

Add `#N` to the deck address to open slide N (e.g. `…/practical-optics-talk/#38`).
Pages must be enabled once: Settings › Pages › Source: **GitHub Actions**.

## Updating

1. Export the deck as PowerPoint and HTML, and replace the two files in `exports/`.
2. Push to `main`. The **Link exports** Action runs the script, commits the linked copies and republishes the site (about a minute).

To run it locally:

```bash
pip install python-pptx
python tools/talk_export_links.py exports/<file>.pptx Practical_Optics_for_Physicists_links.pptx
python tools/talk_export_links.py exports/<file>.html Practical_Optics_for_Physicists_links.html
```
