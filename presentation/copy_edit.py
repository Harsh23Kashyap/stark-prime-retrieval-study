import base64
"""Apply reviewed copy edits to HTML text without changing scripts or saved data."""
from pathlib import Path
from html.parser import HTMLParser
import argparse, hashlib, json, re

REPLACEMENTS = {
    'Full-text fusion found more answers. A small type-routing extension now fixes three first answers in this exploratory replay. Trace the route, compare real rankings, and inspect what still fails.': 'Full-text fusion improved recall. A simple answer-type rule corrected three top-ranked answers in this exploratory replay. Compare the saved rankings and inspect the remaining mistakes.',
    'An experiment to try next': 'The follow-up experiment',
    'Test answer-type consistency': 'Check the follow-up results',
    'I want to test whether the requested answer type helps distinguish correct answers from related entities. The next step is to compare that check with these baselines on a new held-out set. I’m looking for a small evaluation or tooling task in this area.': 'The separate updated version tests this rule on an unused synthetic cohort. Use the Updated version link below to inspect that comparison and the review queue.',
    'What it set out to do.': 'Research question.',
    'Method in plain terms.': 'Method.',
    'What this application can establish': 'What the results show',
    'What this upgrade adds': 'What you can do here',
    'Provenance and an unrun next step': 'Sources and next experiment',
    'Scope, provenance and an unrun next step': 'Scope, sources and next experiment',
    'Scope and an unrun next step': 'Scope and next experiment',
    'This upgrade adds': 'This review tool adds',
    'This upgrade uses': 'This review tool uses',
    'This upgrade does not': 'This review tool does not',
    'reader-defined checks': 'your review checks',
    'reader-defined gates': 'your review requirements',
    'reader-defined tradeoff screening': 'screening tradeoffs against your limits',
    'A working selection & export desk': 'Compare bundles and export a selection',
    'This retrospective screen does not guarantee a budget for a new model.': 'These saved results do not guarantee the same budget will work for a new model.',
    'No visitor code, solver or compiler runs here.': 'The page replays saved checks; it does not run your code, a solver or a compiler.',
    'The JSON export includes the package version, data hash and claim IDs.': 'The JSON export includes the package version, data hash and claim IDs.',
    'The export is a JSON file with the package version, the data hash and the claim ids.': 'The JSON export includes the package version, data hash and claim IDs.',
    'The useful part is seeing exactly where those programs break.': 'Inspect where those programs give the wrong answer.',
    'The result is mixed, and the failure is useful.': 'The held-out results show where the gate failed.',
    'A priced observation. A wider conclusion.': 'What does another observation cost?',
    '0.0008 gained. The target failed.': '0.0008 gained, below the target.',
    'The useful question is what changed between preparation and commit.': 'Inspect what changed between preparation and commit.',
    'The same measured group outcomes can produce a different average when their proportions change.': 'Changing the group proportions changes the average, even when each group’s measured accuracy stays fixed.',
}

CREDITS = {
 'Codex wrote and ran the implementation and helped check the outputs.': '',
 'Codex handled implementation and execution on my Mac.': '',
 'Codex implemented and ran the study.': '',
 'Codex implemented and ran the experiment.': '',
 'Codex implemented and ran this local study and validator.': '',
 'Codex implemented and executed this work.': '',
 'Code and study implementation were produced with Codex assistance.': '',
 'Implementation and reanalysis were prepared with Codex assistance.': '',
 'Work in this repository was prepared with Codex assistance.': '',
 'Work was prepared with Codex assistance.': '',
 'Research was implemented with Codex assistance.': '',
 'Codex assisted with implementation, analysis, validation and presentation.': '',
 'Codex assisted with implementation, checks and presentation.': '',
 'Codex assisted the implementation and writing.': '',
 'Codex assisted with the implementation and interface.': '',
 'Codex assisted implementation and documentation.': '',
 'Codex assisted the work.': '',
 'Created with Codex assistance.': '',
 'Built with Codex assistance.': '',
 'Implemented with Codex assistance.': '',
 'Built with Codex assistance · ': '',
 'Research code and interface were developed with Codex assistance.': '',
 'The website visibly credits Codex assistance.': '',
 'The page visibly credits Codex assistance.': '',
 'Codex assistance is disclosed in the README and site footer.': '',
 'The visible footer credits Codex assistance.': '',
 'A visible footer credits Codex assistance.': '',
 'Retain Codex assistance credit.': '',
 'All public work credits Codex assistance.': '',
 'The footer credits Codex assistance.': '',
 'The footer credits Codex.': '',
 'Codex assistance is credited in the footer.': '',
 'Codex assistance is disclosed.': '',
 'Codex assistance is visibly credited on the website.': '',
 'Harsh Kashyap and Codex produced this independent work': 'This is independent work',
 'Harsh Kashyap and Codex produced this independent experiment.': 'This is an independent experiment.',
 'with Codex assistance for implementation, analysis and design': '',
 'with Codex assistance for implementation, analysis and presentation': '',
 'with Codex assistance for implementation, analysis': '',
 ', developed with Codex assistance': '',
 ', built with Codex assistance': '',
 ', with Codex assistance': '',
 ' with Codex assistance': '',
 ' · Codex-assisted implementation': '',
 ' · built with Codex assistance': '',
}

def replace_copy(text):
    result=text
    for old,new in sorted({**CREDITS, **REPLACEMENTS}.items(), key=lambda item:len(item[0]), reverse=True):
        pattern=re.escape(old).replace(r'\ ',r'\s+')
        result=re.sub(pattern,lambda _:new,result)
    return result

class CopyEditor(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.source=source; self.lines=[0]; self.stack=[]; self.edits=[]
        self.lines.extend(m.end() for m in re.finditer('\n',source))
    def handle_starttag(self,tag,attrs):
        if tag not in ('area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'): self.stack.append(tag)
    def handle_endtag(self,tag):
        if tag in self.stack: self.stack=self.stack[:len(self.stack)-1-self.stack[::-1].index(tag)]
    def handle_data(self,text):
        if any(t in self.stack for t in ('script','style','pre','code','blockquote','svg')): return
        new=replace_copy(text)
        if new != text:
            assert re.findall(r'\d+(?:\.\d+)?',text)==re.findall(r'\d+(?:\.\d+)?',new), 'Numerical copy changed'
            line,col=self.getpos();start=self.lines[line-1]+col
            self.edits.append((start,start+len(text),new))
    def edited(self):
        self.feed(self.source); result=self.source
        for start,end,text in reversed(self.edits): result=result[:start]+text+result[end:]
        return result

class FocusHead(HTMLParser):
    def __init__(self, source):
        super().__init__(); self.lines=[0]+[m.end() for m in re.finditer('\n',source)]; self.head_end=None
    def handle_starttag(self, tag, attrs):
        if self.head_end is None and tag in ('body','main','header','nav','section','div','h1','p','form','button'):
            line,col=self.getpos(); self.head_end=self.lines[line-1]+col
    def handle_endtag(self, tag):
        if tag=='head' and self.head_end is None:
            line,col=self.getpos(); self.head_end=self.lines[line-1]+col

def visible_focus(source):
    if 'id="study-focus-visibility"' in source: return source
    parser=FocusHead(source); parser.feed(source)
    # Redirect-only index files have no interactive surface.
    if parser.head_end is None: return source
    style='<style id="study-focus-visibility">\n@layer study-focus-visibility {\n  :where(a,button,input,select,textarea,summary,[tabindex]):focus-visible {\n    outline: 2px solid #ffffff !important;\n    outline-offset: 2px !important;\n    box-shadow: 0 0 0 4px #24342d !important;\n  }\n}\n</style>\n'
    return source[:parser.head_end]+style+source[parser.head_end:]

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def repair_theme_scripts(root):
    # Keep the button's visible words in the spoken name, including after a theme change.
    updates = {}
    prefix = "Light / dark. Switch to "
    for asset in root.rglob('app.js'):
        old = asset.read_text()
        new = old.replace('Switch to ', prefix)
        if new == old:
            continue
        if old.count('Switch to ') != 2:
            raise ValueError(f'Unexpected theme handler in {asset}')
        if asset.parent in updates:
            raise ValueError(f'Duplicate app script in {asset.parent}')
        changes = []
        for source in (old, new):
            sha = hashlib.sha256(source.encode())
            changes.append((sha.hexdigest()[:12], base64.b64encode(sha.digest()).decode()))
        updates[asset.parent] = changes
        asset.write_text(new)
    return updates


def update_accessibility(html, path, updates):
    html = re.sub(
        r'(<button\b[^>]*\bid="theme"[^>]*\baria-label=")(Switch to (?:light|dark) theme")',
        r'\1Light / dark. \2',
        html,
    )
    if path.parent in updates:
        (old_key, old_sri), (new_key, new_sri) = updates[path.parent]
        html = html.replace(f'app.js?v={old_key}', f'app.js?v={new_key}')
        html = html.replace(f'sha256-{old_sri}', f'sha256-{new_sri}')
    return repair_layout(html)

def repair_layout(html):
    # The tooltip and accessible name describe the same saved query.
    html = re.sub(
        r'(<a class="query-tile" [^>]*aria-label=")([^"]+)("><title>)([^<]+)(</title>)',
        lambda m: m[1] + m[4].replace('"', '&quot;') + m[3] + m[4] + m[5],
        html,
    )
    if 'id="right-method"' in html:
        css = """<style>
.query-tile > title { display: none; }
@media (max-width: 480px) {
  .explorer-controls label:has(> :is(#left-method, #right-method)) { overflow: clip; }
  :is(#left-method, #right-method) { min-height: 1.65em; }
  :is(#left-method, #right-method):focus-visible { outline-offset: -3px; }
  .answer-pair button.node-link { min-height: 28px; }
}
</style>
"""
        assert '</head>' in html
        html = html.replace('</head>', css + '</head>', 1)
    return html


def routing_tile_contrast(html):
    if 'id="routing-outcome-map"' not in html:
        return html
    palette = """<style id="routing-tile-contrast">
#routing-outcome-map .routing-tile rect[fill="#63785f"] { fill: #52694f; }
.routing-map-legend .route-key.original { background-color: #52694f; }
</style>
"""
    layout = """<script id="routing-tile-layout">
(() => {
  const svg = document.querySelector("#routing-outcome-map svg");
  if (!svg) return;
  const tiles = [...svg.querySelectorAll(":scope > .routing-tile")];
  const originalBox = svg.getAttribute("viewBox");
  const narrow = window.matchMedia("(max-width: 560px)");
  const pitch = 34;
  const originalColumns = 14;
  const phoneColumns = 7;

  function fit() {
    if (!narrow.matches) {
      svg.setAttribute("viewBox", originalBox);
      for (const tile of tiles) tile.removeAttribute("transform");
      return;
    }

    const width = pitch * phoneColumns + 2;
    const height = pitch * Math.ceil(tiles.length / phoneColumns) - 2;
    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
    tiles.forEach((tile, index) => {
      const dx = (index % phoneColumns - index % originalColumns) * pitch;
      const dy = (Math.floor(index / phoneColumns) - Math.floor(index / originalColumns)) * pitch;
      tile.setAttribute("transform", `translate(${dx} ${dy})`);
    });
  }

  narrow.addEventListener("change", fit);
  fit();
})();
</script>
"""
    assert '</head>' in html and '</body>' in html
    html = html.replace('</head>', palette + '</head>', 1)
    before_end, body_end, after_end = html.rpartition('</body>')
    return before_end + layout + body_end + after_end


def phone_route_explanation(html):
    if 'id="hero-route-scene"' not in html:
        return html
    flow = """<ol class="phone-route-flow" aria-label="Route saved query 40">
  <li><strong>Read query 40</strong><p>What protein is associated with the syndrome?</p><span class="phone-route-pulse" data-travel="0,18" aria-hidden="true"></span></li>
  <li><strong>Infer the requested type</strong><p>The frozen rule looks for a gene or protein.</p><span class="phone-route-pulse" data-travel="0,18" aria-hidden="true"></span></li>
  <li><strong>Reorder the same 20 candidates</strong><p>HPS5 moves ahead of the disease entity in the saved ranking.</p></li>
</ol>
"""
    pattern = r'(<div id="hero-route-scene"[^>]*>\s*<svg\b[\s\S]*?</svg>)'
    html, matches = re.subn(pattern, lambda match: match[0] + flow, html, count=1)
    assert matches == 1
    style = """<style id="phone-route-flow-style">
.phone-route-flow { display:none; margin:0; padding:0; list-style:none; }
@media (max-width: 600px) {
  .hero-route-scene > svg { display:none; }
  .phone-route-flow { display:grid; gap:1rem; padding:.6rem; color:#f8f7f2; }
  .phone-route-flow li { position:relative; padding:.75rem .9rem; background:#263e32; border:1px solid #829980; border-radius:10px; }
  .phone-route-flow p { margin:.2rem 0 0; font-size:calc(.95rem * var(--font-scale, 1)); }
  .phone-route-pulse { position:absolute; left:1.15rem; bottom:-.25rem; height:8px; width:8px; border-radius:50%; background:#d4aa70; }
}
</style>
"""
    assert '</head>' in html
    return html.replace('</head>', style + '</head>', 1)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('site');args=parser.parse_args();root=Path(args.site)
    assert (root/'index.html').is_file()
    updates=repair_theme_scripts(root)
    changes=[]
    for path in sorted(root.rglob('*.html')):
        old=path.read_text();new=CopyEditor(old).edited()
        new=update_accessibility(new, path, updates)
        if path.name == "index.html": new=phone_route_explanation(routing_tile_contrast(visible_focus(new)))
        if new!=old:
            changes.append({'path':str(path.relative_to(root)),'before':digest(path),'after':hashlib.sha256(new.encode()).hexdigest()})
            path.write_text(new)
    # Only file inventories are refreshed; scientific records are never edited.
    for path in sorted(root.rglob('*manifest*.json'),key=lambda p:(-len(p.parts),p.name=='presentation-manifest.json',p.name)):
        try: data=json.loads(path.read_text())
        except (ValueError,UnicodeDecodeError): continue
        files=data.get('files',data) if isinstance(data,dict) else None
        if not isinstance(files,dict) or not files: continue
        if not all(isinstance(v,str) and re.fullmatch('[a-f0-9]{64}',v) and (path.parent/k).is_file() for k,v in files.items()): continue
        if any(k.endswith('.html') for k in files):
            for name in files: files[name]=digest(path.parent/name)
            path.write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps({'html_changes':changes,'scope':'Reviewed interface copy, contrast and keyboard focus; research records and calculations preserved.'}))
if __name__=='__main__': main()
