// Fallback for browsers without speculation rules: prefetch same-origin links on hover/touch
(() => {
  if (HTMLScriptElement.supports?.("speculationrules")) return;
  const conn = navigator.connection;
  if (conn && (conn.saveData || /2g/.test(conn.effectiveType))) return;

  const seen = new Set([location.href.split("#")[0]]);
  let timer;

  const target = (e) => {
    const a = e.target.closest?.("a[href]");
    if (!a || a.origin !== location.origin || a.target === "_blank" || a.hasAttribute("download")) return;
    const url = a.href.split("#")[0];
    return seen.has(url) ? null : url;
  };

  const prefetch = (url) => {
    seen.add(url);
    const l = document.createElement("link");
    l.rel = "prefetch";
    l.href = url;
    document.head.append(l);
  };

  document.addEventListener("mouseover", (e) => {
    const url = target(e);
    if (url) timer = setTimeout(prefetch, 65, url);
  }, { passive: true });
  document.addEventListener("mouseout", () => clearTimeout(timer), { passive: true });
  document.addEventListener("touchstart", (e) => {
    const url = target(e);
    if (url) prefetch(url);
  }, { passive: true });
})();
