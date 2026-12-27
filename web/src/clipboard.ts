// Tiny buttons that copy and paste, so that nobody has to mark a code with the mouse.
import { t } from "./words";
import { icon } from "./icons";
import { app } from "./phone";

export async function copy(text: string): Promise<boolean> {
  if (app) { app.copy(text); return true; }
  try { await navigator.clipboard.writeText(text); return true; } catch { return false; }
}
/** What was copied last, or nothing if the browser doesn't tell. Most of them ask the person first. */
async function read(): Promise<string | null> {
  try { return (app ? app.paste() : await navigator.clipboard.readText()).trim(); } catch { return null; }
}

/** Puts what was copied into `field`, and tells `then`. If the page may not look, the person does it with the keyboard. */
export function paste(b: HTMLButtonElement, field: HTMLInputElement, tell: (text: string) => void, then?: (text: string) => void): void {
  dress(b, "paste", t("Paste"));
  b.type = "button";
  b.addEventListener("click", () => void read().then((text) => {
    if (text === null) { field.focus(); field.select(); tell(matchMedia("(pointer: coarse)").matches ? t("Hold your finger on the field to paste") : t("Press Ctrl and V to paste")); return; }
    if (!text) { tell(t("Nothing is copied yet")); return; }
    field.value = text;
    if (then) then(text); else field.focus();
  }));
}
/** Copies what `what` says, and shows that it did. */
export function copies(b: HTMLButtonElement, what: () => string, failed: (text: string) => void): void {
  let back = 0;
  dress(b, "copy", t("Copy the code"));
  b.addEventListener("click", () => void copy(what()).then((did) => {
    if (!did) { failed(what()); return; }
    dress(b, "check", t("Copied"));
    clearTimeout(back);
    back = window.setTimeout(() => { dress(b, "copy", t("Copy the code")); }, 1800);
  }));
}
function dress(b: HTMLButtonElement, drawing: string, name: string): void { b.innerHTML = icon(drawing); b.title = name; b.setAttribute("aria-label", name); }
