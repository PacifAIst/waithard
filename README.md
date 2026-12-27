<p align="center"><img src="brand/card.png" alt="Wait Hard" width="820"></p>

**Two players, one old shack, one hatch in the floor. Whoever gets out first wins the round.** Watch the hatch, watch the other one, fake it, or pretend to be asleep. It can take hours.

> The game where a toilet break can cost you the match.

**State:** it can be played, alone and by two. It isn't online yet.

- **Practice** against a computer rival with ten levels, or send a friend a link for a **quick match** (10 minutes) or a **competition** (hours).
- In the browser, or in an Android app. No account, no ads, nothing to install.
- Eight people with a small skill each, eight perks, two lockers, four items, and a shotgun when nobody dares.
- Voice, video and chat, straight from one computer to the other and encrypted. The server only introduces the two of you.
- After the match, watch every escape and every grab again, and save it as a video for your phone.
- Everything you see is made by the scripts in `blender/` and `V2_Models/blender/`. No photos or scans from elsewhere. Only the body shapes of seven people come from [MakeHuman](https://github.com/makehumancommunity/mpfb2) (CC0), see [V2_Models](V2_Models/README.md).
- English, Spanish, Chinese and Japanese.

<p align="center"><a href="https://whydonate.com/fundraising/support-100-free-open-source-github-repositories"><img src="assets/donate.png" alt="Donate" height="60"></a></p>

## How to play

| | Computer | Phone |
|---|---|---|
| Walk, run | `W A S D`, hold the left `Shift` | left thumb, push farther to run |
| Look around | mouse | right thumb |
| **Open, jump in, grab, open a locker:** whatever is possible right now | left click | big button |
| **Throw, fire, lay down,** stomp the open hatch shut, or let go of the lid | right click | small button |
| Emotes | hold `Q` or the mouse wheel | face button |
| Chat, microphone, camera | `Enter`, `M`, `V` | buttons at the top |

Whoever prefers keys: `E` uses, `F` grabs, `R` stomps or lets go, `Space` throws.

Opening the hatch takes two seconds, and jumping in takes a second click and one more second. An escape gives one point. Grabbing somebody at the hatch gives half a point and shuts it. Now and then, the hatch opens by itself, and then an escape takes one second. Whoever stands there can also stomp it shut, so that nobody goes. One point wins the round, two rounds win the match.

Whoever camps on the hatch is blown off it, and whoever only stomps will limp. And something is said to come if nobody touches the hatch for an hour.

**[Join the open beta on Discord](https://discord.gg/7qjAz9CzY):** find rivals, report bugs, shape the game.

## Build it

You need [Rust](https://rustup.rs) and [Node.js](https://nodejs.org).

```sh
rustup target add wasm32-unknown-unknown
cargo xtask build          # the page and the server
npx wrangler dev           # try it on this computer
```

It fits into Cloudflare's free plan: `npx wrangler deploy` puts it online under your own account. Or let Cloudflare import this repository with the branch `online`, where everything is ready and nothing has to be built.

The finished Android app is [android/waithard.apk](android/waithard.apk). `android/build.sh` makes it. It says at the top what it needs.

[PLAN.md](PLAN.md) has the rules and all decisions. The connection comes from [tailzap](https://github.com/PacifAIst/tailzap), see [docs/TAILZAP.md](docs/TAILZAP.md).

## Good to know

- Without a relay, about 1 in 5 pairs can't connect directly. The settings have a place for a TURN server.
- Each player can see the other's IP address, as in every direct connection.
- Matches with friends need Chrome or Edge 141, Firefox 117 or Safari 15.4, or newer. Not yet tried in Safari.

## Sound credits

- **Songs:** made for this game with [Stable Audio 3](https://huggingface.co/spaces/stabilityai/stable-audio-3) by Stability AI.
- **Footsteps:** [SoundDino](https://sounddino.com/en/), "The sound of footsteps in boots on the ground in the forest".
- **Hatch, locker, jump, breath, boards, shack, wind, rain, the start of a round and a lost one, warnings and the bell:** 22 recordings that the author of the game chose on [freesound.org](https://freesound.org), see [sound/LIST.md](sound/LIST.md). One of them is "Bowl and Spoon Suspense and retraction" by Regan Pinkerton.

`sound/make.py` and `sound/take.py` turn them into loops without a jump and into single steps. All other sounds are our own, made by `sound/effects.py`.

## Licence

[AGPL-3.0-only](LICENSE), code and models alike. The recordings in `sound/originals`, and what is made of them in `web/sounds`, stay under the terms of the people who made them. Copyright (C) 2026 PacifAIst.
