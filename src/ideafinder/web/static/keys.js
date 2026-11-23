// Inbox keyboard shortcuts: j/k (or arrows) to move, y confirm, w Working List, a archive,
// m merge, o open. Ignored while typing in a field; Escape leaves the field.
//
// The keys act on the selected Idea (green rule). The first one is selected when the page
// loads, so the keys work straight away; clicking or tabbing into an Idea selects it.
(() => {
  const entries = [...document.querySelectorAll("[data-idea]")];
  if (!entries.length) return;
  let current = -1;

  const select = (i, { focus = true } = {}) => {
    if (i < 0 || i >= entries.length || i === current) return;
    entries[current]?.classList.remove("is-selected");
    current = i;
    const entry = entries[current];
    entry.classList.add("is-selected");
    if (focus) {
      entry.focus({ preventScroll: true });
      entry.scrollIntoView({ block: "nearest" });
    }
  };

  const typing = (el) => el.closest("input, select, textarea, [contenteditable]");

  const act = (target) => {
    if (target.tagName === "FORM") return target.requestSubmit();
    if (target.tagName === "A") return target.click();
    // a: archive with the reason already chosen (the proposal's), otherwise pick one first.
    if (target.tagName === "SELECT" && target.value) return target.form.requestSubmit();
    target.focus();
    if (target.tagName === "SELECT") target.showPicker?.();
  };

  document.addEventListener("keydown", (event) => {
    if (event.metaKey || event.ctrlKey || event.altKey) return;
    const key = event.key;
    if (typing(event.target)) {
      if (key === "Escape" && current >= 0) { entries[current].focus({ preventScroll: true }); }
      return;
    }
    if (key === "j" || key === "ArrowDown") { select(current + 1); event.preventDefault(); return; }
    if (key === "k" || key === "ArrowUp") { select(Math.max(0, current - 1)); event.preventDefault(); return; }
    if (current < 0) return;
    const target = entries[current].querySelector(`[data-key="${key}"]`);
    if (!target) return;
    event.preventDefault();
    act(target);
  });

  // Clicking or tabbing into an Idea makes it the selected one.
  entries.forEach((entry, i) => entry.addEventListener("focusin", () => select(i, { focus: false })));
  entries.forEach((entry, i) => entry.addEventListener("click", () => select(i, { focus: false })));

  // Start on the first Idea, without moving focus away from anything the browser focused.
  select(0, { focus: false });
})();
