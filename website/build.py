"""Build the static explorer from the website sources."""
import hashlib
import json
from html import escape
from pathlib import Path
from shutil import copytree

ROOT = Path(__file__).resolve().parent
html = (ROOT / "template.html").read_text()
app_version = hashlib.sha256((ROOT / "app.js").read_bytes()).hexdigest()[:12]
html = html.replace("./app.js", f"./app.js?v={app_version}")
html = html.replace("/* STYLES */", (ROOT / "style.css").read_text())
data = json.loads((ROOT / "dist/research-data.json").read_text())
colors = {"fixed": "#a35413", "regressed": "#9d443b", "both_right": "#63785f", "both_wrong": "#c7cbbd"}
names = {"fixed": "Right fixes left", "regressed": "Right loses left", "both_right": "Both correct", "both_wrong": "Both incorrect"}
tiles = []
for index, item in enumerate(data["cases"]):
    left = item["methods"]["dense"]["correct"]
    right = item["methods"]["rrf_full"]["correct"]
    state = ("both_right" if right else "regressed") if left else ("fixed" if right else "both_wrong")
    x, y = (index % 14) * 36 + 2, (index // 14) * 36 + 2
    text_color = "#354032" if state == "both_wrong" else "#fdfbf7"
    tiles.append(
        f'<a class="query-tile" href="#q={item["id"]}&amp;left=dense&amp;right=rrf_full" '
        f'aria-label="Query {item["id"]}: {names[state]}"><title>Query {item["id"]}: '
        f'{escape(item["query"])}: {names[state]}</title><rect x="{x}" y="{y}" width="28" '
        f'height="28" rx="3" fill="{colors[state]}"/><text x="{x + 14}" y="{y + 18}" '
        f'text-anchor="middle" fill="{text_color}" style="font-size:calc(10px * var(--font-scale))">'
        f'{item["id"]}</text></a>'
    )
html = html.replace(
    '<p class="loading">Loading saved results…</p>',
    '<svg viewBox="0 0 500 248" role="group" '
    'aria-label="All 98 query outcomes, dense compared with full-text fusion">' + "".join(tiles) + '</svg>',
)
editor = (ROOT / "editor.html").read_text()
html = html.replace("<!-- EDITOR -->", editor)
(ROOT / "dist").mkdir(exist_ok=True)
(ROOT / "dist/index.html").write_text(html)
for name in ("app.js", "analysis.mjs"):
    (ROOT / "dist" / name).write_text((ROOT / name).read_text())
(ROOT / "dist/favicon.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="6" fill="#203c32"/><path d="M8 8h7v7H8zm9 0h7v7h-7zM8 17h7v7H8z" fill="#f7f4ed"/><path d="M17 17h7v7h-7z" fill="#d88d38"/></svg>')
copytree(ROOT / "fonts", ROOT / "dist/fonts", dirs_exist_ok=True)
(ROOT / "dist/.nojekyll").touch()
print("Built website/dist/index.html")
