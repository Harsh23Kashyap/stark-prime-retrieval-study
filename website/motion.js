export function motionControls() {
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  let paused = reduced.matches;
  const running = new Set();
  function sync() {
    document.documentElement.classList.toggle("motion-paused", paused);
    document.querySelectorAll("[data-motion-toggle]").forEach((button) => {
      button.textContent = paused ? "Enable motion" : "Pause motion";
      button.setAttribute("aria-pressed", String(paused));
      button.disabled = reduced.matches;
      if (reduced.matches) button.textContent = "Reduced motion";
    });
  }
  function animate(element, frames, options = {}) {
    if (!element || paused || reduced.matches) return;
    const animation = element.animate(frames, {
      duration: 1200,
      easing: "cubic-bezier(.22,1,.36,1)",
      ...options,
    });
    running.add(animation);
    animation.finished.catch(() => {}).finally(() => running.delete(animation));
  }
  function replay(scene) {
    if (!scene) return;
    running.forEach((animation) => animation.cancel());
    scene.querySelectorAll("[data-travel]").forEach((element, index) => {
      const [x, y] = element.dataset.travel.split(",").map(Number);
      animate(
        element,
        [
          { transform: "translate(0,0)" },
          { transform: `translate(${x}px,${y}px)` },
        ],
        { duration: 1800, delay: index * 240, iterations: 2 },
      );
    });
    scene.querySelectorAll("[data-emphasis]").forEach((element, index) => {
      animate(element, [{ opacity: 0.25 }, { opacity: 1 }, { opacity: 0.25 }], {
        duration: 1600,
        delay: index * 320,
        iterations: 2,
      });
    });
  }
  document.addEventListener("click", (event) => {
    const toggle = event.target.closest("[data-motion-toggle]");
    if (toggle) {
      paused = !paused;
      running.forEach((animation) =>
        paused ? animation.pause() : animation.play(),
      );
      sync();
    }
    const play = event.target.closest("[data-replay]");
    if (play)
      replay(document.getElementById(play.dataset.replay));
  });
  reduced.addEventListener("change", () => {
    paused = reduced.matches;
    if (paused) running.forEach((a) => a.cancel());
    sync();
  });
  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          replay(entry.target);
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.4 },
  );
  document
    .querySelectorAll("[data-scene]")
    .forEach((scene) => observer.observe(scene));
  sync();
  return { animate, replay };
}
