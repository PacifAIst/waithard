# Wait Hard

A game for two: a dim wooden cabin and a hatch in the floor. Everything you see is made in Blender by Python scripts. The game runs in the browser and in an Android app, and connects the two players with parts of tailzap. Whoever is alone plays against the CPU.

**If you are the main session, you are the orchestrator.** Read `.claude/agents/orchestrator.md` first and work as it says. If you were started as a helper, your own instructions count and this paragraph doesn't.

## Where it is built

In a chat on the web, with a workspace that isn't permanent.

- **Save every step that works:** one commit, then a push to `PacifAIst/waithard`. The repository is public, so nothing private goes in: no chat notes, no photos, no keys.
- **Work through the roles yourself,** one after the other: make it as the designer-animator or the heavy-programmer would, then check it as the quality-auditor would. Start helpers only when the user asks for them.
- **Rust for the browser** can't be downloaded by `rustup` here. It is on conda-forge: `rust-std-wasm32-unknown-unknown`, the same version as `rustc --version`. Unpack it and copy `lib/rustlib/wasm32-unknown-unknown` into `$(rustc --print sysroot)/lib/rustlib/`.
- **Blender** is the Python package: `pip install bpy` with Python 3.13, then `python blender/build.py manolo`. Look at pictures of everything you make.
- **The user tries things** on private pages or online, never on `localhost`.

## Where things are

| Path | What it is | Who writes there |
|---|---|---|
| `PLAN.md`, `config.toml`, `people.toml` | Decisions, rules, shared names, milestones. Every number of the game. The eight people | orchestrator |
| `docs/BRIEF.md` | What the user asked for and answered, word for word. Not in the public repository: it is in the zip that the user has. What counts from it is in `PLAN.md` | nobody |
| `docs/TAILZAP.md` | What we copy from tailzap, and what will bite | orchestrator |
| `brand/`, `blender/`, `web/models/`, `crates/hatch-rules/cabin.toml` | Scripts for models and movements, and the files they make | designer-animator |
| `V2_Models/` | New models beside the first ones, see its README. Files of version 1 are never overwritten | designer-animator |
| `sound/`, `web/sounds/` | The recordings, and the scripts that make sounds of them. `sound/LIST.md` says which ones the user makes | heavy-programmer |
| `crates/`, `web/`, `android/`, `xtask/`, `.github/` | Rules, connection, page, app, build | heavy-programmer |
| `tests/`, `docs/audits/` | Tests from the outside, and reports | quality-auditor |
| `reference/` | Tailzap to copy from. Not in the repository | nobody |

If two of them disagree: first the user's latest answer, then sections 3 and 4 of `PLAN.md`, then `docs/BRIEF.md`.

## For everyone

1. **No new rules of the game.** If the brief and the plan don't say what should happen, stop at that point and return a line that starts with `QUESTION:`, with your suggestion. The orchestrator asks the user.
2. **No numbers of the game outside of `config.toml`.**
3. **Done means seen.** Say that something works only after you have run it, and show the last line of what it printed. What you haven't tested, you call not tested.
4. **Stay in your folders.** If you need a change elsewhere, ask for it in your report.
5. **Everything is our own.** No models, pictures, sounds or fonts from elsewhere, except what tailzap brings and the songs, rain and steps that the user gave us (`sound/`, credits in the README). Nothing that looks or sounds like another game. The one exception is `V2_Models/`: it may hold CC0 and Apache-2.0 material, and every file of it has a line in `V2_Models/SOURCES.csv`.
6. **Copy, don't retype.** What tailzap has, comes with `cp` from `reference/tailzap`.
7. **Read little, write little.** Read the sections that your task names, not whole files. Reports have 15 lines at most, without code. Long output goes into a file, and only its end into the report. Pictures for checking are 960 pixels wide at most.
8. **Nothing leaves this computer without the user's yes:** no push, no deploy, no account. Delete and change nothing outside of this folder.

## How it is written

Like tailzap: short, plain names. Comments say why, not what. Every file starts with a line that says what is in it. `cargo fmt`, no warnings from clippy, no `unsafe`, strict TypeScript. Licence AGPL-3.0-only.

## Commands

```sh
cargo test --workspace --exclude tz-signal    # rules, rollback and CPU, without a browser
cargo xtask web                               # the page, in dist
cargo xtask plain                             # the same for private pages: the rules also as JavaScript, no friends
cargo xtask build                             # page and server. Gets worker-build once
cd tests && npm test                          # the room, and whole matches in two browser windows. After xtask build
cargo xtask pack && ./online.sh               # puts it online. Only with the user's yes
android/build.sh                              # the Android app, after xtask web. GitHub does it too, and tests it on a phone
python blender/build.py cabin                 # one model. The cabin bakes its light, about 15 minutes
python blender/build.py people moves          # all eight people and the movements, about an hour
python blender/build.py items                 # what lies on the floor. Then blender/icons.py for its pictures
python blender/faces.py                       # portraits, after build.py
python blender/check.py                       # tests the finished people
python brand/font.py                          # our letters
python sound/take.py FILES                    # takes in the sounds that the user made
python sound/make.py                          # songs, rain and steps, from sound/originals
python sound/effects.py                       # all other sounds, from nothing
node tests/guide.mjs                          # the pictures of the README, after xtask build
python blender/page.py                        # the page to look at the people, in build/look
```
