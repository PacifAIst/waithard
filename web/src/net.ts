// The way to a friend. The program behind it is in crates/hatch-net, and the page only loads it when somebody wants to
// play with one. And the codes that lead two people into the same room.
declare const ONLINE: boolean;

/** A private page forbids connections. There, everything for two can only be looked at. */
export const online = ONLINE;

export type Link = {
  enter(secret: Uint8Array): void; say(message: Uint8Array): void; play(message: Uint8Array): void;
  speak(track?: MediaStreamTrack | null): void; show(track?: MediaStreamTrack | null): void; readonly theirs: MediaStream;
  patient(on: boolean): void; ask(): void; goodbye(): void; leave(): void;
};
export type Relay = { url: string; user: string; password: string };
type Tell = (what: string, more: unknown) => void;
type Program = { default(): Promise<unknown>; Link: new (tell: Tell, turn: string, user: string, password: string, device: string) => Link };

let program: Promise<Program> | null = null;
/** Once per page. `tell` gets every piece of news. */
export async function link(tell: Tell, relay: Relay): Promise<Link> {
  const file = "./hatch_net.js";
  program ??= (import(file) as Promise<Program>).then(async (p) => { await p.default(); return p; });
  program.catch(() => { program = null; });
  const { Link } = await program;
  return new Link(tell, relay.url, relay.user, relay.password, device());
}

/** How long a relay may take to answer. Then it counts as silent. */
const PATIENCE = 10_000;
/** Asks a relay for a way, as a match would, and lets go of it at once. No friend is needed for that. */
export function probe(relay: Relay): Promise<"works" | "refused" | "silent" | "address"> {
  return new Promise((done) => {
    let pc: RTCPeerConnection, refused = false;
    try { pc = new RTCPeerConnection({ iceServers: [{ urls: relay.url, username: relay.user, credential: relay.password }], iceTransportPolicy: "relay" }); }
    catch { done("address"); return; }
    const end = (how: "works" | "refused" | "silent") => { clearTimeout(clock); pc.close(); done(how); };
    const clock = setTimeout(() => { end(refused ? "refused" : "silent"); }, PATIENCE);
    pc.onicecandidate = (e) => { if (e.candidate?.candidate.includes(" typ relay")) end("works"); else if (!e.candidate) end(refused ? "refused" : "silent"); };
    // 700 and above: it was never reached. Below, it answered and said no
    pc.onicecandidateerror = (e) => { if (e.errorCode < 700) refused = true; };
    pc.createDataChannel("");
    pc.setLocalDescription().catch(() => { end("silent"); });
  });
}

export const hex = (bytes: Uint8Array): string => Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
export const random = (n: number): Uint8Array<ArrayBuffer> => crypto.getRandomValues(new Uint8Array(n));
export const hash = async (text: string): Promise<Uint8Array> => new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)));

/** What this tab remembers until it is closed. */
export const tab = {
  get(key: string): string { try { return sessionStorage.getItem(`waithard.${key}`) ?? ""; } catch { return ""; } },
  set(key: string, value: string): void { try { if (value) sessionStorage.setItem(`waithard.${key}`, value); else sessionStorage.removeItem(`waithard.${key}`); } catch { /* then a reload forgets it */ } },
};
/** A random name for this tab, so that it can take back its place in the room. */
function device(): string { let d = tab.get("device"); if (!/^[0-9a-f]{32}$/.test(d)) { d = hex(random(16)); tab.set("device", d); } return d; }

// ---- codes: eight letters by chance, and one that catches mistakes. No 0, O, 1 and I, because people mix them up
const LETTERS = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ", LONG = 9;
const mark = (code: string): string => LETTERS[[...code].reduce((sum, c, i) => sum + LETTERS.indexOf(c) * (2 * i + 1), 0) % 32]!;
export function makeCode(): string { const c = Array.from(random(LONG - 1), (b) => LETTERS[b % 32]!).join(""); return c + mark(c); }
/** Reads a code out of a link, or as somebody has typed it. Null if it can't be one. */
export function readCode(text: string): string | null {
  const t = (text.includes("#") ? text.slice(text.lastIndexOf("#") + 1) : text).toUpperCase().replace(/[^0-9A-Z]/g, "");
  return t.length === LONG && [...t].every((c) => LETTERS.includes(c)) && mark(t.slice(0, -1)) === t.at(-1) ? t : null;
}
export const pretty = (code: string): string => code.replace(/(...)(?=.)/g, "$1-");
export const address = (code: string): string => `${location.origin}${location.pathname}#${code}`;

/** A code is short, so guessing it is made slow. The keys of the call don't come from it alone, see tz-crypto. */
export async function secret(code: string): Promise<Uint8Array> {
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(code), "PBKDF2", false, ["deriveBits"]);
  return new Uint8Array(await crypto.subtle.deriveBits({ name: "PBKDF2", hash: "SHA-256", salt: new TextEncoder().encode("Wait Hard code 1"), iterations: 600_000 }, key, 256));
}
