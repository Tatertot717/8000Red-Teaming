# Slides (first draft)

**Status: first draft, generated with Claude (Anthropic's AI assistant) from our code and results. Not final; edit freely.**

Presentation on 11/10, about 25 minutes, 21 slides. Speaker notes are tagged [Tate], [Yutong] or [Both].

| File | What it is |
|---|---|
| `ICV_slides_draft.pdf` | All 21 slides as a PDF (rendered images, no notes) |
| `ICV_slides_draft.html` | Same slides in a browser: arrow keys or click to move, `N` shows speaker notes. Download and open locally. |
| `speaker_notes.md` | Speaker notes for every slide |
| `src/` | Source: `deck.json` (order), one HTML file per slide, and `build_slides.py` (`python3 src/build_slides.py src <out_dir>` rebuilds the HTML viewer, notes and per-slide pages; the PDF is headless-Firefox screenshots of those pages) |

All numbers come from `results/local_qwen7b_t0.csv` (Qwen2.5-7B, temperature 0); see the top-level README.
