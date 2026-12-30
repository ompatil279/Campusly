// Apply the device preference before CSS paints. Retain the original theme key.
const appearance = (() => {
  const root = document.documentElement;
  const system = matchMedia("(prefers-color-scheme: dark)");
  const read = (key) => {
    try {
      return localStorage.getItem(key);
    } catch {
      return null;
    }
  };
  let theme = read("theme");
  let density = read("density");
  function apply() {
    const dark = theme ? theme === "dark" : system.matches;
    const compact = density === "compact";
    root.classList.toggle("dark", dark);
    root.classList.toggle("compact", compact);
    document.querySelector('meta[name="theme-color"]').content =
      dark ? "#080d17" : "#f6f8fc";
    for (const control of document.querySelectorAll(".theme, .density")) {
      control.setAttribute("aria-pressed", control.matches(".theme") ? dark : compact);
    }
  }
  function toggle(key) {
    if (key === "theme") theme = root.classList.contains("dark") ? "light" : "dark";
    else density = root.classList.contains("compact") ? "comfortable" : "compact";
    apply();
    try {
      localStorage.setItem(key, key === "theme" ? theme : density);
    } catch {
      // Storage can be unavailable in private browsing. Keep the in-page setting.
    }
  }
  window.addEventListener("storage", ({key}) => {
    if (key === null || key === "theme" || key === "density") {
      theme = read("theme");
      density = read("density");
      apply();
    }
  });
  system.addEventListener("change", apply);
  apply();
  return {toggle, apply};
})();
