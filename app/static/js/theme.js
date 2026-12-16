(function () {
  var storageKey = "eb2-theme";
  var root = document.documentElement;

  function systemTheme() {
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }

  function applyTheme(preference) {
    var resolved = preference === "system" ? systemTheme() : preference;
    root.setAttribute("data-theme", preference);
    root.setAttribute("data-resolved-theme", resolved);
    var toggle = document.querySelector("[data-theme-toggle]");
    if (toggle) {
      toggle.setAttribute("aria-label", "Theme: " + preference + ". Click to change.");
      toggle.textContent = preference === "dark" ? "Dark" : preference === "light" ? "Light" : "System";
    }
  }

  function cycleTheme() {
    var current = root.getAttribute("data-theme") || "system";
    var next = current === "system" ? "light" : current === "light" ? "dark" : "system";
    localStorage.setItem(storageKey, next);
    applyTheme(next);
  }

  var saved = localStorage.getItem(storageKey) || "system";
  applyTheme(saved);

  document.addEventListener("DOMContentLoaded", function () {
    applyTheme(localStorage.getItem(storageKey) || "system");
    var toggle = document.querySelector("[data-theme-toggle]");
    if (toggle) {
      toggle.addEventListener("click", cycleTheme);
    }
  });

  window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function () {
    if ((localStorage.getItem(storageKey) || "system") === "system") {
      applyTheme("system");
    }
  });
})();
