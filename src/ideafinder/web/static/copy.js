// "Copy prompt" buttons. A button with data-copy-url fetches the text when clicked (the Working
// List, where the prompts aren't on the page); data-copy-from names a textarea on the page.
// The result is shown in the element named by data-copy-status. If the browser won't allow
// copying, it falls back to data-copy-fallback (the Briefing page, where you can select it).
document.addEventListener("click", async (event) => {
  const button = event.target.closest("[data-copy-url], [data-copy-from]");
  if (!button) return;
  const status = document.getElementById(button.dataset.copyStatus);
  const say = (text) => { if (status) status.textContent = text; };
  try {
    if (button.dataset.copyFrom) {
      await navigator.clipboard.writeText(document.getElementById(button.dataset.copyFrom).value);
    } else {
      // The fetch goes inside the ClipboardItem so Safari still counts it as part of the click.
      const text = fetch(button.dataset.copyUrl).then((r) => {
        if (!r.ok) throw new Error(`${r.status}`);
        return r.text();
      }).then((t) => new Blob([t], { type: "text/plain" }));
      await navigator.clipboard.write([new ClipboardItem({ "text/plain": text })]);
    }
    say("Copied. Paste it into claude.ai with web search on.");
  } catch {
    if (button.dataset.copyFallback) {
      window.location.href = button.dataset.copyFallback;
    } else {
      say("Couldn't copy automatically. Open the prompt below, select it and press ⌘C.");
      const box = document.getElementById(button.dataset.copyFrom);
      box?.closest("details")?.setAttribute("open", "");
      box?.select();
    }
  }
});
