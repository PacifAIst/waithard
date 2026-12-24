# What we take from tailzap

Read on 24 December 2026 at commit `6d96b14`: 18,000 lines of Rust, licence AGPL-3.0-only.

**There is no Blender in tailzap.** No bpy, no MCP, no GLB file. Its 3D figures are made by Rust while the page runs. So everything about Blender in this project is new.

What it does have is the other half of our game: a room for two people behind a link, a direct and encrypted connection, voice, chat, a page on Cloudflare, and an Android shell. That half is built and tested, on computers and emulated phones more than on real ones, so we copy it.

## Get it

```sh
git clone https://github.com/PacifAIst/tailzap reference/tailzap
git -C reference/tailzap checkout 6d96b14bc7b777c00bb852af76798ee8fa9c42ef
```

`reference/` is not part of our repository. Copy files out of it with `cp`. Never retype them, and never change anything in it.

## Copy as it is: about 4,000 lines

| From | Lines | What it does | What changes |
|---|---|---|---|
| `crates/tz-crypto` | 1,218 | Secret of the link, key rounds, encrypted frames | One more stream, see below |
| `crates/tz-cipher` | 587 | The worker that holds the keys | Passes on key presses |
| `crates/tz-signal`: `lib.rs`, `room.rs` | 241 | Handshake server: lets two people in, sends a third away | Without `film.rs`. One more question: who is still here? |
| `crates/tz-wire`: `lib.rs`, `bytes.rs`, `keys.rs`, `room.rs` | 403 | What the parts say to each other | Four more messages, without the parts for films, files and faces |
| `crates/tz-web/src`: `call.rs`, `server.rs`, `keys.rs`, `event.rs`, `dom.rs`, `settings.rs`, `turn.rs`, `qr.rs`, `media.rs` | 1,606 | The connection itself, TURN settings, QR code, microphone | A third channel. No camera |
| `tests`: `browser.mjs`, `server.mjs`, `room.test.mjs`, `network.test.mjs`, `lab.mjs`, `lab-server.mjs` | 648 | Two people in two real browsers, and two homes behind routers | Names of buttons |

Also `xtask`, `web/keys.js`, `web/_headers`, `wrangler.toml`, `rust-toolchain.toml`, `.cargo/config.toml`, `clippy.toml`, `rustfmt.toml`, `LICENSE`, the jobs `rust`, `calls`, `phone` and `app` of `.github/workflows/check.yml`, and `assets/donate.png` with its link.

Keep the names `tz-…` for copied crates. Then a repair in tailzap is easy to bring over.

## Adapt: about 1,900 lines

| From | Lines | How |
|---|---|---|
| `crates/tz-web/src/app.rs`, lines 815 to 1357 | 543 | How two people get together, and what happens when the connection is lost. Take the logic into `hatch-net/src/link.rs` and leave out every line about the page, the camera and files |
| `chat.rs` | 547 | Chat panel and floating messages. Without files and films |
| `sound.rs` | 243 | Sounds as small tables of notes, played by the browser's synthesizer. Take the player, write new notes |
| `over.rs`, `full.rs`, `phone.rs` | 525 | Why a call ended, in plain words. Full screen. The bridge to the Android app |

## The Android app: about 1,300 lines of Java

`android/` is a window around the same page. All files of the page are inside the app, and only the handshake goes to the server. The build script needs no Gradle and no libraries.

| File | What to do |
|---|---|
| `build.sh`, `icon.py`, `AndroidManifest.xml`, `res/` | New name, new package `io.github.pacifaist.waithard`, new icon and colour. Build with `SERVER=` and our address, so that the app never asks for it |
| `MainActivity.java` | Take out the camera, choosing files, films, and the small window that stays when you leave the app. Go to the whole screen and sideways at the start of a match: `fill(true, true)` does both already |
| `Site.java` | Add `glb` to the kinds of files, and whatever else the page has that tailzap's hasn't. `isFilm` goes |
| `Link.java`, `Sound.java` | As they are. `Sound` makes sure that the other player's voice can be heard |
| `CallService.java` | Keeps the app awake while the microphone is in use. Only that kind, not the camera |
| `Saver.java` | For clips: puts a file that the page hands over into the phone's downloads. Only for videos |
| `test/` | New names. `Checks.java` runs on any computer |

In the manifest, the camera and its service go. The page calls the app `tailzapApp`, and the app sends events named `tailzap-back` and `tailzap-sound`: change them on both sides or on neither (`phone.rs`, `app.rs`, `MainActivity.java`).

The app talks to https addresses only, so a real phone needs the page to be online first. For tests, `LAB=` builds an app that trusts a certificate of our own. The job `phone` in `check.yml` does that: an emulated phone in real calls with a browser. Turn it into a match.

## Leave there

- `tz-fx` (4,561 lines) draws single rigid figures. It has no skeletons, no shadows, no lamps in a room and no GLB files. three.js has all of that.
- `tz-face`, the camera, backgrounds, files, films, splashes, zap.
- `tz-voice`, the four funny voices. They are not in the brief.

## The fast channel for key presses

Tailzap's channel for messages is reliable and in order. One lost packet holds up everything behind it. That is right for chat and wrong for a game, so we add a channel that may lose packets:

1. `tz-crypto/src/frames.rs`: add `Game` to `Stream` and `"game"` to `STREAMS`. **Careful:** `session.rs` uses `stream as usize` as the place in that list, and place 4 belongs to the key rounds (`ROUND`). A fifth stream that is simply added at the end would share its key with them. Give `Game` the number 5 by hand and put `"game"` behind `"round"`.
2. `tz-wire/src/keys.rs`: two orders (`Play`, `FromGame`) and two reports (`ToGame`, `Played`), made like `Give`, `FromFiles`, `ToFiles` and `Given`.
3. `tz-cipher/src/cipher.rs`: seal and open them, as it does for files.
4. `tz-web/src/call.rs`: a third negotiated channel with number 2, `ordered = false` and `maxRetransmits = 0`.

Late and swapped packets are no problem for the encryption: it accepts any of the last 1,024 once.

`docs/PROTOCOL.md` and `vectors/` of tailzap describe every byte. The old streams must still pass `vectors/check.py`.

## What will bite

- **No microphone, no call.** `has_media` ends the call when the microphone is refused, and `begin` does nothing without one. Our game has to work without a microphone. `replace_track(None)` is allowed, so connect without sound and add it later with `speak()`.
- **A reload loses the match.** Only the two browsers that hold the keys of the running call can find each other again. A change of network is fine, a new page is not.
- **Lost after 60 seconds.** `LOST_MS` ends the call. Until then our match waits. What happens then is in section 4 of the plan.
- **Old browsers.** The encryption needs Chrome or Edge 141, Firefox 117 or Safari 15.4. Tailzap has not been tried in Safari yet.
- **Strict page rules.** `web/_headers` allows only our own files. GLB files with pictures inside need `blob:` in `connect-src`, because three.js fetches them from there. Import maps inside the page are forbidden, so three.js has to be bundled.

## How tailzap is written

We go on in the same way:

- One `PLAN.md` with a status line, a "Done when" for each step, and test results as numbers.
- One crate per part. Every file starts with `//!` and says in plain words what is in it.
- Short, plain names (`Room`, `Call`, `Link`). Comments say why, not what.
- No `unsafe`, no warnings from clippy's pedantic rules, `cargo fmt`.
- The rules are tested in Rust without a browser. Whole matches are tested in two real browser windows.
- `cargo xtask build`, then `npx wrangler dev`, then `http://localhost:8787`.
- Built, checked, and only then called done. What has not been tested is written down as not tested.
