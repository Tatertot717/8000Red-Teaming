"""Build repo copies of the deck: standalone HTML viewer, per-slide pages for PDF
rendering, and speaker notes as Markdown.

usage: python3 build_slides.py <deck_project_dir> <out_dir>
"""
import html
import json
import re
import sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
deck = json.loads((src / "deck.json").read_text())
fonts = "\n".join(f'<link rel="stylesheet" href="{f["href"]}">' for f in deck["faces"].values())
BASE = """*{box-sizing:border-box;margin:0;padding:0}
html,body{background:#111}
section{width:1920px;height:1080px;overflow:hidden;position:relative}
aside{display:none}
table{border-collapse:collapse}
th,td{padding:10px 16px;vertical-align:top;border-bottom:1px solid #d6d1c6}
th{font-weight:600}"""

slides = []
for sid in deck["order"]:
    raw = (src / "slides" / f"{sid}.html").read_text()
    note = re.search(r"<aside>(.*?)</aside>", raw, re.S)
    slides.append((sid, raw, html.unescape(note.group(1).strip()) if note else ""))

# One page per slide, used for screenshots.
pages = out / "_pages"
pages.mkdir(parents=True, exist_ok=True)
for i, (sid, raw, _) in enumerate(slides, 1):
    (pages / f"{i:02d}-{sid}.html").write_text(
        f"<!doctype html><html><head><meta charset='utf-8'>{fonts}<style>{BASE}</style></head>"
        f"<body>{raw}</body></html>")

# Standalone viewer: arrow keys / click to move, N toggles speaker notes.
body = "\n".join(raw for _, raw, _ in slides)
(out / "deck.html").write_text(f"""<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(deck["title"])}</title>
{fonts}
<style>{BASE}
body{{overflow:hidden;height:100vh}}
#stage{{position:absolute;left:50%;top:50%;width:1920px;height:1080px;transform-origin:center}}
#stage section{{position:absolute;inset:0;display:none!important}}
#stage section.on{{display:flex!important}}
#notes{{position:fixed;left:0;right:0;bottom:0;max-height:35vh;overflow:auto;background:#000c;color:#eee;
  font:16px/1.5 'IBM Plex Sans',sans-serif;padding:12px 20px;display:none}}
#count{{position:fixed;right:12px;bottom:8px;color:#888;font:13px sans-serif}}
</style></head><body>
<div id="stage">
{body}
</div>
<div id="notes"></div><div id="count"></div>
<script>
const S=[...document.querySelectorAll('#stage section')],N=document.getElementById('notes'),C=document.getElementById('count');
let i=Math.max(0,Math.min(S.length-1,(parseInt(location.hash.slice(1))||1)-1));
function fit(){{const k=Math.min(innerWidth/1920,innerHeight/1080);document.getElementById('stage').style.transform=`translate(-50%,-50%) scale(${{k}})`}}
function show(){{S.forEach((s,j)=>s.classList.toggle('on',j===i));const a=S[i].querySelector('aside');
  N.textContent=a?a.textContent:'';C.textContent=`${{i+1}} / ${{S.length}}  ·  N: notes`;history.replaceState(null,'','#'+(i+1))}}
addEventListener('keydown',e=>{{if(['ArrowRight','PageDown',' '].includes(e.key))i=Math.min(S.length-1,i+1);
  else if(['ArrowLeft','PageUp'].includes(e.key))i=Math.max(0,i-1);
  else if(e.key==='n'||e.key==='N')N.style.display=N.style.display==='block'?'none':'block';show()}});
addEventListener('click',e=>{{if(e.target.closest('#notes'))return;i=e.clientX<innerWidth/3?Math.max(0,i-1):Math.min(S.length-1,i+1);show()}});
addEventListener('resize',fit);fit();show();
</script></body></html>
""")

# Speaker notes.
lines = [f"# {deck['title']} — speaker notes", "",
         "First draft generated with Claude. Tags show the planned speaker.", ""]
for i, (sid, raw, note) in enumerate(slides, 1):
    h = re.search(r"<h[12][^>]*>(.*?)</h[12]>", raw, re.S)
    title = re.sub(r"<[^>]+>", " ", h.group(1)) if h else sid
    title = re.sub(r"\s+", " ", html.unescape(title)).strip()
    lines += [f"## {i}. {title}", "", note or "_(no notes)_", ""]
(out / "speaker_notes.md").write_text("\n".join(lines))
print(f"{len(slides)} slides")
