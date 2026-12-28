// The pages around the match: title, lobby, results, and the sheet with settings, help and sounds.
import type { Sound } from "./audio";
import { STORY, TRUTH } from "./story";
import { app } from "./phone";
import { LANGS, around, lang, t } from "./words";
import { paste } from "./clipboard";
import { probe } from "./net";
import { hear } from "./hear";
import { clock } from "./hud";
import { cap, icon } from "./icons";
import { BUDGET, PERKS, cost, bits, toggle } from "./perks";
import { config, people, short } from "./rules";
import { change, settings, watch } from "./settings";
import type { State } from "./state";
import { hasV2, place } from "./load";

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const make = <K extends keyof HTMLElementTagNameMap>(tag: K, more: Record<string, unknown> = {}, ...inside: (Node | string)[]): HTMLElementTagNameMap[K] => { const o = document.createElement(tag); Object.assign(o, more); o.append(...inside); return o; };
const html = (text: string) => { const o = document.createElement("template"); o.innerHTML = text; return o.content; };

export type Mode = { id: "practice" | "quick" | "competition"; name: string; song: string; short: string; about: string; icon: string; friend: boolean };
export const MODES: Mode[] = [
  { id: "practice", name: t("Practice"), song: "practice", short: t("Against the computer, right now"), about: t("Best of three against the computer."), icon: "cpu", friend: false },
  { id: "quick", name: t("Quick match"), song: "practice", short: t("With a friend, about 10 minutes"), about: t("Best of three with a friend. Everything rare comes ten times sooner."), icon: "quick", friend: true },
  { id: "competition", name: t("Competition"), song: "competition", short: t("With a friend, for hours"), about: t("Best of three with a friend, and nothing is in a hurry. Bring snacks."), icon: "competition", friend: true },
];
const WORDS = ["", t("Half asleep"), t("Yawns a lot"), t("Drinks coffee"), t("Drinks more coffee"), t("Wide awake"), t("Learns from you"), t("Suspicious"), t("Reads your mind"), t("Hardly blinks"), t("Never blinks")];

export class Menu {
  mode: Mode = MODES[0]!;
  page: "title" | "lobby" | "results" | null = "title";
  private about = 0;

  constructor(private readonly sound: Sound, private readonly on: { person(id: string): void; go(): void; title(): void; lobby(): void; back(): void; again(): void; code(text: string): void; sudden(on: boolean): void; relay(): void; sheet(open: boolean): void }) {
    this.top(); this.title(); this.lobby(); this.sheets(); this.results();
    document.addEventListener("click", (e) => { const b = (e.target as Element).closest<HTMLElement>("button, a.chip, a.link, #beta, #beta-2"); if (b && !b.dataset.quiet && !b.closest("#caps, #faces, #inside .rows, #touch")) sound.play("click"); });
    document.addEventListener("pointerover", (e) => { if (e.pointerType === "mouse" && (e.target as Element).closest?.(".mode, #caps button, #faces button") && !(e.relatedTarget as Element | null)?.closest?.(".mode, #caps button, #faces button")) sound.play("hover"); });
  }

  show(page: Menu["page"], song?: string): void {
    this.page = page;
    for (const id of ["title", "lobby", "results"] as const) $(id).hidden = id !== page;
    document.body.classList.toggle("playing", page === null);
    document.body.dataset.page = page ?? "play";
    if (song) void this.sound.music(song);
  }

  // ---- the corner
  private top(): void {
    $("donate").innerHTML = `${icon("heart")}${t("Donate")}`;
    $("gear").innerHTML = icon("gear");
    const hush = $("hush"), draw = () => { const off = settings.silent || !this.sound.awake; hush.innerHTML = icon(off ? "silent" : "sound"); hush.setAttribute("aria-pressed", String(off)); hush.setAttribute("aria-label", settings.silent ? t("Sound is off") : off ? t("Click for sound") : t("Sound is on")); hush.title = hush.getAttribute("aria-label")!; };
    this.sound.woke = draw;
    watch(() => { draw(); document.body.classList.toggle("old", settings.film); });
    // The click that wakes the sound up turns it on, also if it was on this button. So this looks before main.ts wakes it
    let slept = false;
    for (const kind of ["pointerdown", "keydown"] as const) addEventListener(kind, () => { slept = !this.sound.awake; }, { capture: true });
    hush.addEventListener("click", () => { change({ silent: slept ? false : !settings.silent }); slept = false; });
    $("gear").addEventListener("click", () => { this.settings(); });
    // The four languages. A new one needs a new page, and the room is still there afterwards
    const box = $("tongues");
    $("tongue").innerHTML = `${icon("globe")}<span>${lang === "zh" ? "中" : lang === "ja" ? "日" : lang.toUpperCase()}</span>`;
    box.append(...LANGS.map(([id, name]) => { const b = make("button", { lang: id }, name); b.setAttribute("aria-pressed", String(id === lang)); b.addEventListener("click", () => { box.hidden = true; if (id === lang) return; change({ lang: id }); location.reload(); }); return b; }));
    $("tongue").addEventListener("click", () => { box.hidden = !box.hidden; });
    document.addEventListener("pointerdown", (e) => { if (!(e.target as Element).closest?.("#tongues, #tongue")) box.hidden = true; });
  }

  // ---- title
  private title(): void {
    $("modes").append(...MODES.map((m) => {
      const b = make("button", { className: "mode", id: `mode-${m.id}` });
      b.innerHTML = `<span>${icon(m.icon)}</span><div><b>${m.name}</b><small>${m.short}</small></div>${icon("go")}`;
      b.addEventListener("click", () => { this.enter(m); });
      return b;
    }));
    $("beta").innerHTML = `${icon("talk")}<span><b>${t("Join the open beta on Discord")}</b><small>${t("Find rivals, report bugs, shape the game")}</small></span>`;
    $("safe").innerHTML = `${icon("lock")}<span><b>${t("Voice, video and text chat with your friend")}</b><small>${t("Private: end-to-end, post-quantum encryption")}</small></span>`;
    $("safe-2").innerHTML = `${icon("lock")}<span>${t("Voice, video and text chat go only to your friend, end-to-end, with post-quantum encryption")}</span>`;
    $("how").innerHTML = `${icon("help")}${t("How to play")}`;
    $("lore").innerHTML = `${icon("info")}${t("The story")}`;
    $("lore").addEventListener("click", () => { this.lore(); });
    $("write").innerHTML = `${icon("mail")}${t("Send feedback")}`;
    $("source").innerHTML = `${icon("code")}${t("Source code")}`;
    const apk = $<HTMLAnchorElement>("apk");
    apk.innerHTML = `${icon("phone")}${t("Android app")}`; apk.hidden = !!app;
    if (config.game.android) apk.href = config.game.android; else apk.addEventListener("click", (e) => { e.preventDefault(); this.toast(t("The Android app comes soon")); });
    $("how").addEventListener("click", () => { this.help(); });
    const form = $<HTMLFormElement>("code"), typed = $<HTMLInputElement>("typed");
    form.querySelector(".round")!.innerHTML = icon("go");
    paste($("paste"), typed, (text) => { this.toast(text); }, (text) => { this.on.code(text); });
    form.addEventListener("submit", (e) => { e.preventDefault(); if (typed.value.trim()) this.on.code(typed.value.trim()); else typed.focus(); });
    let clicks = 0;
    $("logo").dataset.quiet = "1";
    $("logo").addEventListener("click", () => {
      if (++clicks % config.eggs.logo) { this.sound.play("hover"); return; }
      this.sound.play("escaped");
      this.toast(t("Go click yourself! :) Made in Jaén, Spain"));
    });
  }
  toast(text: string, long = 5000): void {
    const o = $("toast");
    o.textContent = text; o.hidden = true; void o.offsetWidth; o.hidden = false;
    clearTimeout(this.toasting); this.toasting = setTimeout(() => { o.hidden = true; }, long);
  }
  private toasting: ReturnType<typeof setTimeout> | undefined;

  // ---- lobby
  /** `inside` is whether there is a room for two already. */
  enter(m: Mode, inside = false): void {
    this.become(m);
    this.show("lobby", m.song);
    if (!inside || !m.friend) this.on.lobby(); else this.on.back();
  }
  /** The same page for another mode. Whoever made the room chooses it. */
  become(m: Mode): void {
    this.mode = m;
    $("mode").textContent = m.name;
    $("about").textContent = m.about;
    $("cpu").hidden = m.friend; $("two").hidden = !m.friend; $("sudden").hidden = m.id !== "competition";
    this.describe(settings.perks[0] ?? 0);
    if (this.page === "lobby") void this.sound.music(m.song);
  }
  private lobby(): void {
    $("home").innerHTML = icon("back");
    $("home").dataset.quiet = "1";
    $("home").addEventListener("click", () => { this.sound.play("back"); this.on.title(); });
    const faces = people.map((p) => {
      const b = make("button", { id: `who-${p.id}`, title: p.name });
      b.append(make("img", { src: place(`faces/${p.id}.webp`), alt: "", draggable: false }), short(p));
      b.addEventListener("click", () => { if (settings.person !== p.id) this.sound.play("chosen"); change({ person: p.id }); this.on.person(p.id); });
      return b;
    });
    $("faces").append(...faces);
    const caps = PERKS.map((p, i) => {
      const b = make("button", { title: p.name });
      b.innerHTML = `${cap(p.id)}${p.tag}<span class="price">${p.price}</span>`;
      b.setAttribute("aria-label", t("{0}, {1} points", p.name, p.price));
      b.addEventListener("click", () => { const next = toggle(settings.perks, i); this.sound.play(next.includes(i) ? "chosen" : "back"); this.describe(i); change({ perks: next }); });
      for (const kind of ["pointerenter", "focus"]) b.addEventListener(kind, () => { this.describe(i); });
      return b;
    });
    $("caps").append(...caps);
    $("wind").addEventListener("change", () => { this.on.sudden($<HTMLInputElement>("wind").checked); });
    const level = $<HTMLInputElement>("level"), long = $<HTMLInputElement>("long");
    level.max = String(config.cpu.levels);
    level.addEventListener("input", () => { change({ level: Number(level.value) }); });
    long.addEventListener("change", () => { change({ long: long.checked }); this.describe(this.about); });
    $("go").addEventListener("click", () => { this.on.go(); });
    $("go").dataset.quiet = "1";
    watch(() => {
      faces.forEach((b, i) => { b.setAttribute("aria-pressed", String(people[i]!.id === settings.person)); });
      const p = people.find((q) => q.id === settings.person) ?? people[0]!;
      $("name").textContent = p.name.replaceAll('"', "“").replace(/“([^“]*)“/, "“$1”");
      $("from").textContent = `${t(p.from)}, ${p.age}`;
      $("skill").replaceChildren(make("b", {}, t(p.skill)), around(p.does));
      $("bio").textContent = t(p.bio);
      caps.forEach((b, i) => { b.setAttribute("aria-pressed", String(settings.perks.includes(i))); });
      const spent = cost(bits(settings.perks));
      $("budget").innerHTML = Array.from({ length: BUDGET }, (_, i) => `<i class="${i < BUDGET - spent ? "" : "spent"}"></i>`).join("");
      $("budget").title = t("{0} of {1} points left", BUDGET - spent, BUDGET);
      level.value = String(settings.level); level.style.setProperty("--at", `${((settings.level - 1) / (config.cpu.levels - 1)) * 100}%`);
      $("n").textContent = String(settings.level); $("word").textContent = WORDS[settings.level] ?? "";
      long.checked = settings.long;
    });
    this.describe(0);
  }
  /** Ten times sooner, except in Competition. */
  private get faster(): number { return this.mode.id === "competition" || (!this.mode.friend && settings.long) ? 1 : config.quick.times_faster; }
  private describe(i: number): void {
    this.about = i;
    const p = PERKS[i]!;
    $("does").replaceChildren(make("b", {}, p.name), p.does(this.faster));
  }
  label(text: string, sign: string, ready = true, small = ""): void {
    const b = $<HTMLButtonElement>("go"), now = [text, sign, ready, small].join("|");
    if (b.dataset.now === now) return;
    b.dataset.now = now;
    b.disabled = !ready;
    b.classList.toggle("done", !!small);
    b.innerHTML = `${icon(sign)}<span></span>`; b.lastElementChild!.textContent = text;
    if (small) { const s = document.createElement("small"); s.textContent = small; b.lastElementChild!.append(s); }
  }
  progress(part: number): void { $("go").style.setProperty("--got", String(part)); }

  // ---- results
  private results(): void {
    $("again").innerHTML = `${icon("again")}<span></span>`; $("again").lastElementChild!.textContent = t(config.game.again);
    $("home-2").innerHTML = `${icon("back")}${t("Return to title")}`;
    $("beta-2").innerHTML = `${icon("talk")}${t("Tell us on Discord")}`;
    $("write-2").innerHTML = `${icon("mail")}${t("Send feedback")}`;
    $("film-button").innerHTML = `${icon("film")}${t("Old film")}`;
    $("again").addEventListener("click", () => { this.on.again(); });
    $("home-2").addEventListener("click", () => { this.on.title(); });
    $("film-button").addEventListener("click", () => { change({ film: !settings.film }); });
    watch(() => { $("film-button").setAttribute("aria-pressed", String(settings.film)); if (settings.film) $("film-button").hidden = false; });
    // Hidden: whoever puts the big Z on the clock finds an old film
    const box = $("sleepy");
    box.innerHTML = `<svg class="clock" viewBox="0 0 100 100"><circle cx="50" cy="50" r="46" fill="#2b211a" stroke="#cdbda5" stroke-width="5"/>${Array.from({ length: 12 }, (_, h) => { const a = (h * Math.PI) / 6, r = h % 3 ? 37 : 34; return `<path d="M${50 + 40 * Math.sin(a)} ${50 - 40 * Math.cos(a)}L${50 + r * Math.sin(a)} ${50 - r * Math.cos(a)}" stroke="#cdbda5" stroke-width="${h % 3 ? 2.4 : 4}" stroke-linecap="round"/>`; }).join("")}<path d="M50 50V24M50 50H68" stroke="#ffc24b" stroke-width="5.5" stroke-linecap="round"/><circle cx="50" cy="50" r="4.5" fill="#ffc24b"/></svg><b>z</b><b>z</b><b class="big">Z</b>`;
    const z = box.querySelector<HTMLElement>(".big")!, face = box.querySelector(".clock")!;
    let from: [number, number] | null = null;
    z.addEventListener("pointerdown", (e) => { from = [e.clientX, e.clientY]; z.setPointerCapture(e.pointerId); z.classList.add("held"); });
    z.addEventListener("pointermove", (e) => { if (from) z.style.transform = `translate(${e.clientX - from[0]}px, ${e.clientY - from[1]}px)`; });
    for (const kind of ["pointerup", "pointercancel"] as const) z.addEventListener(kind, () => {
      if (!from) return;
      from = null;
      const a = z.getBoundingClientRect(), b = face.getBoundingClientRect(), x = a.left + a.width / 2, y = a.top + a.height / 2;
      z.classList.remove("held"); z.style.transform = "";
      if (x > b.left && x < b.right && y > b.top && y < b.bottom && $("film-button").hidden) { $("film-button").hidden = false; this.sound.play("power_up"); this.toast(t("You found an old film")); }
    });
  }
  /** The switch for sudden death. Only who made the room can change it. */
  wind(on: boolean, mine: boolean, who: string): void {
    const box = $<HTMLInputElement>("wind");
    box.checked = on; box.disabled = !mine;
    $("wind-does").textContent = mine ? t("A gust pushes two who only stand there") : t("A gust pushes two who only stand there. {0} decides", who);
  }
  /** `me` is whose screen this is. `end` says how it ended, if nobody has won it by playing. */
  verdict(s: State, me: 0 | 1, ids: [string, string], names: [string, string], seconds: number, end?: "left" | "offline" | "nobody" | "split"): void {
    const how = end ? "" : s.ending, both = how === "Both", won = both || (s.won === me && end !== "nobody" && end !== "split"), [a, b] = [s.stats![me]!, s.stats![1 - me]!], wins = [s.wins[me]!, s.wins[1 - me]!];
    $("results").classList.toggle("lost", !won);
    $("who-won").textContent = end === "left" ? t("{0} has left", names[1]) : end === "offline" ? t("You were offline for too long") : end === "nobody" ? t("The line between you is gone, and nobody closed the page") : end === "split" ? t("Your computers no longer agree on what happened. Please tell us")
      : both ? t("The salt has done it. The Archon is gone, and so is the shack") : how === "Taken" ? (won ? t("An Archon has taken {0}", names[1]) : t("An Archon has taken you")) : how === "Asleep" ? t("Nobody was there any more, so the match ended") : t("{0} to {1} in {2}", wins[0]!, wins[1]!, clock(seconds));
    $("big").textContent = both ? t("You both broke the loop and escaped!") : end === "nobody" || end === "split" || how === "Asleep" ? t("Nobody wins") : how === "Taken" ? (won ? t("You survived") : t("You perished")) : won ? t("You're out!") : t("Still in here");
    // The other ending: the Archon tells why there was a loop at all
    $("truth").hidden = !both; $("results").classList.toggle("true", both);
    if (both) $("truth").innerHTML = TRUTH.map((p) => `<p>${t(p)}</p>`).join("");
    $("big").classList.toggle("long", both);
    $("title-won").textContent = a.sleptWell ? t("Did a pretty good job at least") : "";
    const n = (x: number) => String(x), rows: [string, string, string][] = [
      [t("Escapes"), n(a.escapes), n(b.escapes)], [t("Grabs"), n(a.grabs), n(b.grabs)], [t("Grabs at air"), n(a.missed), n(b.missed)], [t("Stomped it shut"), n(a.stomps), n(b.stomps)],
      [t("Fakes"), a.fakes ? t("{0} ({1} paid)", a.fakes, a.fakesPaid) : "0", b.fakes ? t("{0} ({1} paid)", b.fakes, b.fakesPaid) : "0"], [t("Items used"), n(a.used), n(b.used)], [t("Items that hit"), n(a.hits), n(b.hits)],
      [t("Lockers opened"), a.empty ? t("{0} ({1} empty)", a.lockers, a.empty) : n(a.lockers), b.empty ? t("{0} ({1} empty)", b.lockers, b.empty) : n(b.lockers)],
      [t("Metres walked"), n(Math.round(a.walked)), n(Math.round(b.walked))], [t("Asleep"), clock(a.dozed), clock(b.dozed)],
    ];
    const table = make("table"), face = (i: 0 | 1) => { const th = make("th"); th.append(make("img", { src: place(`faces/${ids[i]}.webp`), alt: "" }), names[i]); return th; };
    table.append(make("thead", {}, make("tr", {}, face(0), make("th"), face(1))), make("tbody", {}, ...rows.map(([what, x, y]) => make("tr", {}, make("td", {}, x), make("th", {}, what), make("td", {}, y)))));
    $("stats").replaceChildren(table);
  }

  // ---- the sheet
  private readonly quit = make("button", { className: "soft" });
  private sheets(): void {
    $("shut").innerHTML = icon("close");
    $("shut").addEventListener("click", () => { this.close(); });
    $("cover").addEventListener("pointerdown", (e) => { if (e.target === $("cover")) this.close(); });
    addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("cover").hidden) { e.stopPropagation(); this.close(); } });
  }
  get open(): boolean { return !$("cover").hidden; }
  private sheet(title: string, wide = false): HTMLElement {
    $("sheet-title").textContent = title;
    $("sheet").classList.toggle("wide", wide);
    const box = $("inside"); box.replaceChildren(); box.scrollTop = 0;
    if ($("cover").hidden) { $("cover").hidden = false; this.on.sheet(true); }
    $("shut").focus({ preventScroll: true });
    return box;
  }
  close(): void { if ($("cover").hidden) return; $("cover").hidden = true; this.on.sheet(false); }

  /** `leave` is there during a match. */
  settings(leave?: () => void): void {
    const box = this.sheet(leave ? t("The game goes on") : t("Settings")), set = make("div", { className: "set" }), [dark, light] = config.screen.brightness, [slow, fast] = config.screen.mouse;
    const slider = (text: string, key: "brightness" | "music" | "effects" | "voice" | "mouse", low: number, high: number, tell: (v: number) => string, tried?: () => void) => {
      const i = make("input", { type: "range", min: String(low), max: String(high), step: "0.01", id: `set-${key}` }), o = make("output"), l = make("label", { htmlFor: i.id }, text);
      i.value = String(settings[key]); // only after the limits, or the browser cuts it
      const mark = () => { i.style.setProperty("--at", `${((settings[key] - low) / (high - low)) * 100}%`); o.textContent = tell(settings[key]); };
      i.addEventListener("input", () => { change({ [key]: Number(i.value) }); mark(); });
      if (tried) i.addEventListener("change", tried);
      mark();
      set.append(l, i, o);
    };
    const percent = (v: number) => `${Math.round(v * 100)}%`;
    slider(t("Brightness"), "brightness", dark, light, percent);
    slider(t("Music"), "music", 0, 1, percent);
    slider(t("Effects"), "effects", 0, 1, percent, () => { this.sound.play("chosen"); });
    slider(t("Voices"), "voice", 0, 1, percent);
    slider(t("Mouse speed"), "mouse", slow, fast, (v) => `${v.toFixed(1)}×`);
    const off = make("input", { type: "checkbox", checked: !settings.silent }), sw = make("label", { className: "switch" }, off, make("span"), make("em", {}, t("Sound")));
    off.addEventListener("change", () => { change({ silent: !off.checked }); });
    const more = make("div", { className: "row-of" });
    if (!leave) { const b = make("button", { className: "soft" }); b.innerHTML = `${icon("link")}${t("Can't connect?")}`; b.addEventListener("click", () => { this.relay(); }); more.append(b); }
    if (!leave && hasV2) { const b = make("button", { className: "soft" }); b.innerHTML = `${icon("again")}${settings.oldModels ? t("Models: old") : t("Models: new")}`; b.id = "v2"; b.addEventListener("click", () => { change({ oldModels: !settings.oldModels }); location.reload(); }); more.append(b); }
    if (!leave) { const b = make("button", { className: "soft" }); b.innerHTML = `${icon("sound")}${t("Hear all sounds")}`; b.addEventListener("click", () => { this.sounds(); }); more.append(b); }
    const h = make("button", { className: "soft" }); h.innerHTML = `${icon("help")}${t("How to play")}`; h.addEventListener("click", () => { this.help(leave); }); more.append(h);
    const mail = make("a", { className: "soft", href: $<HTMLAnchorElement>("write").href }); mail.innerHTML = `${icon("mail")}${t("Send feedback")}`; more.append(mail);
    if (!leave) { const priv = make("a", { className: "soft", href: app ? `https://${config.game.address}/privacy.html` : "privacy.html", target: "_blank", rel: "noopener" }); priv.innerHTML = `${icon("lock")}${t("Privacy")}`; more.append(priv); }
    if (settings.film) { const f = make("button", { className: "soft" }); f.innerHTML = `${icon("film")}${t("Old film")}`; f.setAttribute("aria-pressed", "true"); f.addEventListener("click", () => { change({ film: !settings.film }); f.setAttribute("aria-pressed", String(settings.film)); }); more.append(f); }
    if (leave) {
      const play = make("button", { className: "go" }); play.innerHTML = `${icon("go")}<span>${t("Play on")}</span>`; play.addEventListener("click", () => { this.close(); });
      this.quit.innerHTML = `${icon("leave")}${t("Leave and lose")}`; this.quit.onclick = () => { $("cover").hidden = true; leave(); };
      box.append(set, sw, more, make("div", { className: "row-of" }, play, this.quit));
    } else box.append(set, sw, more);
  }
  /** For two whose networks don't let each other in. */
  relay(): void {
    const box = this.sheet(t("Can't connect?")), set = make("form", { className: "set wide" }), r = settings.relay;
    box.append(make("p", {}, t("You two talk directly, without a server in between. About one pair in five sits behind networks that forbid that. Mobile data on one side often helps. Or one of you adds a relay, a TURN server that passes everything on. It never sees what you say.")));
    // The name of the relay is the link, wherever a language puts it
    const [before, after] = t("We recommend {0}. We tried it, and it works. Its free plan gives {1} GB a month, without a credit card. Sign up there, and copy address, user and password into the fields.", "\u0000", config.game.relay_gb.toLocaleString(lang)).split("\u0000");
    box.append(make("p", { className: "advice" }, before!, make("a", { href: config.game.relay, target: "_blank", rel: "noopener" }, "ExpressTURN"), after!));
    const field = (text: string, value: string, more: Record<string, unknown> = {}) => { const i = make("input", { value, spellcheck: false, autocomplete: "off", ...more }), b = make("button", { className: "tiny" }), l = make("label", {}, text, i); paste(b, i, (said) => { this.toast(said); }); set.append(make("div", {}, l, b)); return i; };
    const url = field(t("Address"), r.url, { placeholder: "turn:relay.example.com:3478" }), user = field(t("User"), r.user), password = field(t("Password"), r.password, { type: "password" });
    // At once, so that taking the tick away also forgets what was saved before
    const keep = make("input", { type: "checkbox", id: "keep-relay", checked: settings.keepRelay });
    keep.addEventListener("change", () => { change({ keepRelay: keep.checked }); });
    set.append(make("label", { className: "switch" }, keep, make("span"), make("em", {}, t("Save it for next time"), make("small", {}, t("Only on this device. Without the tick, it is forgotten when you close the page")))));
    const b = make("button", { className: "go" }); b.innerHTML = `${icon("check")}<span>${t("Use it")}</span>`;
    /** What is in the fields. Nothing if a part is missing, and then it says so. */
    const typed = () => {
      let u = url.value.trim();
      if (u && !/^turns?:/.test(u)) u = `turn:${u}`;
      if (/\s/.test(u) || (u && (!user.value || !password.value))) { this.sound.play("no"); this.toast(t("A relay needs an address, a user and a password")); return null; }
      return { url: u, user: user.value.trim(), password: password.value };
    };
    set.addEventListener("submit", (e) => {
      e.preventDefault();
      const now = typed(); if (!now) return;
      change({ relay: now });
      this.on.relay(); this.close(); this.toast(now.url ? t("The relay is used from the next room on") : t("No relay"));
    });
    let asked = 0;
    const test = make("button", { type: "button", className: "soft", id: "test-relay" }), said = make("p", { id: "relay-said" }); test.innerHTML = `${icon("link")}<span>${t("Test")}</span>`;
    said.setAttribute("role", "status");
    test.addEventListener("click", () => {
      const now = typed(); if (!now) return;
      if (!now.url) { this.sound.play("no"); this.toast(t("A relay needs an address, a user and a password")); return; }
      const mine = ++asked;
      test.disabled = true; said.className = ""; said.textContent = t("Testing…");
      void probe(now).then((how) => {
        if (mine !== asked) return;
        test.disabled = false; said.className = how === "works" ? "good" : "bad"; this.sound.play(how === "works" ? "chosen" : "no");
        said.textContent = { works: t("Works!"), refused: t("Doesn't work: user or password refused"), silent: t("Doesn't work: no answer from this address"), address: t("Doesn't work: this address isn't right") }[how];
        said.scrollIntoView({ block: "nearest" });
      });
    });
    // An answer counts only for what was tested
    const changed = () => { asked += 1; test.disabled = false; said.textContent = ""; };
    set.addEventListener("input", (e) => { if (e.target !== keep) changed(); });
    set.addEventListener("click", (e) => { if ((e.target as Element).closest(".tiny")) changed(); });
    set.append(make("div", { className: "row-of" }, b, test), said);
    box.append(set);
  }
  private sounds(): void {
    const box = this.sheet(t("All sounds"), true), list = make("div");
    box.append(make("p", {}, t("Everything one can hear in the shack.")), list);
    hear(list, this.sound);
  }
  /** Why two people are in there, told as in a novel. */
  private lore(): void {
    const box = this.sheet(t("The story")), text = make("div", { className: "story" });
    text.append(...STORY.map((p) => make("p", {}, t(p))));
    box.append(text);
  }
  help(leave?: () => void): void {
    const box = this.sheet(t("How to play"), true), k = (key: string) => `<kbd>${key}</kbd>`, h = config.hatch;
    // How two find each other comes first: people expect an account, and there is none
    const found: [string, string][] = [["1", t("<b>Open a room.</b> Press Quick match or Competition, and your code is there.")], ["2", t("<b>Send the code</b> to your friend, or the link, or let them scan the picture.")], ["3", t("<b>They type it in</b> under “Have a code?”, and you are in the same shack.")]];
    const one = make("div", { className: "one" }); one.append(html(found.map(([n, text]) => `<figure><img src="how/${lang}-${n}.webp" alt="" loading="lazy"><figcaption>${text}</figcaption></figure>`).join("")));
    if (!leave) box.append(make("p", { className: "first" }, t("One code is all you need to play with a friend. No email, no password, no account.")), one);
    const steps: [string, string][] = [
      ["hatch", t("<b>Get out through the hatch.</b> Opening it takes {0} seconds. Then click again to jump in, which takes {1} more. An escape is worth 1.00, and 1.00 wins the round.", h.opening, h.jump)],
      ["hand", t("<b>Grab whoever tries.</b> That gives you 0.50 and shuts the hatch. You can only grab while they open or jump, and a grab at air leaves you with empty hands for a moment.")],
      ["boot", t("<b>Pretend.</b> While you open the hatch, the right button lets go of the lid, as often as you like. If your rival then grabs at air, you get {0}.", (config.points.fake / 100).toFixed(2))],
      ["quick", t("<b>Now and then the hatch opens by itself.</b> Then you only have to jump. Or you stomp it shut, and nobody goes. Can you trust each other?")],
      ["ball", t("<b>Items are rare.</b> Snowballs blind, basketballs slow down, and a sweep stuns whoever steps on it, even you. A basketball that misses stays there for anybody.")],
      ["locker", t("<b>When a locker shines, it can be opened.</b> Often it is empty, and meanwhile nobody watches the hatch.")],
      ["wait", t("<b>Don't be a troll.</b> Whoever stays on the hatch for a minute is blown off it, and whoever only stomps will limp. Whoever goes on like that will meet somebody. And whoever doesn't walk for a minute looks asleep, whether they are or not.")],
      ["lock", t("<b>Talk while you play.</b> Voice, video and text chat are built in, off until you switch them on. They go straight to your friend and nobody else, with end-to-end encryption made to withstand quantum computers too.")],
      ["info", t("<b>There are secrets.</b> Easter eggs hide in the shack and in the menus. And there is a good ending that only two who trust each other will find.")],
    ];
    const list = make("div", { className: "steps" }); list.append(html(steps.map(([i, text]) => `<p><span>${icon(i)}</span><span style="all:unset">${text}</span></p>`).join("")));
    const phone = matchMedia("(pointer: coarse)").matches, keys = make("div", { className: "keys" });
    const rows: [string, string][] = phone ? [[icon("hatch"), t("the big button does what is possible now: open, jump in, grab")], [icon("ball"), t("the small one throws, stomps, or lets go of the lid")], [t("Left thumb"), t("walk. Push farther to run")], [t("Right thumb"), t("look around")], [icon("talk"), t("emotes")]]
      : [[icon("left", 30), t("does what is possible now: open, jump in, grab")], [icon("right", 30), t("throws, lays down, stomps the hatch shut, or lets go of the lid")], [k("W A S D"), t("walk")], [k("Shift"), t("run, as long as you like")], [k("1 – 5"), t("emotes: point, laugh, come here, angry, doze off")], [k("Q"), t("or the wheel, held down: emotes")], [k("Enter"), t("write to your friend")], [k("M"), t("microphone")], [k("V"), t("camera")], [k("Esc"), t("settings, or leave")]];
    keys.append(html(rows.map(([a, b]) => `<div>${a}<span>${b}</span></div>`).join("")));
    if (!phone) keys.append(make("p", { className: "rare" }, t("Prefer keys? E uses the hatch and the locker, F grabs, R stomps or lets go, and Space throws.")));
    box.append(list, make("h3", {}, phone ? t("Buttons") : t("Mouse and keys")), keys);
    if (leave) { const back = make("button", { className: "soft" }); back.innerHTML = `${icon("back")}${t("Back")}`; back.addEventListener("click", () => { this.settings(leave); }); box.append(make("div", { className: "row-of" }, back)); }
    // The same with pictures, and what search engines find
    if (!leave) { const more = make("a", { className: "soft", href: `${app ? `https://${config.game.address}/` : ""}guide/${lang === "en" ? "" : `${lang}/`}`, target: "_blank", rel: "noopener" }); more.innerHTML = `${icon("help")}${t("The guide with pictures")}`; box.append(make("div", { className: "row-of" }, more)); }
  }
}
