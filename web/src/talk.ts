// Two people who see, hear and write to each other: both seats, microphone, camera and chat. The same pieces stand in
// the lobby and in the corner of a match. Microphone and camera are off until somebody switches them on.
import { t } from "./words";
import type { Sound } from "./audio";
import { copies } from "./clipboard";
import { icon } from "./icons";
import { address, online, pretty } from "./net";
import { app } from "./phone";
import { MOST, type Room } from "./room";
import { people, qr, short } from "./rules";
import { change, settings, watch } from "./settings";
import { place } from "./load";

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const person = (id: string) => people.find((p) => p.id === id) ?? people[0]!;
/** Below this, it is only breath and keyboards. */
const SPEAKS = 0.045;

export class Talk {
  private readonly theirs = document.querySelector<HTMLVideoElement>("#two .them video")!;
  private readonly mine = document.querySelector<HTMLVideoElement>("#two .me video")!;
  private readonly seats = [...document.querySelectorAll<HTMLElement>("#two .seat")] as [HTMLElement, HTMLElement];
  private readonly field = $<HTMLInputElement>("words");
  private sound_: MediaStreamTrack | null = null;
  private picture: MediaStreamTrack | null = null;
  private asking = false;
  private meters: [(() => number) | null, (() => number) | null] = [null, null];
  private spoke = [0, 0];
  private drawn = "";

  /** `typing` is called when somebody begins or ends writing. */
  constructor(private readonly room: Room, private readonly sound: Sound, private readonly say: (text: string) => void, private readonly typing: (on: boolean) => void) {
    for (const [id, sign, what] of [["mic", "mic", "Microphone"], ["camera", "camera", "Camera"], ["call-mic", "mic", "Microphone"], ["call-camera", "camera", "Camera"]] as const) {
      const b = $(id);
      b.innerHTML = icon(sign); b.title = t(what); b.setAttribute("aria-label", t(what));
      b.addEventListener("click", () => { void (sign === "mic" ? this.mic() : this.camera()); });
    }
    $("call-chat").innerHTML = icon("chat"); $("call-chat").addEventListener("click", () => { this.write(true); });
    $("chat").querySelector("button")!.innerHTML = icon("send");
    this.field.maxLength = MOST;
    $("chat-form").addEventListener("submit", (e) => { e.preventDefault(); this.send(); });
    this.field.addEventListener("keydown", (e) => { e.stopPropagation(); if (e.key === "Escape") this.write(false); });
    this.field.addEventListener("focus", () => { $("chat").classList.add("writes"); this.typing(true); });
    this.field.addEventListener("blur", () => { $("chat").classList.remove("writes"); this.typing(false); });
    copies($("copy"), () => pretty(this.room.code), (code) => { prompt(t("Copy this code and send it to your friend"), code); });
    for (const f of document.querySelectorAll<HTMLElement>("#two .frame")) f.dataset.ready = t("Ready");
    const nick = $<HTMLInputElement>("nick");
    nick.value = settings.name;
    nick.addEventListener("input", () => { change({ name: nick.value.trim() }); });
    nick.addEventListener("change", () => { this.room.introduce(); });
    nick.addEventListener("keydown", (e) => { if (e.key === "Enter") nick.blur(); });
    watch(() => { this.theirs.volume = settings.silent ? 0 : settings.voice; });
  }

  // ---- microphone and camera
  async mic(): Promise<void> {
    if (this.sound_) { this.sound_.stop(); this.sound_ = null; this.meters[1] = null; this.tell(); return; }
    const got = await this.ask({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } }, "microphone");
    if (got) { this.sound_ = got; this.meters[1] = this.sound.meter(new MediaStream([got])); got.addEventListener("ended", () => { if (this.sound_ === got) { this.sound_ = null; this.tell(); } }); this.tell(); }
  }
  async camera(): Promise<void> {
    if (this.picture) { this.picture.stop(); this.picture = null; this.mine.srcObject = null; this.tell(); return; }
    const got = await this.ask({ video: { facingMode: "user", width: { ideal: 480 }, height: { ideal: 360 }, frameRate: { ideal: 20, max: 24 } } }, "camera");
    if (got) { this.picture = got; this.mine.srcObject = new MediaStream([got]); void this.mine.play().catch(() => {}); got.addEventListener("ended", () => { if (this.picture === got) { this.picture = null; this.mine.srcObject = null; this.tell(); } }); this.tell(); }
  }
  private async ask(what: MediaStreamConstraints, name: string): Promise<MediaStreamTrack | null> {
    if (this.asking) return null;
    this.asking = true;
    try {
      if (!navigator.mediaDevices) throw new DOMException("", "NotAllowedError");
      return (await navigator.mediaDevices.getUserMedia(what)).getTracks()[0] ?? null;
    } catch (error) {
      const why = (error as DOMException).name;
      this.sound.play("no");
      this.say(!online ? t("This private page may not use your {0}. Online, it can", t(name)) : why === "NotAllowedError" ? app ? t("Allow the {0} in the settings of your phone, under Apps, Wait Hard", t(name)) : t("Your browser doesn't let the game use the {0}. Allow it next to the address", t(name)) : why === "NotFoundError" ? t("There is no {0} here", t(name)) : t("Another program is using your {0}", t(name)));
      return null;
    } finally { this.asking = false; }
  }
  /** Says it to the friend, and gives them the new voice or picture. */
  private tell(): void {
    this.room.link?.speak(this.sound_); this.room.link?.show(this.picture);
    this.room.media(!!this.sound_, !!this.picture);
    this.draw();
  }
  /** A new connection starts with nothing, so it gets everything again. */
  arrived(): void {
    const { link } = this.room;
    if (!link) return;
    this.theirs.srcObject = link.theirs;
    void this.theirs.play().catch(() => {});
    this.meters[0] = this.sound.meter(link.theirs);
    if (this.sound_) link.speak(this.sound_);
    if (this.picture) link.show(this.picture);
  }
  /** Everything off. Also when the friend has gone: nobody is heard later without knowing it. */
  gone(): void {
    for (const o of [this.sound_, this.picture]) o?.stop();
    this.sound_ = this.picture = null; this.meters = [null, null];
    this.theirs.srcObject = this.mine.srcObject = null;
    this.room.media(false, false);
    this.draw();
  }
  hang(): void { this.gone(); $("said").replaceChildren(); }
  get live(): boolean { return !!this.sound_ || !!this.room.them?.mic; }

  // ---- where it stands
  /** Both seats and the chat move between the lobby and the match. */
  move(match: boolean): void {
    const two = $("two"), chat = $("chat");
    if (match) $("hud").append(two, chat); else { $("side").prepend(two); $("left").append(chat); }
    for (const v of [this.theirs, this.mine]) if (v.srcObject) void v.play().catch(() => {});
    this.write(false);
  }

  // ---- seats
  draw(): void {
    const { room } = this, them = room.them, there = room.state === "both" && them !== null;
    const now = JSON.stringify([room.state, room.code, room.text, room.digits, them, room.ready, room.starting, room.mic, room.camera, settings.person, settings.name, room.leads, room.sudden, room.kind]);
    if (now === this.drawn) return;
    this.drawn = now;
    const [a, b] = this.seats;
    a.classList.toggle("empty", !there); a.classList.toggle("seen", there && them!.camera); a.classList.toggle("ready", !!them?.ready);
    b.classList.toggle("seen", !!this.picture); b.classList.toggle("ready", room.ready);
    if (there) a.querySelector("img")!.src = place(`faces/${them!.person}.webp`);
    b.querySelector("img")!.src = place(`faces/${settings.person}.webp`);
    a.querySelector("b")!.textContent = there ? them!.name || short(person(them!.person)) : room.code ? pretty(room.code) : "";
    $("copy").hidden = there || !room.code;
    a.querySelector(".signs")!.innerHTML = there ? icon(them!.mic ? "mic" : "mute") : "";
    $("nick").setAttribute("placeholder", t("Your name"));
    if (!there && room.code && $("qr").dataset.code !== room.code) {
      const [size, ...path] = qr(address(room.code)).split(" ");
      $("qr").dataset.code = room.code; $("qr").setAttribute("viewBox", `-2 -2 ${Number(size) + 4} ${Number(size) + 4}`);
      $("qr").innerHTML = `<path d="${path.join(" ")}"/>`;
    }
    const state = $("state"), name = there ? them!.name || short(person(them!.person)) : "";
    state.dataset.now = room.state;
    state.lastElementChild!.textContent = there ? (them!.where === "results" ? t("{0} looks at the results", name) : them!.ready ? t("{0} is ready", name) : t("{0} is here", name)) : room.text;
    state.title = there && room.digits ? t("Safety number {0}. If {1} sees the same, nobody sits in between", room.digits, name) : "";
    for (const [id, on, yes, no] of [["mic", !!this.sound_, "mic", "mute"], ["camera", !!this.picture, "camera", "dark"], ["call-mic", !!this.sound_, "mic", "mute"], ["call-camera", !!this.picture, "camera", "dark"]] as const) { const o = $(id); o.innerHTML = icon(on ? yes : no); o.setAttribute("aria-pressed", String(on)); }
    $("chat").hidden = !there; $("calls").hidden = !there;
  }
  /** Shows who is speaking. */
  frame(now: number): void {
    this.meters.forEach((m, i) => { if (m && m() > SPEAKS) this.spoke[i] = now; });
    const [a, b] = this.seats, loud = [now - this.spoke[0]! < 350 && !!this.room.them?.mic, now - this.spoke[1]! < 350 && !!this.sound_];
    a.classList.toggle("speaks", loud[0]); b.classList.toggle("speaks", loud[1]);
    document.querySelector("#score .theirs .face")!.classList.toggle("speaks", loud[0]!);
    $("call-mic").classList.toggle("speaks", loud[1]);
  }

  // ---- chat
  /** Opens or closes the line to write on. */
  write(on: boolean): void { if (on && !$("chat").hidden) this.field.focus({ preventScroll: true }); else this.field.blur(); }
  private send(): void {
    const text = this.field.value.trim();
    this.field.value = "";
    if (text) { this.room.talk(text); this.add(text, true); }
    if (document.body.dataset.page === "play") this.write(false);
  }
  add(text: string, mine: boolean): void {
    const p = document.createElement("p"), who = document.createElement("b"), them = this.room.them;
    who.textContent = mine ? settings.name || t("You") : them ? them.name || short(person(them.person)) : "";
    p.className = mine ? "mine" : ""; p.append(who, text);
    const box = $("said");
    box.append(p);
    while (box.children.length > 60) box.firstElementChild!.remove();
    box.scrollTop = box.scrollHeight;
    setTimeout(() => { p.classList.add("old"); }, 9000);
  }
}
