const button = document.querySelector("[data-motion-toggle]");
const episodes = [...document.querySelectorAll("details.episode")];
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

function showMotionControl() {
  button.hidden = reducedMotion.matches;
  if (reducedMotion.matches) {
    episodes.forEach((episode) => episode.classList.remove("trace"));
  }
}

button.addEventListener("click", () => {
  const off = button.getAttribute("aria-pressed") === "false";
  button.setAttribute("aria-pressed", String(off));
  if (off) {
    episodes.forEach((episode) => episode.classList.remove("trace"));
  }
});

for (const episode of episodes) {
  episode.querySelector("summary").addEventListener("click", (event) => {
    episode.classList.remove("trace");
    if (event.detail > 0 && !episode.open && !reducedMotion.matches && button.getAttribute("aria-pressed") === "false") {
      episode.classList.add("trace");
    }
  });
  episode.addEventListener("toggle", () => {
    if (!episode.open) episode.classList.remove("trace");
  });
}

showMotionControl();
reducedMotion.addEventListener("change", showMotionControl);
