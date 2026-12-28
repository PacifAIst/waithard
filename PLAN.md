# Wait Hard: build plan

**Status, 26 December 2026: the first version can be played, alone and by two. It isn't online yet. New models (V2) come after that.**

Two players share a small, dim cabin with a hatch in the floor. Whoever jumps in wins the round. Whoever catches the other one trying gets half a point. Competition is best of three and may last for hours, a quick match lasts about 10 minutes, and whoever has nobody to play with can practise against the CPU. Before a match, each player secretly spends 4 points on perks.

[docs/BRIEF.md](docs/BRIEF.md) is what the user asked for, word for word, with the answers that came later. This file says how we build it, and what counts where the brief leaves something open.

| Part | State |
|---|---|
| Eight people, shack, items, movements | done |
| Rules, perks, mini skills, wind, shotgun, lockers | done, 57 tests |
| CPU with 10 levels | done. From level 1 to 10, the higher one wins more often |
| Room for two, chat, voice, video, whole matches | done, tested in two browser windows. Not yet between two homes |
| Menu, settings, touch, results, clips, hidden things | done |
| Android app | done, tested on an emulated phone in a match with a browser. Not yet on a real one |
| Sounds | done. The user chose 20 of them, see [sound/LIST.md](sound/LIST.md) |
| Online | ready on the branch `online`, waits for the user to deploy it |
| New models (V2) | done: seven people and the Archon, see [V2_Models](V2_Models/README.md) |

## 1. Where the game runs

Blender makes everything you see, by scripts. The game itself runs in the browser, and in an Android app that has the same page inside, as in tailzap. Someone in the app can play against someone in a browser.

It doesn't run inside Blender, although the brief says so. Blender's game engine was removed in version 2.80, and tailzap's connection needs a browser. The user agreed to this on 24 December.

## 2. Decisions

| Topic | Decision |
|---|---|
| Blender | 5.2 or newer, as the Python package `bpy`, without a window. The scripts in `blender/` are the work |
| Rules | Rust. One pure function takes the state and the keys of both players and returns the next state, 60 times per second. It knows no clock, no network and no screen |
| Picture | TypeScript and three.js, bundled with esbuild. It draws what the rules say and decides nothing |
| Network | **Two players online, over tailzap's connection.** A link or QR code, direct, encrypted. One more channel for key presses |
| Fairness | Both computers run the same rules and swap only key presses. Late ones are guessed and corrected (rollback, our own in `crates/hatch-sync`, because GGRS brings its own clock and network). Nobody is the host, so nobody has an advantage |
| Android | Tailzap's app, changed for a game: a window around the same page, with all files inside. An APK to install by hand, not from a store |
| One computer | No split screen. Tests play whole matches in two browser windows instead |
| Voice and video | Tailzap's, real. Both are off until someone taps them. The game works without |
| Look | Realistic with a touch of cartoon, see "How the people look" in section 7. Everything is made by our own scripts from simple shapes: no models, photos or scans from elsewhere |
| Sounds | Songs, rain and steps are recordings from the user, and so are the 20 in `sound/LIST.md`. Items, hits, everything of the match, the menu and the loose bulb are made by our own script. All of it is played on each computer by itself: nothing of it goes through the connection between the players |
| Numbers | All in `config.toml`. That includes prices, stacks and strengths of the perks, and the texts on their cards are filled in from there |
| People | Names, bios and skills in `people.toml`. The cards and the Blender scripts read them from there |
| Donate button | Top right on every page, never during a match. Also in the README |
| Online | Cloudflare's free plan, with a Worker of its own |
| Licence | AGPL-3.0-only, because we use tailzap's code |
| Name | **Wait Hard**, in two words. It stands in `[game]` in `config.toml` and nowhere else in the code. The folder keeps its plain name, `hatch-game` |
| Logo | In `brand/`, see section 7 |
| Address | waithard.com, bought on 26 December 2026. www.waithard.com and http lead there. The Android app has the address and its package name, `io.github.pacifaist.waithard`, built in, and both can't change later without making it another app. |
| Originality | Everything is our own. No names, sounds, symbols or looks from another game |

## 3. What the user has decided

From 24 to 26 December 2026.

| | Question | Answer | So we build |
|---|---|---|---|
| 1 | Where does the game run? | "online browser but also android app like in tailzap" | Both |
| 2 | A match ends at 2 won rounds, so nobody is ever 2–0 down in it. Who gets the perk of section 10 of the brief? | "sorry i meant whoever reaches", and later the perk draft | That perk is gone. The draft in section 5 replaces it. Whoever reaches 2 rounds first wins the match |
| 3 | Whom does the shotgun hurt? | "meant to hurt the opponent but chances to explode urself so u got the effect" | The holder fires it at the other player, who is stunned, then has the dizzy screen and is 20% slower for 4 seconds. In 14% of the shots it explodes, and the holder gets what the brief says for that: a red screen, 25% slower for 4 seconds, no step for 2 seconds |
| 4 | What happens with a tie in Practice? | "practice rounds are single ones, yes add a button to restart after a winner is obtained" | Practice is one round. A tie is played again. When there is a winner, the results page has `Wait harder` |
| 5 | The user added this | "while pressing left shift the player runs a bit marching as long as while is pressed (unliminted stamina)" | Holding the left `Shift` is a light, marching run. It never ends by itself, and there is no stamina |
| 6 | The user added this | The perk draft, word for word at the end of [docs/BRIEF.md](docs/BRIEF.md) | Section 5, "Perks" |
| 7 | The user changed this | "lockers are just behind each player in the wall", "opening hatch 3 seconds, jumping into it 2 seconds, opening locker 1 second" | A long, old, badly lit shack. Two lockers built into the short walls, one behind each player's starting place, 4.4 m from the hatch. An escape from a shut hatch now takes 5 seconds. This replaces the 2 seconds of the brief |
| 8 | Is RM 4% or 6% per stack? | "3 ok" | 4%, so 32% at most |
| 9 | Can 2.0–2.0 only happen in round 3? | "Nowe only in last match aplicable yes" | NOWE is a perk for the last round |
| 10 | What kind of game is it? | "a game of long endurance, maybe hours, of concentration over your rival and the hatch" | Matches may last hours. The heart of it is one decision, made again and again: watch the rival, try the hatch, fake it, or go for a locker or an item. Nothing may push the players to hurry except the wind |
| 11 | How often do items come? | "very rarely", "ranges of 5-10 minutes or more", "far from players so they always must move to them" | A new item every 5 to 10 minutes, at least 3 m from both players. Lockers shine every 3 to 7 minutes |
| 12 | How many items can you carry? | "only one item at a time that is replaced in the slot you have to use" | One slot. A new item takes the place of the old one, which is lost |
| 13 | Does a stun at the hatch interrupt? | "Stuns do interrupt" | Sweep and shotgun interrupt the opening and both jumps. The hatch falls shut, nobody gets points, PMDE gets a stack. Snowball and basketball don't interrupt |
| 14 | PMDE can't reach 8 stacks | "Ok balance 4 stacks and adjust values" | PMDE and RM have 4 stacks at most, with stronger ones: PMDE 10% and 15%, RM 8%, which is still 32% at most |
| 15 | What about NOWE? | "Adjust nowe Numbers, consider this is a 4 points single perk so must be strong" | It costs 4 points and halves the time of both jumps. See 19 |
| 16 | How much does PESST give? | "Adjust PESST to 0.5" | 0.5 points, like a grab |
| 17 | Can TAIT cancel the 1 second jump at an open hatch, and does RM speed it up? | "yes to both" | RM does. Letting go of the lid belongs to everybody since 67, and nobody stops a jump any more |
| 18 | Is sudden death on from the start? | "Ok but sudden death can be unmarked in room waiting too" | In Competition it is ticked. Whoever made the room can untick it in the waiting room. Both see it, and a change takes back both `Ready` |
| 19 | How many rounds, and when does NOWE switch on? | "strictly 3 rounds, 5 would be too much", "goes in 3rd round only, and not in 1st" | Best of three. A match ends 2–0 or 2–1. NOWE is on for the whole of round 3, whatever the points, and round 3 only comes after 1–1 |
| 20 | What does Smart Masochist silence? | "not noisy only for them, u can hear ur rival's, unless he got the perk too but both don't nullify" | Only the hatch of its owner is silent for the other one. The owner hears everything. If both have it, both are silent |
| 21 | Does a good fake pay? | "it should give low real score, adjust the price" | 0.05 points when the rival grabs at air because you let go |
| 22 | A fifth emote? | "2 on 5th emote" | Doze off: the body slumps as if its player had fallen asleep |
| 23 | Can the lamps fail? | "you can do blinking, but still visible ok" | They flicker now and then. You always see where everyone is |
| 24 | How do steps sound? | "footsteps must sound natural always with variations" | No two steps sound the same. Sections 2 and 9 |
| 25 | What happens when Smart Masochist is hit? | "he does a new emote like he wants more and hatch speed opening goes a tiny 0.1% or so up" | A movement of its own, `emote_more`, and 0.1% faster opening for each hit |
| 26 | Pause, or going on after a closed page? | "No pauses, if A closes, loses the match and B wins" | Whoever closes the page loses the whole match. This changes section 4 of the brief only for closing the page. Doing nothing still never loses |
| 27 | Which of the new ideas go in? | "Yes to these 4 ideas but for 4 say 'Did a pretty good job at least'" | Creaky boards, breathing, a heartbeat at the start of round 3, and the title "Did a pretty good job at least" for whoever dozes off and then escapes within 10 seconds. Section 4 has the details |
| 28 | What should STML cost? | "Yes to all" | 2 points, and stuns no longer interrupt its owner at the hatch. Now every perk costs 2 or 4: two small ones or one big one. STML itself is gone since 101 |
| 29 | Who hears the hatch open by itself with Smart Masochist? | "Yes to all" | Its owner does, the rival doesn't |
| 30 | Who are the people? | Eight names, looks and bios instead of the four people of the brief | [people.toml](people.toml), four men and four women |
| 31 | Do the people differ? | "Each has a mini skill", "not strong like a perk" | One small skill each, section 5, "Mini skills". |
| 32 | What is the game called? | "last one awake (loa) lastoneawake.com is free for the future" | Replaced by 35 |
| 33 | Which ideas for more players go in? | "1,2,3" | Clips, a quick match and a computer rival. Section 4 and "The CPU" in section 5 |
| 34 | How does someone play alone? | "add a 'practice with cpu' mode and a bar of difficulty" | A mode of its own on the first page, with a bar from 1 to 10 |
| 35 | What is the game called? | "We can't, is not unique", and then "Ok proceed, waithard!!" | Wait Hard. A web search on 24 December found no game with that name. Trademarks were not checked. The button for another match says `Wait harder` |
| 36 | Can the people wear other things later? | "leave open the design for future possible skins for each player in 3 areas as buttons: head, torso and pants/shoes" | Every body is made of three parts that can be swapped, and the menu has a place for three buttons. Section 7, "Skins, later". No skins are made now, and how someone gets one isn't decided |
| 37 | How should it look? | "Must have great logo etc", "a rusty hatch door in semi perfect diagonal, and behind it the text in White", "no Illuminati eye perhaps a clock and ZZZZ" | The logo in `brand/`. The user has seen it and can change it. All pages use its colours |
| 38 | What comes first? | "tomorrow we work on the x8 3d models with blender in vs code" | The eight people came first |
| 39 | Where is it built? | "maybe you can perform good without agents in vs code so we do it via u web only?", "Ok save MD, proceed from here normally, make sure nothing is lost so push to GitHub when necessary" | In the chat on the web. No installation. Every step that works is saved in `PacifAIst/waithard`. The way over VS Code is in [docs/LOCAL.md](docs/LOCAL.md) |
| 40 | How do the people look? | Realistic, but a little like a cartoon, and everything our own | Section 7, "How the people look". This replaces the soft clay |
| 41 | Do they all look the same? | "All faces are kinda a clone", "keep only Manolo face with cheeks fixed and the Chinese woman", "make like one thirds fat, one obesse", "make them thick rather than curvy", "men got boobs, make sure no boobs (critical)" | Every head has its own shape. Naoto and Amara are fat, Priya is slim and womanly with long waves, a knotted field shirt and a short skirt ("make her most cute and feminine"), Tariq is thin, Téo is strong, Ye is small, and Elena is the smallest, with an ordinary healthy body. Heavy bodies are barrels without a waist. A man's chest is one flat board, and so is everybody's seat |
| 42 | What do the fights leave behind? | "All their clothing must look like considerably dirty of dust and if u allow a bit of blood", "broken and used cuz they are fighting in a loop", "Half got a more scary expression" | Mud, dust, tears, ragged edges and some dried blood on everybody. Naoto, Tariq and Elena look frightening. Blood raises the age rating in the stores |
| 43 | Which music, and where? | "one is for the splash screen in title, other when click in title screen cpu practice or quick match, other for competitive", "the waiting page or insert code is title page too. Then end of match audio" | "Sound files" in section 7 |
| 44 | Rain and steps? | "gameplay + footsteps + running (same footsteps 100% faster)" | Rain during the match, recorded steps instead of the synthesizer. Credits for both sites are in the README |
| 45 | The other sounds? | "very important metallic hatch opening, closing with a slam, spiritual sound while it is open", "ouch sounds for females and males all different", "we skip laughing emote" | 59 effects of our own, "Effects" in section 7 |
| 46 | How does the menu go? | "Menu must follow the logic of sounds I said title, click mode and 2 other types of sounds, also return button to title" | Title, then a mode, then who you are, then the shack or the page that waits. "Menu" in section 4 |
| 47 | How dark? | "Light is too strong, consider if only 1 on the hatch suffices to keep the" horror "game ambience" | One lamp, over the hatch. The rest is moon in the cracks and the glow of the stove |
| 48 | Easter eggs? | "a poster of PacifAIst.com logo", "point at the locker 4 times in under 14 seconds it blinks a lot the light", "click 8 times the logo", "In the winner screen drag something you decide and get a filter button that makes all in black and white" | Four, see "Hidden things" in section 4 |
| 49 | Who makes the sounds? | "the audios will be on me except title, practice and quickmatch, competition, results, walk (make it 50% less loud), run …, items, hits", "remove ouch sounds" | The user makes hatch, lockers, breath, boards, shack and wind. `sound/take.py` takes his files in. No cries of pain |
| 50 | How should the pages look? | "minimum clicks and more cute keeping the dark theme", "The font of text is terrible, make it unique" | One page before a match: person, perks and friend side by side. Letters of our own, `brand/font.py`. Bottle caps for the perks |
| 51 | What else belongs on them? | "voice and video and text chat, perks screen selection, bio description of players", "Settings to change a bit brightness, audio volume or off" | All of it. Brightness goes a little up and down |
| 52 | Can one walk through the other one? | "You must implement players collision" | No. Bodies stop 0.54 m apart and slide past each other. Nobody can be pushed, and nobody can block the hatch: from every side of it there is room for both |
| 53 | Where can a sweep lie? | "sweep minimum separation before deploying cancel it too close to other sweep or the hatch, wall or rival" | `[sweep]` in `config.toml`. A ring on the floor shows where it would lie, and a word why it can't |
| 54 | New models now or later? | "Ok finish" | First this version. The new ones come beside the old ones, with a switch in the settings |
| 55 | What can one do at an open hatch? | "when the hatch is open, you can close it with a pisoton or you can enter, so this open the game to negotiation with other" | `R`, or the boot button: a stomp. It needs 0.3 seconds until the hatch is shut and 0.8 in all, gives no points, and is too late for someone who already jumps. The CPU does it too. The numbers and the key are ours |
| 56 | A sound when each round starts? | "add a new sound when each round starts" | `round_begins`, his number 0. It swells during the countdown and is loudest when the round starts. His 5.1, `jump_grabbed`, is for a grab in the middle of a jump |
| 57 | An emote when one chooses a person? | "when select each player no emotes, note to develop later" | Nobody greets any more: they stand and breathe. An entrance of their own for each of the eight comes later, see section 12 |
| 58 | What does one hear after a lost round? | "round lost must have audio here attached" | `round_lost`, only for whoever has lost it |
| 59 | How many keys? | "make single click action for as many as possible like open, minimizing number of keys" | The left click does whatever is possible right now, the right one throws or stomps. `web/src/offer.ts` decides which. The keys still work |
| 60 | How should the round texts be? | "round 2 text was stucked, do it a bit upper and disappear slowly" | Higher, and they fade in 1.6 seconds, also where the system wants less movement |
| 61 | How long is a jump? | "jump inside is not natural 2 seconds like ur stucked 1 second, make it 1 second" | 1 second for every jump. Replaces the 2 seconds of 7. The movement is a leap without hanging at the edge |
| 62 | How fast are the lockers? | "the lockers open and close faster, when you open it closes in the same action" | 0.7 seconds in one go: open after 0.35 with the item in the hand, then shut again |
| 63 | How long does the hatch take by hand? | "the hatch must open manually in 2, not 3 seconds" | 2 seconds. An escape from a shut hatch takes 3 now |
| 64 | Where do the 20 recordings come from? | "all sounds from freesound.org all permissive, even sharing, no need to give credits" | The README names the site, without a list of authors |
| 65 | May the ready game go on the branch `online`? | "Yes push" | Yes. It is played online once the user has deployed that branch to Cloudflare |
| 66 | How does one get in after opening? | "to enter the hatch you gotta click a 2nd time, not like now only in 1 click" | The opened hatch stands open for both, 3 to 8 seconds. A click of its own jumps. One in the last quarter of a second of the opening counts already |
| 67 | Who can let go of the lid? | "hatch open cancel is a feature now with the 8 seconds refresh", then "remove the limit, we have the anti troll already" | Everybody, with the right button, while the lid comes up, as often as they like. Replaces the main part of TAIT. A fake still pays 0.05 |
| 68 | What takes the place of TAIT? | "a hearing warning anytime your rival moves after you point at him or her, to replenish it you gotta open two lockers" | The perk 1983, for 2 points. One finger, one alarm, two lockers |
| 69 | And who stands still? | "if stay 1 minute or more not walking (can move mouse), the emote of sleeping auto enables until you move" | As said. Every key of the game starts the minute again, emotes don't |
| 70 | Can one stomp while somebody jumps? | "when the animation to jump is ongoing, u cannot step on it" | No. And nobody can begin a jump under a foot that already comes down, so a stomp never fails any more |
| 71 | How long after a round? | "stucked like 3 seconds doing nothing and disable their move" | 2.2 seconds instead of 4.5, and nobody walks |
| 72 | A basketball that misses? | "does not disapear if fail the shot and any other player can take it again" | It rolls back from the wall and lies there |
| 73 | How long do messages stay? | "double duration all messages" | 5.6 seconds |
| 74 | Too much stomping? | "3 or more times … in a short period like 1 minute, a warning … if do again … limping status with a timer of 4 minutes and cant step in the hatch" | 3 stomps in a minute: a warning for a minute. 3 more in that minute: 4 minutes of limping, 15% slower and without a stomp. Since 102, it ends with the round |
| 75 | Too much grabbing? | "can click only when other is opening hatch or diving in" | As said, and for half a second after they let go, because a fake lives from that |
| 76 | Camping? | "wind pushes you after a warning … called 'Camping Police' … of 10 seconds in sec 50, and in sec 60 it pushes you like the air but x4 stronger" | As said, within 1.3 m of the hatch, and always away from it. The time runs back four times as fast outside |
| 77 | An hour without the hatch? | "Archons are not satisfied, keep feeding us or perish!", and what follows | As said. It starts at 0.7 metres per second and gets faster, up to 3.2. The shotgun falls down in the corner that is farthest from it. In Quick match after 6 minutes, with half a minute of warning |
| 78 | And for trolls? | "maybe you can bring the archon also if the anti abuse is too weak after a couple of trolling cycles, you decide" | A limp and a push are a strike each. After 3 strikes, with less than 5 minutes between them, an Archon comes for that player only. Whoever stays away from it for 45 seconds is let go. Its touch loses the match |
| 79 | Both are gone? | "of both players are afk for more than 8 minutes" (the sentence ended there) | Our choice: the bell, "Is anybody there?" for a minute, and then the match ends without a winner. The mouse of one of them is enough to go on |
| 80 | Discord? | "add a button to join Discord with the game" | On the title page and with the results |
| 81 | How big is the page? | "correctly viewed with all items at 80% so do that reduction" | Words go down to 10 pixels, and windows less than 720 high have a tighter lobby. Measured from 1920x970 to 844x390 |
| 82 | Codes? | "add tiny buttons to copy and paste the text codes" | Copy beside the code of the room, paste beside "Have a code?", which goes straight in, and beside the fields of a relay |
| 83 | How does a new version get online? | "push it from github so no more cloudflare commands" | Cloudflare watches the branch `online`, only that one. `./online.sh` is enough |
| 84 | Languages? | "4 languages in total to switch with a button: English, Spanish, Chinese and Japanese" | `web/src/table.ts`. The build stops at a text that nobody has translated. Names of perks stay English |
| 85 | A phone held upright in a match? | "in game still portrait instead of landscape" | The page lies down by itself, `web/src/shape.ts`, and fingers are turned with it. On the title page, all buttons are at the left |
| 86 | Being grabbed? | "Add 1983.mp3 sound when you are grabbed and hit-like 1 second red frame" | Also when something hits you. It fades once and never blinks |
| 87 | A story? | "2 players are looping forever in a shack … one archon is the responsible" | Button "The story", `web/src/story.ts` |
| 88 | The secret ending? | "it must reveal it was the whole goal of that perverse loop" | The Archon could not end itself. It needed two who would rather end it than each other. Told with the results |
| 89 | How do two find each other? | "this game needs only one code … with mini screenshots" | First thing in How to play. `tests/how.mjs` takes the pictures again |
| 90 | Feedback? | "Button to send feedback, add it like an email to hello@pacifaist.com" | Title page, settings and results |
| 91 | New people? | "green light to use that 3D humans plugin … faces are very different each other" | Seven new ones in `V2_Models/`, shown by default. Ye stays the first one ("Ye is a masterpiece don't touch her"), her new version waits in `V2_Models/characters/ye` |
| 92 | Manolo? Priya? | "a cool cap", "blonde", "better show skin and her clothes a bit more wasted like scratches blood etc" | A cap with ZZZ. Emerald blouse, torn pencil skirt, tall boots |
| 93 | The Japanese man? | "call japanese guy everywhere Naoto Matsumoto", "The moustache is terrible, better remove it" | Everywhere, also in file names and rules |
| 94 | Emotes? | "New hotkeys 1,2,3,4,5 for the emotes too" | In the order of the wheel |
| 95 | How is the shotgun held? | "terribly hold trespassing it" | With both hands, `web/src/arms.ts`. On the back while the hands are busy |
| 96 | What does an Archon look like? | "more creepy", "semi transparent grey or white like smoke" | Our own creature of twisted cords, without eyes, with the clock. `V2_Models/blender/archon.py` |
| 97 | Where does the salt against an Archon come from? | "Shotgun not respawning during the archons wait, u should got it or not from gameplay so u kinda shoot it by chance or plan to keep it" | Only from the ordinary shotgun. None appears from the bell until they are gone, so the last chance is just before it. This replaces what no. 77 says about the corner |
| 98 | How many come for a troll? | "appear 3 archons for the troll so even with x2 shotguns one may left" | Three, from the three corners that are farthest from them. They stand still for 2.5 seconds while they appear. One shot takes one of them. This replaces the single one of no. 78 |
| 99 | How big is the Android app? | "Compress the app under 25mb to fit normal GitHub files" | `web/squeeze.mjs` packs the shapes without loss, for the website too. The signed app is `android/waithard.apk`, and the button on the title page points to it |
| 100 | Does How to play fit? | "no cabe en la pagina, por 2 columnas los 7 +1 nuevo indicando algo como que easter eggs in un buen final secreto" | Two columns with eight points, the last one about secrets, without telling them. Fits from 1024x700 on. Smaller windows scroll, which no sheet did before |
| 101 | Two new perks? | "Replace 2 perks STML and ET with new logos: Wait-Healing … every locker you open reduces 0.05 to the score of other from catches … Play with fire … Every time you get in front of the stove and do any complete emote, the next time you stomp the hatch opened by ur rival or when \[it\] opens gives you 0.10" | Section 5. Same price as before, 2 each. Nothing cancels anything any more |
| 102 | Warnings on top of each other? | "Anti abuse superposed msgs and time in text match number and must reset in each new match" | Large words, warnings and news stand below each other in one column. The text says the same seconds and stomps as the number. Warnings, limps and strikes end with the round, so nothing comes along into the next round or match |
| 103 | How large are camera and points? | "make double size the webcam window in game and +50% the score and timer" | Done. The own picture moved to the right corner, because both don't fit on the left |
| 104 | Which relay? | "we recommend ExpressTurn … make the text clickable, we may add a referral in the future" | In the settings, under "Can't connect?". The user wrote 100 GB a month, their page says 1,000 |
| 105 | How safe is the chat? | "more strong mention to safe private postquantum cyber security of voice, video and text chat" | On the title page, in the waiting room, in How to play, the guide, the README and the privacy page. Only for voice, video and chat, because key presses have only the lock of the browser |
| 106 | Is the relay saved? | "add a tick to save the turn server for next times to be marked or unmaked" | A switch under the fields, on at first, as it was before without saying so. Switched off, it forgets at once what was saved, and a relay lasts until the page is closed |
| 107 | Does the relay work? | "a button to say 'test' connection to say Works! or not" | "Test" beside "Use it" asks the relay for a way, as a match would, and lets go again. It says Works!, or which of the three went wrong: the address, no answer, or user and password. It saves nothing |

**No question is open.** What comes next is in section 14.

**To balance by playing.** The numbers are computed or guessed, not felt.

| What to watch | First thing to try |
|---|---|
| The hatch opens by itself 2 or 3 times per minute. Over hours, is that tension or tiring? | `hatch.opens_after` 30 to 90 |
| The trip to the locker takes 3.2 seconds and an escape from a shut hatch only 3. So whoever leaves can only win the race if the rival is slow, or stands away from the hatch | `hatch.jump` 1.4 |
| Floor and lockers together give one item in about 5 minutes. RM needs about half an hour for 4 stacks, if one player opens every locker that shines | `locker.shines_every` |
| A fake that works pays 0.05, and one that is caught costs 0.5. So it is worth it if fewer than 1 in 11 are caught. 20 good fakes win a round | `perks.tait.pays` 3 |
| Letting go is free for everybody now, and a fake that is seen costs nothing. If matches are only fakes, that is why | `hatch.rest` 12, or `points.fake` 3 |
| The Camping Police sends both away from the hatch about once a minute. Does that make tension, or is it a chore? | `camping.radius` 1.1, `camping.pushes` 90 |
| Three stomps in a minute can happen to somebody who only defends the hatch well. The first warning costs nothing | `troll.stomps` 4 |
| Mini skills should be noticed, but never decide a match | The numbers in `[skills]` |
| NOWE sleeps in every match that ends 2–0, which is half of them between equal players. In round 3, its jump can hardly be stopped | `perks.nowe.jump_times` 0.6 |
| PESST gives half a round for 30 minutes at the hatch, where the Camping Police pushes every minute, which is no step. The rival isn't told | `perks.pesst.still_for` 45 minutes |
| 0.1% of 2 seconds is 2 milliseconds. The game counts in steps of 17, so it takes 9 hits to gain the first one. It is a joke, not an advantage | `perks.smart_masochist.faster_per_hit` 1%: after 10 hits, 1.8 seconds |

**PMDE:** the user asked us to speak up if we read it differently. We don't. Whoever lets go of their own opening gives nobody a stack.

## 4. What the brief leaves open

Something has to happen in these cases, and the brief doesn't say what. These are our choices, and the user can change any of them.

**These four come close to new rules.** The user has seen them and has not said yes or no. They are built as written here:

- **After a grab,** the hatch falls shut, both stand still for 1 second, then both are free.
- **A missed grab** costs 0.6 seconds, so that nobody can hammer the key.
- **The sweep** catches everyone, also the one who laid it, from 1 second after that. Both players see it.
- **Once you jump,** you can't stop by yourself. Before that, you can let go of the lid.

**The same goes for these five, about the perks:**

- **The perks are there in all three modes.**
- **Rival picks stay hidden for the whole match,** not only during the draft. Some give themselves away: the outline of Smart Masochist, or WH when it takes points.
- **PESST is silent for the rival.** Their screen shows no message and leaves the 0.5 points out of the score until the round ends. If the 0.5 points win the round, it ends at once, for both.
- **PESST and the shotgun:** the 0.5 points don't count as "scoring a point". Otherwise PESST would secretly keep the shotgun away.
- **Opening a menu** starts the PESST timer again from zero, because the 30 minutes have to be continuous. The chat and the emotes are not menus.

**The rest:**

- **Mouse and keys:** `W A S D` walk, left `Shift` held down runs, mouse looks around. **The left click** does what is most urgent: grab, else jump in, else open the locker, else open the hatch, else throw. **The right click** stomps the open hatch shut, else throws, fires or lays down. While the lid comes up, it lets go of it. For half a second after the rival has let go, a left click is still a grab, because a fake only pays when somebody falls for it. For as long after the hatch has shut, a left click does nothing, so that nobody pulls it up by mistake. Keys for the same: `E` hatch and locker, `F` grab, `R` stomp and let go, `Space` throw. Hold `Q` or the mouse wheel for the emotes, `Enter` chat, `M` microphone, `V` camera.
- **Phone:** held sideways. The left thumb walks, and a wide push runs. The right side turns the camera. A big button for the left click, a small one for the right click that is only there when there is something to do, and one for the emotes.
- **Before a match:** one page for everything: person, bio, skill, perks, and with a friend also link, code, chat, voice and video. The match starts when both have pressed `Ready`. Until then, everyone can take it back and change their picks.
- **The same person twice** is allowed. The second one wears another colour.
- **Skins** only change how someone looks: never the size for hits, the reach, the skill or how well they can be seen in the dark.
- **Mini skills are no secret:** you see who your rival is, so you know their skill. They work in all modes.
- **Three modes:** `Practice` against the CPU, `Quick match` and `Competition` with a friend, all with the same hatch, movements, effects and points.
- **Codes** look like `KRM-4T9-XWP`: eight letters by chance and one that catches mistakes. No 0, O, 1 or I. The link holds the same code behind the `#`, which no server sees.
- **Quick match:** best of three, with wind and shotgun like Competition. Items, lockers, wind, shotgun and PESST come 10 times faster. A round lasts 4 minutes at most, then the player with more points has won it. At a tie, it goes on until the next point. So a match takes about 12 minutes at most, unless a round is tied.
- **Clips:** `Watch clips` on the results page. Every escape, every grab and every fake that paid is there, with up to 15 seconds before it, played again from a wall of the shack where both can be seen. `Save clip` makes an upright video of it with the logo at the end. Only after the match, because it shows what was hidden. Voices and chat are never in it, and both appear with the names of their people.
- **Winning a round:** reaching 1.0 with any mix ends the round at once, in all modes. A clock only decides a round that nobody has finished.
- **Wait harder,** the button for another match, is on the results page of all modes. It leads back to the perk draft, because picks last for one match. A tie in Practice that is played again is still the same match with the same perks, but the points of the tied round are dropped.
- **Hatch points are very rare:** without PMDE, one comes about every 12 hours. With 4 stacks of PMDE, about every 18 minutes.
- **At the hatch:** only one player can use it at a time. If both press in the same tick, the nearer one gets it, and if both are equally near, chance decides.
- **The hatch by itself:** opens after 12 to 30 seconds. It waits while someone is using it.
- **Items:** they come to a free spot by chance, at least 3 m from both players and 1 m from the hatch. If there is no such spot, to the one that is farthest from both. They stay until someone takes them, except hatch points. Hatch points count at once and don't use the slot. In a new round, hands are empty.
- **Lockers:** one opens only while it shines, and chance decides which of the two shines next. Never both at once. Each player may open either one. Your own is behind you when you look at the hatch, so its shine flickers over the floor and walls as far as the hatch. If it isn't empty, it holds one of the four items, with the same chances as on the floor.
- **Effects:** the same effect again starts its time anew. Of two slowdowns, the stronger one counts, and it slows walking and running alike.
- **Wind:** motionless means not walking and not using the hatch or locker. Looking around, emotes and chat don't protect you. It pushes both in the same direction.
- **Shotgun:** comes when nobody has scored since the match began, and again every 5 to 10 minutes while that is so. It takes the one slot like any item, has one shot, and flies like a ball. Whether it explodes is decided when it is fired. None comes from the bell of the Archons until they are gone.
- **Closing the page** loses the whole match, also a reload, `Leave`, and the back button of the phone after a warning. The other one wins at once. Before the match, the room says so.
- **Lost connection:** nobody can tell a dead battery from a bad network at once, so the match waits for 60 seconds. Then both pages report to the server. If only one does, it has won. If both do, nobody has closed anything, and the match ends without a winner.
- **The stomp** works from everywhere in reach of the hatch while nobody uses it. Whoever stomps can't move meanwhile and can't be grabbed for points, because they aren't trying to get out. Afterwards the hatch waits as long as ever before it opens again.
- **Doing nothing** alone never loses, however long it lasts. Only an Archon can change that, after an hour in which nobody has touched the hatch.
- **A fake pays** when the rival presses grab within 0.5 seconds after you let go, from where they would have caught you. Once per fake. The fake looks and sounds exactly like a real opening. Its points count like all others, also for the shotgun.
- **Looking asleep** can mean three things: chosen, a minute without a step, or really asleep. Nobody can tell which.
- **Dozing off** goes on until its player presses a key of the game. Looking around and the chat don't end it. The wind takes it for what it is: motionless.
- **A hit,** for Smart Masochist, is whatever the rival does: snowball, basketball, sweep, shotgun or a grab. `emote_more` begins when the body is free again, and walking ends it. During an opening or a jump, it is left out, but the hit still counts. Both players see it.
- **Creaky boards:** two on the straight way from the hatch to each locker, always the same four. They look a little more worn than the others. A foot on one is heard in the whole shack, for both players. Walking around one costs less than a tenth of a second at a run. Steps next to it still sound as always.
- **Breathing** is heard when the other one is within 1.5 m and behind you, not when you can see them. Otherwise it would go on for hours while both stand at the hatch. For 5 seconds after a run, it is faster.
- **The heartbeat** lasts 6 seconds, gets quieter, and is the same for both. It comes with or without NOWE, so it gives nothing away. The hatch can't open by itself in that time.
- **The title** "Did a pretty good job at least" stands next to the name on the results page. It counts from the moment the player wakes up, in any round, won or lost match. It gives no points.
- **Menu:** the title page has `Practice`, `Quick match`, `Competition` and a line for a code. A mode leads to the one page before a match. `Return to title` is on every page and in the shack. Songs: `title` on the title page, on every waiting page and where a code is typed, `practice` for Practice and Quick match, `competition` for Competition, `end` with the results.
- **Hidden things:** they change nothing in the game. 1. A small, rusty enamel sign of PacifAIst.com on the north wall, beside the window. 2. Four times `Point` at a locker in less than 14 seconds: the lamp goes wild for 4 seconds, for both players, at most 2.5 times per second, because faster flashes can make people ill. 3. Eight clicks on the logo: "Go click yourself! :) Made in Jaén, Spain". 4. On the results page, drag the big Z of the logo onto the clock: a button `Old film` appears and turns everything black and white until it is clicked again. It is one filter of the browser over the finished picture (`filter: grayscale(1)`), costs next to nothing, and is remembered on this device. **It is built with the results page, in milestone 3a.**
- **Lamps** get up to a third darker for a moment, never more, at most 3 times per second, and at the same time for both players. The shine of a locker is colder and brighter, so nobody mixes them up. For those who asked their device for less movement, the lamps don't flicker.
- **More movements** than the brief lists: throwing, being grabbed, dozing off, and wanting more.

## 5. The rules, exactly

**Time** is counted in ticks, 60 per second. **Points** are counted in hundredths: an escape is 100, a grab 50, a hatch point 10, a fake that pays 5, PESST 50. The screen shows two decimals. Decimal numbers would not do inside: ten times 0.1 is 0.9999999999999999 on a computer.

**In every tick, in this order:**

1. Read the keys of both players.
2. Stuns, slowdowns, other effects, the limp and the time until one can let go again run down. The PESST timer goes on or starts again.
3. Bodies move: steps, then wind, then the Camping Police.
4. Balls fly and hit. Sweeps go off. A stun interrupts whoever is at the hatch, and gives a stack of PMDE. Hits are counted for Smart Masochist.
5. Items are picked up. A locker opens, and an empty one gives a stack of RM. Emotes start and stop.
6. Grabs, the stacks of PMDE, and the points for a fake that the grab fell for.
7. The hatch: stomps, letting go, opening, jumping, escaping.
8. Chance: the hatch by itself, new items with PMDE, the shine of the lockers, shotgun. Then the Archons.
9. Points, also from PESST, and the end of the round.

Grabs and stuns come before escapes. That is why both still count in the very last tick. They also come before letting go: whoever does it in the same tick is caught.

**The hatch:**

| State | `E` within 1 m | What ends it |
|---|---|---|
| Shut | starts the opening | after 12 to 30 seconds, it opens by itself |
| Open | starts the jump, 1 second. A stomp shuts it | after 3 to 8 seconds, it falls shut |
| Someone opens it, 2 seconds | in the last quarter of a second: jumps as soon as it is open. `R` or the right button lets go | it stands open for both |
| Someone jumps | nothing | the last tick: escape, 100 hundredths |

A grab in the last two states gives the grabber 50 hundredths and shuts the hatch.

**Leaving the hatch should be a real decision.** Section 3 says how far that is true with the numbers of today. From the edge of the hatch, running to a locker, opening it and running back into reach takes 3.2 seconds. An escape takes 3 seconds from a shut hatch and 1 second from an open one. At a walk, the trip takes 4.5 seconds, after a hit with the basketball 4.1, and that is too long. A rival with 4 stacks of RM escapes from a shut hatch in 2.5 seconds. So with the numbers of 26 December, everybody who leaves gives the rival a chance. With NOWE, the jump takes 0.5 seconds. Seeing it and running around the hatch takes about as long, so in round 3 the rival has to stay very close. That is what the 4 points buy. Look at both when tuning. Whoever changes one of these numbers checks the others too.

**A new round** clears sweeps, items and effects, but nothing that belongs to a perk, shuts the hatch, starts all waiting times anew and puts both players at the same distance from the hatch.

**The end:** Practice ends with its one round. All other modes end when someone has won 2, so after round 2 at 2–0 and after round 3 at 2–1. There is never a round 4.

**Chance** comes from one generator inside the state. Both computers draw the same numbers in the same order.

### Perks

Each player has 4 points for these 8 perks before the match. No perk can be taken twice, and taking none is allowed. Picks are fixed when the match starts. Stacks, rest times, hits, the PESST timer and whether it was claimed last through all rounds, and end with the match.

| Perk | Price | What it does |
|---|---|---|
| **1983** | 2 | Point at your rival, from up to 25 degrees beside them. As soon as they have stood still for half a second, their next step, or anything else they do, sets off an alarm that only you hear. Then it is used up, until you have opened two lockers. It goes on into the next round |
| **WH** Wait-Healing | 2 | Each locker you open, empty or not, takes 0.05 from what the rival got for grabs in this round. A grab gives them 0.50, and after one locker they have 0.45. Never more than the grabs brought, and other points stay. In a new round, everybody starts from zero anyway |
| **PWF** Play With Fire | 2 | A complete emote in front of the stove, up to 1.2 m from its fire, lights the fire. Your next stomp that shuts a hatch opened by the rival, or by itself, gives 0.10 and uses it up. A stomp on your own hatch gives nothing and leaves it burning. Dozing off never ends, so it doesn't count |
| **PMDE** Purple Monkey Dishwasher | 2 | A stack each time the rival interrupts you at the hatch with a grab or a stun, during the opening or a jump. At most 4. When an item is due, every stack adds 10% that it is a hatch point, and 15% that this hatch point lies in a locker instead of on the floor |
| **RM** Resilience Matters | 2 | A stack for each empty locker you open. At most 4. Every stack makes you 8% faster at opening the hatch, and at the jump into an open one. The jump after opening it yourself stays as it is |
| **NOWE** No One Waits Eternally | 4 | In round 3, your jumps take half the time: 0.5 seconds instead of 1 |
| **Smart Masochist** | 4 | The rival doesn't hear the hatch when you open it, nor when it opens by itself. You do. Each hit you take makes your opening 0.1% faster, and your body asks for more. In return, the rival sees an outline around you: blue while you press none of `W A S D`, red while you do. Steps, grabs and jumps sound as always |
| **PESST** Pushing Every Single Second Through | 4 | After 30 minutes without `W A S D`, 0.5 points, once per match |

**Details:**

- **Faster** means more speed, so 32% faster turns 2 seconds into 1.52, and 1 second into 0.76. NOWE halves the time itself.
- **1983** says nothing to the rival, but they can see you point. What pushes them, like the wind, is no step.
- **WH** tells both: the rival sees why their points went down.
- **PWF** burns only for its owner: the fire in the stove grows on their screen. It holds one fire, however many emotes they make, and keeps it into the next round.
- **PMDE** rolls before the normal draw, and only when an item is due anyway. If both players have it, their chances add up. The hatch point is for whoever gets it first. In a locker, it waits for the next time that this locker is opened, and is lost at the end of the round. That locker is then not empty.
- **PESST** goes on while you look around, use the hatch, grab, throw, or are pushed by the wind. On a phone, the left thumb must not touch the stick. Time between rounds and while the connection is lost doesn't count, and doesn't start it again.
- **Smart Masochist against Smart Masochist:** nothing cancels. Neither hears the other one's openings, and both see an outline.
- **The outline** is drawn from the body itself, in its own pass, and no darkness dims it. Furniture in front of the body hides it.

**The draft** shows 8 cards with prices, the points that are left, and what is too expensive in grey. Of the rival, you only see whether they are ready.

**Hidden and fair:** with `Ready`, each side sends a fingerprint of its picks. Only when both are ready, the picks follow. Both sides check the fingerprint and the 4 points, and otherwise the match doesn't start.

**On the screen during the match,** only for their owner: the perks with their state (active, resting), the stacks of PMDE and RM as "3 of 4", what 1983 is waiting for, a badge when NOWE is on, the current colour of the own outline, and the PESST timer with its progress, or "claimed".

### Mini skills

Each person has one, and it is always on. **No mini skill touches the times of the hatch, points or chances.** That is what perks are for.

| Person | Skill | What it does | Others |
|---|---|---|---|
| **Manolo Herrador** | Off and on again | moves again after 0.9 s when stunned or grabbed | 1.0 s |
| **Naoto Matsumoto** | Rearview mirror | hears breathing behind him from 2.5 m | 1.5 m |
| **Tariq Al-Mansoor** | Still flying | camera 2.5 m behind and 1.8 m high | 2.2 and 1.6 m |
| **Mateo "Téo" Ferreira** | Never off beat | runs 3% faster: 0.07 s on a trip to the locker | |
| **Amara Osei** | Load-bearing | creaky boards are 1.25 times as loud as a normal step | 2.5 times |
| **Elena Novak** | One breath | is heard breathing only for 5 s after a run | always |
| **Priya Nair** | Trace evidence | sees a locker begin to shine 0.5 s earlier | |
| **Ye Park** | Steady hand | is ready again 0.5 s after a missed grab | 0.6 s |

- **Naoto against Elena:** he hears her only after a run, but then from 2.5 m.
- **Priya** can't open the locker any earlier than others. It opens when it shines for both.

### The CPU

A rival for people who have nobody to play with right now. It is ordinary code in Rust, not a language model: it runs on the player's own computer or phone, costs nothing and needs no network.

**It plays fair.** It gets what a player would see and hear, and gives back the same keys a player could press. It never knows the rival's perks, what comes next by chance, or what happens behind its back without a sound. Smart Masochist, Elena and creaky boards work on it as on anyone.

**How it decides:** a few times per second, it compares what it could do now: watch, try the hatch, fake, go to a locker or an item, use its item, or pretend to be asleep. For each, it computes whether the rival could get there in time. It mixes its choices, so that nobody can learn it by heart. From level 6 on, it remembers what its rival falls for in this match.

**The bar** goes from 1, "Half asleep", to 10, "Never blinks". It starts at 3 and remembers the last choice. It changes only how human the CPU is, never the rules:

| | Level 1 | Level 10 |
|---|---|---|
| Reacts after | 0.9 s | 0.24 s, like a quick person |
| Looks away | every 12 s, for 3.5 s | every 150 s, for 0.6 s |
| Does something silly | 12% of its decisions | 0.4% |
| Waits until the opening looks serious instead of falling for a fake | 1 in 10 | 19 in 20 |

**Tried on 24 December** in a small throwaway model with the hatch, walking, grabs, fakes, lockers and balls, without sound and perks. With these numbers, each level won between 60% and 71% of 400 matches against the one below. It has never played against a person yet.

**A match against it** is a quick match. With `Full length`, it is a Competition with all its long waits. The CPU chooses its person and its perks by chance, and the results page has `Challenge a friend`, which makes a room.

## 6. The parts

```
config.toml        every number of the game
people.toml        names, bios and mini skills of the eight people
brand/             the logo and the script that draws it
blender/           scripts that make every model and movement, and check them
web/models/        the GLB files they write
crates/hatch-rules   the rules, and what each player can see and hear
crates/hatch-net     getting together and staying together, in the browser
crates/hatch-sync    rollback: both computers play the same match
crates/hatch-web     the rules for the page
crates/hatch-cpu     the computer rival
crates/tz-*        copied from tailzap: encryption, handshake server, messages
web/src/           what you see and hear
web/               index.html, style, icon, fonts
android/           the app: a window around the same page
xtask/             the build
tests/             whole matches in two real browser windows
docs/              brief, tailzap map, audit reports
```

| Module in the brief | Where it is |
|---|---|
| `game_state`, `round_manager`, `hatch`, `powerups`, `locker`, `emotes`, `wind`, `perk`, `overtime_item` | `crates/hatch-rules/src/`, one file each |
| `net` | `crates/hatch-net/` for the connection, `crates/hatch-sync/` for rollback, `web/src/room.ts` for the room |
| the CPU, which the brief doesn't have | `crates/hatch-cpu/` |
| `ui`, `audio` | `web/src/menu.ts`, `web/src/hud.ts`, `web/src/audio.ts`, `web/src/noise.ts` |
| the picture and the camera | `web/src/stage.ts`, `web/src/world.ts`, and the camera in `crates/hatch-rules`, which knows the walls |
| the config dict | `config.toml` |

[docs/TAILZAP.md](docs/TAILZAP.md) says what is copied from tailzap and how.

## 7. Names that Blender and the game share

The orchestrator changes this section first, and the others follow.

One unit is one metre. In Blender, people look towards −Y. After the export, that is +Z in the game. Names have no dots, because three.js removes them.

| File | What is in it |
|---|---|
| `cabin.glb` | `cabin`; boxes `solid_1`, `solid_2` … for walls and furniture, never drawn; empties `lamp_1` (the one that burns, over the hatch), `fire`, `start_a`, `start_b`, `hatch_spot`, `locker_spot_1`, `locker_spot_2`, `shotgun_1` to `shotgun_4`, `creak_1` to `creak_4`; `bulbs`, `outside` (the night behind the cracks), `below`. `things` and `hanging` (the lamp itself) are in the same file. The second set of places in the picture, `TEXCOORD_1`, belongs to `light.webp`: light that comes back from the boards, moon and stove, baked by `blender/cabin.py` |
| `hatch.glb` | `frame`, and `lid` with its origin on the hinge. The game turns it from 0° to 110° |
| `sign.glb` | `sign`, the hidden one on the north wall |
| `locker.glb` | `box`, and `door` with its origin on the hinge. The game puts it in both places, built into the short walls |
| `items.glb` | `snowball`, `basketball`, `sweep`, `hatch_point`, `shotgun` |
| `moves.glb` | `rig` with all movements, without a body |
| `manolo.glb`, `naoto.glb`, `tariq.glb`, `teo.glb`, `amara.glb`, `elena.glb`, `priya.glb`, `ye.glb` | three meshes on the same skeleton: `head_1`, `torso_1` and `legs_1`, which is pants and shoes. The names are the `id` in `people.toml` |
| `faces/*.webp` | a portrait of each, 512 pixels, for the cards |

`blender/build.py` also writes the boxes into `crates/hatch-rules/cabin.toml`, so that rules and picture have the same walls.

**How the people look.** Realistic with a touch of cartoon:

- Real proportions, about seven and a half heads tall. Head, hands, nose, brows and eyes are a little larger than life.
- Faces with character. Age, tiredness and skin can be seen: folds, bags, stubble, freckles, scars.
- Worn clothes with folds, seams, thickness and dirt. One strong colour each, so that you know them in the dark from 8 metres away.
- Nobody may look like a person of another game or wear their clothes, and no page copies a page of another game. Pictures of other games stay out of this repository. Manolo comes closest to one of them, because he also works with computers. So he has no glasses, no tie and no office shirt.

**Sound files.** `sound/make.py` makes `web/sounds/*.mp3` from `sound/originals/`, 128 kbit/s.

| File | When | |
|---|---|---|
| `title.mp3` | the first page, and wherever someone waits for the other one or types a code | 32 s, loop |
| `practice.mp3` | choosing a person and perks for Practice with CPU or a quick match | 32 s, loop |
| `competition.mp3` | the same for Competition, also while the link is made | 32 s, loop |
| `end.mp3` | the results page | 32 s, loop |
| `rain.mp3` | during the match, outside of the shack. Quiet, because players listen for each other. No song plays then. Made by `sound/take.py` | 60 s, loop |
| `steps.mp3` | 16 single steps, one every half second | one per foot that comes down, never the same twice in a row. A run is the same steps, only closer together |

**Effects.** `sound/effects.py` makes all others from nothing, by formulas. Files have the name of the function that makes them.

| Files | When |
|---|---|
| `hatch_open` | 3 s, as long as the opening. Letting go stops it |
| `hatch_slam`, `hatch_spirit`, `jump_in`, `escaped` | it shuts, it stands open (loop, 12 s), someone jumps, someone is out |
| `locker_open`, `locker_close` | |
| `throw`, `snow_hit`, `ball_hit`, `ball_bounce`, `sweep`, `body_hit`, `shotgun`, `shotgun_bursts`, `shotgun_there` | items, the last one when the shotgun appears |
| `grab`, `grab_missed`, `score` | |
| `power_up`, `item_there` | picked up, and appeared on the floor |
| `heartbeat`, `round_begins`, `splash_won`, `splash_lost` | |
| `breath_calm`, `breath_fast`, `creak_1` to `creak_4`, `shack_1`, `shack_2`, `lamp_wild`, `wind` (loop, 8 s) | body and shack. Each creaky board has its own |
| `click`, `hover`, `back`, `chosen`, `no`, `rival_there`, `message`, `countdown` | the page |

The emote `Laugh` has no sound, as the user wished.

Each loop is one second longer on both sides than it says. The page plays any stretch with the length in the table, so it doesn't matter how much silence a browser adds in front of an MP3.

**The skeleton** has 32 bones: eight leaves, which are `ribs`, `jaw`, `eye_L`, `lid_L`, `brow_L` and the same with `_R`, and `root`, `hips`, `spine`, `chest`, `neck`, `head`, and on each side `shoulder`, `upper_arm`, `forearm`, `hand`, `fingers`, `pointer`, `thigh`, `shin`, `foot` with `_L` or `_R` behind.

| Movement | Seconds | Loops | What the game needs |
|---|---|---|---|
| `idle` | 8.0 | yes | breathes twice, blinks, and looks over both shoulders: the eyes first, then head, neck and a little of the chest |
| `walk` | one full step pair | yes | feet fit the speed in `config.toml` |
| `run` | one full step pair | yes | a light, marching run like soldiers at double time: even rhythm, knees up, elbows bent, about 3 steps per second. Not a sprint. They pant hard: open mouth, heaving ribs and shoulders |
| `open` | 3.0 | no | hands and lid move together. Played faster with RM |
| `jump_in` | 1.5 | no | 1 second belongs to the rules, the rest is the fall. Faster with NOWE or RM |
| `stomp` | 0.8 | no | the boot meets the lid at 0.30 and is down with it at 0.58 |
| `grab`, `grabbed` | 1.0 | no | fit together at a distance of 0.6 m, to which the rules bring both bodies. Hands close after 0.2 |
| `stun` | 1.0 | yes | |
| `throw` | 0.4 | no | upper body only. The ball leaves the hand after 0.15 |
| `emote_point`, `emote_laugh`, `emote_come`, `emote_angry` | 2 to 3 | no | the whole body moves |
| `emote_doze`, `emote_doze_on` | 1.5, then 4.0 | the second part | on two feet: the head sinks, shoulders and knees give way, now and then it starts up and sinks again. From across the room it must look like someone who really fell asleep |
| `emote_more` | 1.5 | no | only Smart Masochist, after a hit: chest out, both hands wave the rival closer. Funny, never suggestive |

All movements stay in place. The rules move the body. Everything is there twice: with `_wide` behind the name for heavy people (`fat` above 0.4 in `blender/body.py`), whose arms hang farther out. The movements only turn bones, and move only the hips, so that every person keeps their own face.

**Limits:** 62,000 triangles per person, hair included, 40,000 for cabin and furniture. Pictures up to 2,048 pixels for skin and clothes, WebP. 3.6 MB per person, 11 MB for what one match loads, with two people, and 34 MB for everything: a person is only loaded when somebody chooses them. No Draco and no meshopt compression. The first plan said 12,000 triangles, which was for soft clay and not for the look that the user wants.

**Size:** the skeleton is the same for all. The node `rig` around it is scaled, from 0.90 for Ye to 1.02 for Téo. So `walk` and `run` play faster by the same factor, and the feet stay where they stand.

**Skins, later.** Nothing of this is made now except the cuts and the place for the buttons, so that nobody has to rebuild eight people for it:

- **No cuts, but overlaps.** The neck of every head goes down below the collar, every torso has a chest below its neckline, and every pair of pants goes up below the hem. How much a bone pulls at a corner depends only on where the corner is (`blender/rig.py`), so all parts bend together, and any head fits any torso and any legs.
- **A new skin** is one file with one mesh, `manolo_head_2.glb`, and a higher number in `people.toml`. The movements, the other two parts and the rules don't change.
- **Three buttons** stand next to the person in the menu: `Head`, `Torso`, `Pants & shoes`. Each one goes to the next skin of its part. A button is only there when its part has more than one skin, so today there is none.
- **The other player** gets three small numbers together with the person. Someone who doesn't have a skin sees number 1.
- **The torso** keeps the strong colour of its person in every skin, because that is how players tell each other apart in the dark.

### The logo

A rusty hatch hangs askew in its frame. Behind it stand the words, in white paint that time has eaten: chipped, bent, with holes. The wheel of the hatch is a clock, and it is three. Light and three Z come out of the gap. The hatch in the cabin looks the same.

`brand/make.py` makes all of it in Blender, letters included, so there is no font behind it and nobody else's rights: `blender --background --python brand/make.py`.

| File | For |
|---|---|
| `brand/logo.webp` | the first page and the end of a clip. 1200 pixels, for dark ground only. `brand/logo.png` is twice as large |
| `brand/card.png` | the README, and the picture that a shared link shows |
| `brand/icon.png` | the app |
| `brand/icon-small.svg` | 48 pixels and less |
| `brand/words.svg`, `brand/words-dark.svg` | only the words, for small places on dark and on light ground |

**Colours:** night `#15100c`, white `#f1ece2`, rust `#b4531f`, lamp `#ffc24b`, plank `#4a3021`. The whole page uses them. Clear blue and red stay free for the outline of Smart Masochist.

On the first page, the logo gets a little darker and brighter now and then, like the lamps in the cabin. Not for those who asked their device for less movement.

## 8. Two players, one truth

- Both computers run the whole game. Each tick, they send each other their keys and the direction they look in, together with the last few ticks in case a packet got lost.
- If the other one's keys are late, the game guesses that they still press the same. If the guess was wrong, it goes back up to 8 ticks (133 ms) and computes again. So the rules must give exactly the same result every time.
- When a page closes, it says goodbye over the reliable channel, and the other one has won. Section 4 says what happens without a goodbye. For that, the server learns one more question: who is still here?
- **Escapes and points are shown only when both players' keys up to that tick have arrived.** So a grab in the last tick counts on both screens, and nobody sees an escape that is taken back.
- Before a match, both sides compare a fingerprint of rules, numbers and walls. If they differ, the page asks for a reload, and the app for its new version.
- Once per second they compare a fingerprint of the game itself. If it differs, the match stops and says so.
- The first number for chance is made from one number of each player. Both first send a fingerprint of theirs, so nobody can choose a lucky one. The perks are swapped in the same way.
- The clock of the game runs in a worker. Browsers slow down hidden tabs, and someone who only pretends to be away must not freeze the match.

## 9. What was tested, and how

| What | How | Result |
|---|---|---|
| Rules | `cargo test`: every number of section 5, 10,000 walks along the walls, 100,000 draws for every chance | all pass |
| Two computers, one match | whole matches in Rust over lines with 8 to 135 ms and up to 25% loss, and with a hole of 30 seconds | the same match on both sides. At 135 ms it waits in 0.4% of the time |
| Two people | `cd tests && npm test`: 12 tests of the room and 25 of matches, in two browser windows with made-up cameras | all pass. In 150 meetings, nobody was left waiting |
| Android app | the job `phone` on GitHub: Android 17 against a browser | a link from another app, a match sideways, the back key, voice, a clip in the gallery |
| Pictures | every page at 1920 × 1080, 844 × 390 and 390 × 844, and every effect | looked at |

**Not tested:** two real homes, a real phone, how fast it runs on a real graphics card, Safari, a match of hours, and what the sounds are like to human ears.

**The user tries it like this:** `Practice`, level 5, `Start`. The left button does what is possible right now, the right one stomps or throws. Then `Quick match`, send the link to someone, and play a whole match with voice.

## 10. Small things that will bite

- `Ctrl` is never a key of the game. `Ctrl` and `W` together close the tab, and outside of full screen no page can prevent that.
- Only the left `Shift` is a key of the game. On Windows, holding the right one for 8 seconds opens a window, and while both are held, letting go of one is not reported. Five quick taps open a window too.
- Keys are read by their place (`code`), not by their letter (`key`). With `Shift` held down, `w` becomes `W`.
- `Esc` gives the mouse back. That is the browser's rule, so it also opens our menu.
- Browsers play no sound before the first click.
- Not every browser can record MP4. Ask `MediaRecorder.isTypeSupported` and take WebM otherwise. Recording runs in real time, so a clip of 15 seconds takes 15 seconds to save.
- A replay needs no video of the match: the game keeps the state 15 seconds before each moment, and the keys from there on.
- A page can ask "Leave?" when someone closes it (`beforeunload`), but it can't choose the words, and phones often skip the question. The goodbye is sent on `pagehide`. That is why the room says before the match that closing loses.
- Tailzap's lab with two separate networks needs Linux and root. On Windows, it runs in WSL or in GitHub's checks. The same goes for `android/build.sh`: GitHub builds the APK in the job `app`.
- Blender's own wood and noise materials don't survive the export. They have to be baked into pictures by script, or replaced by colours on the corners.
- To get several movements into one GLB file, put each one on its own NLA track and export with `export_animation_mode="NLA_TRACKS"`. Tried on 24 December with Blender 5.2.6 and 5.3.1.
- In Blender 5.2, scripts call the preview renderer `BLENDER_EEVEE`. Older examples say `BLENDER_EEVEE_NEXT`.
- Without a window, Blender also comes as a Python package: `pip install bpy==5.2.6`, with Python 3.13. Skeleton, movements, GLB export and a rendered picture work there too. Draco and meshopt are missing in it.
- `blender-mcp` on PyPI is another project, not the official server.
- Phones accept an update of the app only if it is signed with the same key as before.
- Some people get sick from blur and swaying pictures. For those who asked their device for less movement, the dizzy screen darkens at the edges and doesn't sway.

## 11. Limits to state openly

- Without a TURN server, about 1 in 5 pairs can't connect directly. As in tailzap, the settings have a place for one.
- The game runs on the players' own computers, so someone who changes the page can cheat. That includes looking up the rival's perks once the match has started, because both computers need them for the rules. It is a game for people who know each other.
- Each player can see the other's IP address, as in any direct connection.
- On a phone, Android can stop the page a while after someone leaves the app. After 60 seconds, that is the same as closing it: a long phone call can lose the match.
- The app needs Android 10 and an up-to-date Android System WebView, version 141 or newer.
- Not tested in Safari until someone has done it.
- Tailzap's longest tested call was 31 minutes. A match of hours is new ground.
- Someone who is losing can block the direct connection and stay online. Then the match has no winner. No referee sees who did it.
- The CPU gets better at timing than at people. Someone who plays it for hours will find its habits.

## 12. Ideas, not decided

Nothing here is part of the game until the user says yes to it. Then it moves to section 3.

| | Idea | Why it fits |
|---|---|---|
| 2 | **RM pays off:** the first locker after the fourth stack is never empty | Something to look forward to after half an hour of empty lockers |
| 3 | **Statistics of nerves:** longest stare, fakes, fakes that paid, longest doze, time away from the hatch | They tell the story of a match of hours |
| 4 | **Challenge card:** a picture with "Manolo stared at the hatch for 47 minutes. Your turn." and a link to a room | Every match can bring the next player |
| 5 | **Voices from the body:** you hear the other one speak from where they stand | They can whisper right behind you. Good for clips |
| 6 | **Streamer mode:** hides the own perks and the link of the room, and sends everything through a relay, so that nobody sees the IP address | Without it, streamers can't play with strangers. The relay is a TURN server and may cost money |

**For later, noted by the user on 26 December:** what each of the eight does when one chooses them (until then, nothing), and better movements for the grab, together with the new models.

For the README and the first page, there is a line that the user has not commented on: "The game where a toilet break can cost you the match."

**The user said no to these,** so don't suggest them again: standing still longer after falling for a fake, lamps that go out, an outline that lies, a false creak for PMDE, a pause, going on after a closed page, best of five.

## 13. Later, if the pilot works

The game in the browser and the Android app are a pilot. The user looks at whether people play it, and only then decides about this. **Nothing of it is built before that.**

- **Steam:** the same page in a desktop wrapper with the same connection between the players, so that people on Steam can still play against browsers and phones. Costs $100 once. Using Steam's own friends and invites needs an extra permission beside the AGPL, which the user can give as the author. A relay for players who can't connect directly becomes more important.
- **Accounts:** logins and a database for names, statistics and skins. Until then, the game keeps nothing about anybody on a server.

## 14. What comes next

Asked for on 26 December, in this order. "We" is whoever builds, "user" is only the user.

| | Step | Who | Why, or what is missing |
|---|---|---|---|
| 1 | Deploy the branch `online` to Cloudflare | done | On 26 December, the first time by hand. Since then Cloudflare takes every push to `online` by itself |
| 2 | First real match: two homes, voice and video on | user and a friend | Only tested between two browser windows |
| 3 | `waithard.com` on Cloudflare | done | Bought at Namecheap for a year, without automatic renewal. Name servers, https, www and the route to the game are set up. Looked at in Chrome |
| 4 | Android app for the final address, with a lasting key | in review | Google Play has 0.2.2 since 27 December. It carries its own copy of the game, and only two with the same rules can play. Since 28 December, the website and `android/waithard.apk` are 0.3.1. As soon as Google says yes, it goes there too, with the button to Google Play on the website |
| 5 | Real devices: a phone, Safari, a slow laptop, a match of an hour | user, we repair | Never tried. |
| 6 | Way to send feedback, and a page about privacy | done | `web/privacy.html` |
| 7 | How strangers meet | user decides | A match needs a link to somebody. First a Discord server, later maybe a button "Play with anyone" |
| 8 | Free beta with 10 to 20 people | user invites, we repair | Friends and students first. Then r/playmygame and the playtesting board of itch.io |
| 9 | Balance after what they say | we | Section 3 has the list |
| 10 | Search engines: description, picture for shared links, `robots.txt`, `sitemap.xml`, a page of text about the game in English and Spanish | done, online since 28 December | `web/guide.mjs`: guide in four languages, `sitemap.xml`, `robots.txt`, picture for shared links. Google Search Console and Bing know the domain, by DNS records at Cloudflare. After going online: hand in the sitemap at both |
| 11 | Google Search Console and Bing Webmaster Tools | user | They ask the owner of the domain |
| 12 | Launch: clip of 15 seconds, posts, itch.io page | user, we prepare | After the beta |
| 13 | New models (V2) | done | An entrance for each of the eight is still an idea |
| 14 | Relay for the pairs that can't connect directly | done for now | The user tried ExpressTURN, and the settings recommend it. `[game] relay` has the link, where a referral can go in later |
| 15 | Steam and accounts | user decides | Section 13, only if the pilot works |
