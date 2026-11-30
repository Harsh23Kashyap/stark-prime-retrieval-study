"""Build the static explorer from the website sources."""

import base64
import hashlib
import json
import re
import zipfile
from html import escape
from pathlib import Path
from shutil import copytree

ROOT = Path(__file__).resolve().parent
html = (ROOT / "template.html").read_text()
app_version = hashlib.sha256((ROOT / "app.js").read_bytes()).hexdigest()[:12]
html = html.replace("./app.js", f"./app.js?v={app_version}")
html = html.replace(
    "/* STYLES */",
    (ROOT / "style.css").read_text()
    + (ROOT / "lab.css").read_text()
    + (ROOT / "review.css").read_text()
    + (ROOT / "reading.css").read_text(),
)
data = json.loads((ROOT / "dist/research-data.json").read_text())
colors = {
    "fixed": "#a35413",
    "regressed": "#9d443b",
    "both_right": "#63785f",
    "both_wrong": "#c7cbbd",
}
names = {
    "fixed": "Right fixes left",
    "regressed": "Right loses left",
    "both_right": "Both correct",
    "both_wrong": "Both incorrect",
}
tiles = []
for index, item in enumerate(data["cases"]):
    left = item["methods"]["dense"]["correct"]
    right = item["methods"]["rrf_full"]["correct"]
    state = (
        ("both_right" if right else "regressed") if left else ("fixed" if right else "both_wrong")
    )
    x, y = (index % 14) * 36 + 2, (index // 14) * 36 + 2
    text_color = "#354032" if state == "both_wrong" else "#fdfbf7"
    tiles.append(
        f'<a class="query-tile" href="#q={item["id"]}&amp;left=dense&amp;right=rrf_full" '
        f'aria-label="Query {item["id"]}: {names[state]}"><title>Query {item["id"]}: '
        f'{escape(item["query"])}: {names[state]}</title><rect x="{x}" y="{y}" width="28" '
        f'height="28" rx="3" fill="{colors[state]}"/><text x="{x + 14}" y="{y + 18}" '
        f'text-anchor="middle" fill="{text_color}" style="font-size:calc(10px * var(--font-scale))">'
        f"{item['id']}</text></a>"
    )
html = html.replace(
    '<p class="loading">Loading saved results…</p>',
    '<svg viewBox="0 0 500 248" role="group" '
    'aria-label="All 98 query outcomes, dense compared with full-text fusion">'
    + "".join(tiles)
    + "</svg>",
)

routing = json.loads((ROOT.parent / "results/type-routing.json").read_text())
route_tiles = []
for index, row in enumerate(routing["rows"]):
    state = (
        "fixed" if row["outcome"] == "fixed" else "original" if row["before_correct"] else "wrong"
    )
    fill = {"fixed": "#a35413", "original": "#63785f", "wrong": "#c7cbbd"}[state]
    x, y = (index % 14) * 34 + 2, (index // 14) * 34 + 2
    route_tiles.append(
        f'<a href="#routing-lab" data-route-query="{row["id"]}" class="routing-tile" aria-label="Routing query {row["id"]}: {state}"><title>Query {row["id"]}: {escape(row["query"])}</title><rect x="{x}" y="{y}" width="26" height="26" rx="3" fill="{fill}"/><text x="{x + 13}" y="{y + 17}" text-anchor="middle" fill="{"#f8f7f2" if state != "wrong" else "#354032"}" style="font-size:calc(9px * var(--font-scale))">{row["id"]}</text></a>'
    )
routing_html = (
    (ROOT / "routing.html")
    .read_text()
    .replace(
        "<!-- ROUTING_MAP -->",
        '<svg viewBox="0 0 478 236" role="group" aria-label="All 98 exploratory routing outcomes">'
        + "".join(route_tiles)
        + "</svg>",
    )
)
html = html.replace("<!-- ROUTING_LAB -->", routing_html)
summary = json.loads(
    (ROOT.parent / "experiments/type-routing-v2/runs/02/results/summary.json").read_text()
)
table_rows = "".join(
    f'<tr><th scope="row">{name}</th><td>{round(summary["methods"][key]["hit1"] * 512)} / 512</td>'
    f"<td>{summary['methods'][key]['hit1']:.2%}</td><td>{summary['methods'][key]['recall20']:.2%}</td></tr>"
    for key, name in [
        ("dense", "Dense BGE"),
        ("bm25_full", "Full-text BM25"),
        ("rrf_full", "Full-text fusion"),
        ("typed_bm25", "Typed BM25"),
        ("typed_rrf", "Typed fusion"),
    ]
)
review = (
    (ROOT / "review.html")
    .read_text()
    .replace(
        "<!-- PILOT_TABLE -->",
        '<table><caption>Previously unused synthetic cohort, n = 512</caption><thead><tr><th scope="col">Method</th><th scope="col">Correct first answers</th><th scope="col">Hit@1</th><th scope="col">Mean Recall@20</th></tr></thead><tbody>'
        + table_rows
        + "</tbody></table>",
    )
)
review_desk, pilot_marker, pilot_body = review.partition('<section\n  id="pilot-result"')
assert pilot_marker, "Keep the review workspace and experiment result independently reachable"
html = html.replace("<!-- REVIEW_DESK -->", review_desk)
html = html.replace("<!-- PILOT_RESULT -->", pilot_marker + pilot_body)
html = html.replace("LAB_VERSION", hashlib.sha256((ROOT / "lab.js").read_bytes()).hexdigest()[:12])

editor = (ROOT / "editor.html").read_text()
html = html.replace("<!-- EDITOR -->", editor)
(ROOT / "dist").mkdir(exist_ok=True)
versions = {}
for name in ("app.js", "analysis.mjs", "lab.js", "motion.js", "review.js", "review-model.mjs", "reading.js"):
    (ROOT / "dist" / name).write_text((ROOT / name).read_text())
for name in ("analysis.mjs", "motion.js", "review-model.mjs", "reading.js", "app.js", "lab.js", "review.js"):
    code = (ROOT / name).read_text()
    if name == "review.js":
        data_version = hashlib.sha256((ROOT / "dist/review-data.json").read_bytes()).hexdigest()[
            :12
        ]
        node_hash = hashlib.sha256()
        for shard in sorted((ROOT / "dist/review-nodes").glob("*.json")):
            node_hash.update(shard.name.encode())
            node_hash.update(shard.read_bytes())
        code = code.replace('"./review-data.json"', f'"./review-data.json?v={data_version}"')
        code = code.replace(
            "./review-nodes/${bucket}.json",
            "./review-nodes/${bucket}.json?v=" + node_hash.hexdigest()[:12],
        )
    for dependency, version in versions.items():
        code = code.replace(f'"./{dependency}"', f'"./{dependency}?v={version}"')
    (ROOT / "dist" / name).write_text(code)
    versions[name] = hashlib.sha256(code.encode()).hexdigest()[:12]


def script_binding(match):
    name = match[2][2:]
    integrity = base64.b64encode(
        hashlib.sha256((ROOT / "dist" / name).read_bytes()).digest()
    ).decode()
    return f'{match[1]}./{name}?v={versions[name]}" integrity="sha256-{integrity}" crossorigin="anonymous"'


html = re.sub(
    r'(<script\b[^>]*\bsrc=")(\./(?:app|lab|review)\.js)(?:\?[^"]*)?"', script_binding, html
)
(ROOT / "dist/index.html").write_text(html)
(ROOT / "dist/favicon.svg").write_text(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="6" fill="#203c32"/><path d="M8 8h7v7H8zm9 0h7v7h-7zM8 17h7v7H8z" fill="#f7f4ed"/><path d="M17 17h7v7h-7z" fill="#d88d38"/></svg>'
)
copytree(ROOT / "fonts", ROOT / "dist/fonts", dirs_exist_ok=True)
(ROOT / "dist/.nojekyll").touch()
(ROOT / "dist/type-routing.json").write_text(json.dumps(routing, separators=(",", ":")))
for source, target in [
    ("TYPE_ROUTING_PROTOCOL.md", "type-routing-protocol.md"),
    ("TYPE_ROUTING_FINDINGS.md", "type-routing-findings.md"),
    ("results/type-routing.json", "type-routing.json"),
    ("experiments/type-routing-v2/PROTOCOL.md", "routing-v2-protocol.md"),
    ("experiments/type-routing-v2/FINDINGS.md", "routing-v2-findings.md"),
    (
        "experiments/type-routing-v2/runs/02/results/independent-validation.json",
        "routing-v2-validation.json",
    ),
    ("experiments/type-routing-v2/runs/02/results/raw.json", "routing-v2-raw.json"),
]:
    (ROOT / "dist/downloads" / target).write_text((ROOT.parent / source).read_text())
print("Built website/dist/index.html with exploratory routing application")

# Preserve the existing research packet, then refresh sources and add the extension.
bundle_path = ROOT / "dist/downloads/source.zip"
with zipfile.ZipFile(bundle_path) as archive:
    bundle = {name: archive.read(name) for name in archive.namelist()}
for name in list(bundle):
    if name.startswith("experiments/type-routing-v2/"):
        del bundle[name]
        continue
    source = ROOT.parent / name
    if source.is_file():
        bundle[name] = source.read_bytes()
new_sources = [
    ROOT.parent / "TYPE_ROUTING_PROTOCOL.md",
    ROOT.parent / "TYPE_ROUTING_FINDINGS.md",
    ROOT.parent / "results/type-routing.json",
    ROOT.parent / "scripts/type_routing.py",
    ROOT.parent / "tests/test_type_routing.py",
]
new_sources += [
    p
    for p in ROOT.iterdir()
    if p.is_file() and p.suffix in {".md", ".json", ".py", ".js", ".mjs", ".css", ".html"}
]
new_sources += list((ROOT / "fonts").glob("*"))
new_sources += [
    p
    for p in (ROOT.parent / "experiments/type-routing-v2").rglob("*")
    if p.is_file() and "cache" not in p.parts
]
for source in new_sources:
    if source.is_file():
        bundle[str(source.relative_to(ROOT.parent))] = source.read_bytes()
with zipfile.ZipFile(bundle_path, "w", zipfile.ZIP_DEFLATED) as archive:
    for name, value in sorted(bundle.items()):
        info = zipfile.ZipInfo(name, (2026, 11, 28, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o644 << 16
        archive.writestr(info, value)
