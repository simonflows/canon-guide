const readingMode = document.querySelector(".reading-mode");
const preferenceKey = "canon-guide:reading-mode";

if (["localhost", "127.0.0.1"].includes(location.hostname)) {
  for (const link of document.querySelectorAll("[data-open-canon]")) {
    link.href = "http://127.0.0.1:8080/";
    link.querySelector("span").textContent = "Открыть Канон";
  }
}

function restoreMode() {
  let savedMode;
  try {
    savedMode = localStorage.getItem(preferenceKey);
  } catch {
    return;
  }
  if (savedMode === "brief" || savedMode === "detailed") {
    document.getElementById(`mode-${savedMode}`).checked = true;
  }
}

readingMode.addEventListener("change", (event) => {
  try {
    localStorage.setItem(preferenceKey, event.target.value);
  } catch {
    // Keep the new mode for the current page.
  }
});

window.addEventListener("pageshow", restoreMode);
restoreMode();

const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

if (!reducedMotion.matches && "IntersectionObserver" in window) {
  const routeVisibility = 0.2;
  const traceRoutes = new IntersectionObserver((entries, observer) => {
    for (const entry of entries) {
      if (entry.intersectionRatio < routeVisibility) continue;
      if (!reducedMotion.matches) entry.target.classList.add("is-tracing");
      observer.unobserve(entry.target);
    }
  }, { threshold: routeVisibility });

  for (const route of document.querySelectorAll(".route")) {
    traceRoutes.observe(route);
  }
}

const replayMark = document.querySelector("[data-replay-mark]");
const markPreview = document.getElementById("mark-preview");

if (replayMark && markPreview) {
  replayMark.hidden = false;
  replayMark.addEventListener("click", () => {
    markPreview.classList.add("is-playing");
    for (const animation of markPreview.getAnimations({ subtree: true })) {
      animation.currentTime = 0;
      animation.play();
    }
  });
}
