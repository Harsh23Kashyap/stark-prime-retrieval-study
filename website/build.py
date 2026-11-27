"""Build the static explorer from the website sources."""
from pathlib import Path
from shutil import copytree

ROOT = Path(__file__).resolve().parent
html = (ROOT / "template.html").read_text()
html = html.replace("/* STYLES */", (ROOT / "style.css").read_text())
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
