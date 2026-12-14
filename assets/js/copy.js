// Copy button on code blocks (markup from _markup/render-codeblock.html)
// Check mark stays until the pointer leaves the whole block (timeout on touch screens)
const resetCopy = (btn) => {
  btn.classList.remove("copied");
  btn.querySelector(".copy-tip").textContent = "Copy to Clipboard";
};

document.addEventListener("click", async (e) => {
  const btn = e.target.closest?.(".copy");
  if (!btn) return;
  await navigator.clipboard.writeText(btn.parentElement.querySelector("pre code").innerText);
  btn.classList.add("copied");
  btn.querySelector(".copy-tip").textContent = "Copied";
  if (matchMedia("(hover: none)").matches) setTimeout(resetCopy, 1500, btn);
  else btn.parentElement.addEventListener("mouseleave", () => resetCopy(btn), { once: true });
});
