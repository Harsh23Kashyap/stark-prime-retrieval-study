export function revealSection(id) {
  const target = document.getElementById(id);
  if (!target) return null;
  if (target.tagName === "DETAILS") target.open = true;
  for (let node = target.parentElement; node; node = node.parentElement) {
    if (node.tagName === "DETAILS") node.open = true;
  }
  return target;
}

function revealHash() {
  const hash = location.hash.slice(1);
  if (!hash) return;
  if (hash.startsWith("q=")) return revealSection("explorer");
  try {
    return revealSection(decodeURIComponent(hash));
  } catch {
    return null;
  }
}

document.addEventListener("click", (event) => {
  const anchor = event.target.closest('a[href^="#"]');
  if (!anchor) return;
  const id = anchor.getAttribute("href").slice(1);
  if (!id || id.startsWith("q=")) return;
  try {
    revealSection(decodeURIComponent(id));
  } catch {
    // Leave malformed fragments to the browser's ordinary link behavior.
  }
});
window.addEventListener("hashchange", revealHash);
document.addEventListener("ui-content-restored", revealHash);
revealHash();
