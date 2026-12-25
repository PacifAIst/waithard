# Wait Hard: build plan

**Status, 24 December 2026: plan and logo are done. The game is built in a chat on the web and saved on GitHub. No question is open. Now: milestone 1a. The user wanted all eight people without a stop after Manolo.**

Two players share a small, dim cabin with a hatch in the floor. Whoever jumps in wins the round. Whoever catches the other one trying gets half a point. Competition is best of three and may last for hours, a quick match lasts about 10 minutes, and whoever has nobody to play with can practise against the CPU. Before a match, each player secretly spends 4 points on perks.

[docs/BRIEF.md](docs/BRIEF.md) is what the user asked for, word for word, with the answers that came later. This file says how we build it, and what counts where the brief leaves something open.

| Milestone | State |
|---|---|
| 0 Ground check | Rust is there. Tailzap comes with milestone 3b, which needs it first |
| 1a Eight people | done, the user is happy on 25 December |
| 1b Cabin | made, waits for the user to try it |
| 2 Hatch | open |
| 3a Match | open |
| 3b Room for two | open |
| 3c CPU, first steps | open |
| 4a Balls | open |
| 4b Sweep, hatch points, touch | open |
| 4c Android app | open |
| 5a Lockers, emotes | open |
| 5b Choosing a person | open |
| 6a Wind and shotgun | open |
| 6b Perk draft, TAIT, STML, ET | open |
| 6c RM, PMDE, NOWE | open |
| 6d Smart Masochist, PESST | open |
| 6e Quick match | open |
| 7a Chat and voice | open |
| 7b Sound | all files are there, they play as each part of the game gets built |
| 7c Mini skills | open |
| 7d CPU, everything | open |
| 7e Clips | open |
| 7f Polish, stats | open |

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
| Fairness | Both computers run the same rules and swap only key presses (rollback, with the library GGRS). Nobody is the host, so nobody has an advantage |
| Android | Tailzap's app, changed for a game: a window around the same page, with all files inside. An APK to install by hand, not from a store |
| One computer | `/?local` splits the screen for two players at one keyboard. It is for testing, from milestone 2 on |
| Voice | Tailzap's, real. Off until someone taps the microphone. The game works without one |
| Look | Realistic with a touch of cartoon, see "How the people look" in section 7. Everything is made by our own scripts from simple shapes: no models, photos or scans from elsewhere |
| Sounds | Four songs, rain and steps are recordings that the user gave us. All other effects are made by our own script. See "Sound files" in section 7. All of it comes with the page and is played on each computer by itself: nothing of it goes through the connection between the players |
| Numbers | All in `config.toml`. That includes prices, stacks and strengths of the perks, and the texts on their cards are filled in from there |
| People | Names, bios and skills in `people.toml`. The cards and the Blender scripts read them from there |
| Donate button | On the first page, on the results page and in the README, as in tailzap |
| Online | Cloudflare's free plan, with a Worker of its own |
| Licence | AGPL-3.0-only, because we use tailzap's code |
| Name | **Wait Hard**, in two words. It stands in `[game]` in `config.toml` and nowhere else in the code. The folder keeps its plain name, `hatch-game` |
| Logo | In `brand/`, see section 7 |
| Address | waithard.com, not bought yet. Until then, the free one of Cloudflare. The Android app has the address and its package name, `io.github.pacifaist.waithard`, built in, and both can't change later without making it another app. So the domain has to be there before the first signed APK, in milestone 7f |
| Originality | Only the idea comes from Dead by Daylight. No names, sounds, symbols or looks from it |

## 3. What the user has decided

All on 24 December 2026.

| | Question | Answer | So we build |
|---|---|---|---|
| 1 | Where does the game run? | "online browser but also android app like in tailzap" | Both. The app is milestone 4c |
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
| 17 | Can TAIT cancel the 1 second jump at an open hatch, and does RM speed it up? | "yes to both" | Both. The 2 second jump after opening it yourself can't be cancelled and isn't faster |
| 18 | Is sudden death on from the start? | "Ok but sudden death can be unmarked in room waiting too" | In Competition it is ticked. Whoever made the room can untick it in the waiting room. Both see it, and a change takes back both `Ready` |
| 19 | How many rounds, and when does NOWE switch on? | "strictly 3 rounds, 5 would be too much", "goes in 3rd round only, and not in 1st" | Best of three. A match ends 2–0 or 2–1. NOWE is on for the whole of round 3, whatever the points, and round 3 only comes after 1–1 |
| 20 | What does Smart Masochist silence? | "not noisy only for them, u can hear ur rival's, unless he got the perk too but both don't nullify" | Only the hatch of its owner is silent for the other one. The owner hears everything. If both have it, both are silent |
| 21 | Does a good fake pay? | "it should give low real score, adjust the price" | 0.05 points when the rival grabs at air because you let go with TAIT. TAIT costs 2 instead of 1 |
| 22 | A fifth emote? | "2 on 5th emote" | Doze off: the body slumps as if its player had fallen asleep |
| 23 | Can the lamps fail? | "you can do blinking, but still visible ok" | They flicker now and then. You always see where everyone is |
| 24 | How do steps sound? | "footsteps must sound natural always with variations" | No two steps sound the same. Sections 2 and 9 |
| 25 | What happens when Smart Masochist is hit? | "he does a new emote like he wants more and hatch speed opening goes a tiny 0.1% or so up" | A movement of its own, `emote_more`, and 0.1% faster opening for each hit |
| 26 | Pause, or going on after a closed page? | "No pauses, if A closes, loses the match and B wins" | Whoever closes the page loses the whole match. This changes section 4 of the brief only for closing the page. Doing nothing still never loses |
| 27 | Which of the new ideas go in? | "Yes to these 4 ideas but for 4 say 'Did a pretty good job at least'" | Creaky boards, breathing, a heartbeat at the start of round 3, and the title "Did a pretty good job at least" for whoever dozes off and then escapes within 10 seconds. Section 4 has the details |
| 28 | What should STML cost? | "Yes to all" | 2 points, and stuns no longer interrupt its owner at the hatch. Now every perk costs 2 or 4: two small ones or one big one |
| 29 | Who hears the hatch open by itself with Smart Masochist? | "Yes to all" | Its owner does, the rival doesn't |
| 30 | Who are the people? | Eight names, looks and bios instead of the four people of the brief | [people.toml](people.toml), four men and four women |
| 31 | Do the people differ? | "Each has a mini skill", "not strong like a perk" | One small skill each, section 5, "Mini skills". The user asked us to suggest them, so show them once more in the report of milestone 5b |
| 32 | What is the game called? | "last one awake (loa) lastoneawake.com is free for the future" | Replaced by 35 |
| 33 | Which ideas for more players go in? | "1,2,3" | Clips, a quick match and a computer rival. Section 4 and "The CPU" in section 5 |
| 34 | How does someone play alone? | "add a 'practice with cpu' mode and a bar of difficulty" | A mode of its own on the first page, with a bar from 1 to 10 |
| 35 | What is the game called? | "We can't, is not unique", and then "Ok proceed, waithard!!" | Wait Hard. A web search on 24 December found no game with that name. Trademarks were not checked. The button for another match says `Wait harder` |
| 36 | Can the people wear other things later? | "leave open the design for future possible skins for each player in 3 areas as buttons: head, torso and pants/shoes" | Every body is made of three parts that can be swapped, and the menu has a place for three buttons. Section 7, "Skins, later". No skins are made now, and how someone gets one isn't decided |
| 37 | How should it look? | "Must have great logo etc", "a rusty hatch door in semi perfect diagonal, and behind it the text in White", "no Illuminati eye perhaps a clock and ZZZZ" | The logo in `brand/`. The user has seen it and can change it. All pages use its colours |
| 38 | What comes first? | "tomorrow we work on the x8 3d models with blender in vs code" | The eight people are milestone 1a, before the cabin. Rust and tailzap come after them |
| 39 | Where is it built? | "maybe you can perform good without agents in vs code so we do it via u web only?", "Ok save MD, proceed from here normally, make sure nothing is lost so push to GitHub when necessary" | In the chat on the web. No installation. Every step that works is saved in `PacifAIst/waithard`. The way over VS Code is in [docs/LOCAL.md](docs/LOCAL.md) |
| 40 | How do the people look? | "realistic semi cartoon like in DBD dimensions and proportions but avoiding any copyright issues" | Section 7, "How the people look". This replaces the soft clay |
| 41 | Do they all look the same? | "All faces are kinda a clone", "keep only Manolo face with cheeks fixed and the Chinese woman", "make like one thirds fat, one obesse", "make them thick rather than curvy", "men got boobs, make sure no boobs (critical)" | Every head has its own shape. Haruto and Amara are fat, Priya is slim and womanly with long waves, a knotted field shirt and a short skirt ("make her most cute and feminine"), Tariq is thin, Téo is strong, Ye is small, and Elena is the smallest, with an ordinary healthy body. Heavy bodies are barrels without a waist. A man's chest is one flat board, and so is everybody's seat |
| 42 | What do the fights leave behind? | "All their clothing must look like considerably dirty of dust and if u allow a bit of blood", "broken and used cuz they are fighting in a loop", "Half got a more scary expression" | Mud, dust, tears, ragged edges and some dried blood on everybody. Haruto, Tariq and Elena look frightening. Blood raises the age rating in the stores |
| 43 | Which music, and where? | "one is for the splash screen in title, other when click in title screen cpu practice or quick match, other for competitive", "the waiting page or insert code is title page too. Then end of match audio" | "Sound files" in section 7 |
| 44 | Rain and steps? | "gameplay + footsteps + running (same footsteps 100% faster)" | Rain during the match, recorded steps instead of the synthesizer. Credits for both sites are in the README |
| 45 | The other sounds? | "very important metallic hatch opening, closing with a slam, spiritual sound while it is open", "ouch sounds for females and males all different", "we skip laughing emote" | 59 effects of our own, "Effects" in section 7 |
| 46 | How does the menu go? | "Menu must follow the logic of sounds I said title, click mode and 2 other types of sounds, also return button to title" | Title, then a mode, then who you are, then the shack or the page that waits. "Menu" in section 4 |
| 47 | How dark? | "Light is too strong, consider if only 1 on the hatch suffices to keep the" horror "game ambience" | One lamp, over the hatch. The rest is moon in the cracks and the glow of the stove |
| 48 | Easter eggs? | "a poster of PacifAIst.com logo", "point at the locker 4 times in under 14 seconds it blinks a lot the light", "click 8 times the logo", "In the winner screen drag something you decide and get a filter button that makes all in black and white" | Four, see "Hidden things" in section 4 |

**No question is open.**

**To balance by playing.** The numbers are computed or guessed, not felt. Bring each one up in the report of the milestone named here.

| Milestone | What to watch | First thing to try |
|---|---|---|
| 2 | The hatch opens by itself 2 or 3 times per minute. Over hours, is that tension or tiring? | `hatch.opens_after` 30 to 90 |
| 5a | The trip to the locker takes 3.5 seconds and an escape from a shut hatch 5. Whoever leaves is back 1.5 seconds early. The danger is that the hatch opens by itself meanwhile, about 1 trip in 9 | `locker.opening` 2 seconds: the trip takes 4.5 |
| 5a | Floor and lockers together give one item in about 5 minutes. RM needs about half an hour for 4 stacks, if one player opens every locker that shines | `locker.shines_every` |
| 6b | A fake that works pays 0.05, and one that is caught costs 0.5. So it is worth it if fewer than 1 in 11 are caught. 20 good fakes win a round | `perks.tait.pays` 3 |
| 6b | At a shut hatch, a patient rival doesn't have to fall for a fake: they stand close and wait for the 2 second jump, which can't be cancelled. So fakes work at an open hatch, from far away, or on someone impatient | Ask the user whether TAIT may also cancel the first half second of that jump |
| 7c | Mini skills should be noticed, but never decide a match | The numbers in `[skills]` |
| 6c | NOWE sleeps in every match that ends 2–0, which is half of them between equal players. In round 3, its short jump can hardly be stopped | `perks.nowe.jump_times` 0.6 |
| 6d | PESST gives half a round for 30 minutes at the hatch, where `E` and the grab still work. The rival isn't told | `perks.pesst.still_for` 45 minutes |
| 6d | 0.1% of 3 seconds is 3 milliseconds. The game counts in steps of 17, so it takes 6 hits to gain the first one. It is a joke, not an advantage | `perks.smart_masochist.faster_per_hit` 1%: after 10 hits, 2.7 seconds |

**PMDE:** the user asked us to speak up if we read it differently. We don't. A rival who lets go of their own opening with TAIT gives nobody a stack.

## 4. What the brief leaves open

Something has to happen in these cases, and the brief doesn't say what. These are our choices, and the user can change any of them.

**These four come close to new rules.** The user has seen them and has not said yes or no. Show them once more in the report of milestone 1b, because milestone 2 needs them:

- **After a grab,** the hatch falls shut, both stand still for 1 second, then both are free.
- **A missed grab** costs 0.6 seconds, so that nobody can hammer the key.
- **The sweep** catches everyone, also the one who laid it, from 1 second after that. Both players see it.
- **Once started at the hatch,** you can't stop by yourself, except with TAIT.

**The same goes for these five, about the perks.** Show them in the report of milestone 6a:

- **The draft is there in all four modes.** In Practice, the card of NOWE says that there is no round 3, and the card of PESST that the clock has to be longer than 30 minutes.
- **Rival picks stay hidden for the whole match,** not only during the draft. Some give themselves away: the outline of Smart Masochist, or STML and ET when they cancel each other.
- **PESST is silent for the rival.** Their screen shows no message and leaves the 0.5 points out of the score until the round ends. If the 0.5 points win the round, it ends at once, for both.
- **PESST and the shotgun:** the 0.5 points don't count as "scoring a point". Otherwise PESST would secretly keep the shotgun away.
- **Opening a menu** starts the PESST timer again from zero, because the 30 minutes have to be continuous. The chat and the emotes are not menus.

**The rest:**

- **Keys:** `W A S D` walk, left `Shift` held down runs, mouse looks around, `E` hatch and locker, left mouse button or `F` grab, `Space` throw, fire or lay down, hold `Q` for the emotes, `Enter` chat, `M` microphone.
- **Phone:** held sideways. The left thumb walks, and a wide push runs. The right side turns the camera, a tap throws. Buttons for hatch, grab and emotes.
- **Before a match:** each player chooses a person and a nickname, and then enters the room. There they choose their perks, wait, chat and talk. The match starts when both have pressed `Ready`. Until then, everyone can take `Ready` back and change their picks.
- **The same person twice** is allowed. The second one wears another colour.
- **Skins** only change how someone looks: never the size for hits, the reach, the skill or how well they can be seen in the dark.
- **Mini skills are no secret:** you see who your rival is, so you know their skill. They work in all modes.
- **Four modes:** `Practice`, `Practice with CPU`, `Quick match` and `Competition`, all with the same hatch, movements, effects and points.
- **Quick match:** best of three, with wind and shotgun like Competition. Items, lockers, wind, shotgun and PESST come 10 times faster. A round lasts 4 minutes at most, then the player with more points has won it. At a tie, it goes on until the next point. So a match takes about 12 minutes at most, unless a round is tied.
- **Clips:** the results page lists the moments of the match: escapes, grabs, and fakes that paid. Choose one, and the game plays the last 15 seconds before it again, from a camera that shows both. `Save clip` turns that into an upright video with the name of the game at the end. Only after the match, because the replay shows what was hidden. Voices and chat are never in it, and the rival appears with the name of their person, not with their nickname.
- **Winning a round:** reaching 1.0 with any mix ends the round at once, in all modes. A clock only decides a round that nobody has finished.
- **Wait harder,** the button for another match, is on the results page of all modes. It leads back to the perk draft, because picks last for one match. A tie in Practice that is played again is still the same match with the same perks, but the points of the tied round are dropped.
- **Hatch points are very rare:** without PMDE, one comes about every 12 hours. With 4 stacks of PMDE, about every 18 minutes.
- **At the hatch:** only one player can use it at a time. If both press in the same tick, the nearer one gets it, and if both are equally near, chance decides.
- **The hatch by itself:** opens after 12 to 30 seconds. It waits while someone is using it.
- **Items:** they come to a free spot by chance, at least 3 m from both players and 1 m from the hatch. If there is no such spot, to the one that is farthest from both. They stay until someone takes them, except hatch points. Hatch points count at once and don't use the slot. In a new round, hands are empty.
- **Lockers:** one opens only while it shines, and chance decides which of the two shines next. Never both at once. Each player may open either one. Your own is behind you when you look at the hatch, so its shine flickers over the floor and walls as far as the hatch. If it isn't empty, it holds one of the four items, with the same chances as on the floor.
- **Effects:** the same effect again starts its time anew. Of two slowdowns, the stronger one counts, and it slows walking and running alike.
- **Wind:** motionless means not walking and not using the hatch or locker. Looking around, emotes and chat don't protect you. It pushes both in the same direction.
- **Shotgun:** comes when nobody has scored since the match began, and again every 5 to 10 minutes while that is so. It takes the one slot like any item, has one shot, and flies like a ball. Whether it explodes is decided when it is fired.
- **Closing the page** loses the whole match, also a reload, `Leave`, and the back button of the phone after a warning. The other one wins at once. Before the match, the room says so.
- **Lost connection:** nobody can tell a dead battery from a bad network at once, so the match waits for 60 seconds. Then both pages report to the server. If only one does, it has won. If both do, nobody has closed anything, and the match ends without a winner.
- **Doing nothing** never loses, however long it lasts.
- **A fake pays** when the rival presses grab within 0.5 seconds after you let go, from where they would have caught you. Once per fake. The fake looks and sounds exactly like a real opening. Its points count like all others, also for the shotgun.
- **Dozing off** goes on until its player presses a key of the game. Looking around and the chat don't end it. The wind takes it for what it is: motionless.
- **A hit,** for Smart Masochist, is whatever the rival does: snowball, basketball, sweep, shotgun or a grab. `emote_more` begins when the body is free again, and walking ends it. During an opening or a jump, it is left out, but the hit still counts. Both players see it.
- **Creaky boards:** two on the straight way from the hatch to each locker, always the same four. They look a little more worn than the others. A foot on one is heard in the whole shack, for both players. Walking around one costs less than a tenth of a second at a run. Steps next to it still sound as always.
- **Breathing** is heard when the other one is within 1.5 m and behind you, not when you can see them. Otherwise it would go on for hours while both stand at the hatch. For 5 seconds after a run, it is faster.
- **The heartbeat** lasts 6 seconds, gets quieter, and is the same for both. It comes with or without NOWE, so it gives nothing away. The hatch can't open by itself in that time.
- **The title** "Did a pretty good job at least" stands next to the name on the results page. It counts from the moment the player wakes up, in any round, won or lost match. It gives no points.
- **Menu:** the title page has `Practice with CPU`, `Quick match`, `Competition` and `I have a code`. A mode leads to its page, where you choose who you are, and from there into the shack (practice) or to the page that waits for the rival, with link and code. `Return to title` is on every page and in the shack. Songs: `title` on the title page, on every waiting page and where a code is typed, `practice` for Practice and Quick match, `competition` for Competition, `end` with the results.
- **Hidden things:** they change nothing in the game. 1. A small, rusty enamel sign of PacifAIst.com on the north wall, beside the window. 2. Four times `Point` at a locker in less than 14 seconds: the lamp goes wild for 4 seconds, for both players, at most 2.5 times per second, because faster flashes can make people ill. 3. Eight clicks on the logo: "Go click yourself! :) Made in Jaén, Spain". 4. On the results page, drag the big Z of the logo onto the clock: a button `Old film` appears and turns everything black and white until it is clicked again. It is one filter of the browser over the finished picture (`filter: grayscale(1)`), costs next to nothing, and is remembered on this device. **It is built with the results page, in milestone 3a.**
- **Lamps** get up to a third darker for a moment, never more, at most 3 times per second, and at the same time for both players. The shine of a locker is colder and brighter, so nobody mixes them up. For those who asked their device for less movement, the lamps don't flicker.
- **More movements** than the brief lists: throwing, being grabbed, dozing off, and wanting more.

## 5. The rules, exactly

**Time** is counted in ticks, 60 per second. **Points** are counted in hundredths: an escape is 100, a grab 50, a hatch point 10, a fake that pays 5, PESST 50. The screen shows two decimals. Decimal numbers would not do inside: ten times 0.1 is 0.9999999999999999 on a computer.

**In every tick, in this order:**

1. Read the keys of both players.
2. Stuns, slowdowns, other effects and the rest time of TAIT run down. The PESST timer goes on or starts again.
3. Bodies move: steps, then wind.
4. Balls fly and hit. Sweeps go off. A stun interrupts whoever is at the hatch without STML, and gives a stack of PMDE. Hits are counted for Smart Masochist.
5. Items are picked up. A locker opens, and an empty one gives a stack of RM. Emotes start and stop.
6. Grabs, the stacks of PMDE, and the points for a fake that the grab fell for.
7. The hatch: letting go with TAIT, opening, jumping, escaping.
8. Chance: the hatch by itself, new items with PMDE, the shine of the lockers, wind, shotgun.
9. Points, also from PESST, and the end of the round.

Grabs and stuns come before escapes. That is why both still count in the very last tick. They also come before TAIT: whoever lets go in the same tick is caught.

**The hatch:**

| State | `E` within 1 m | What ends it |
|---|---|---|
| Shut | starts the opening | after 12 to 30 seconds, it opens by itself |
| Open by itself | starts the short jump, 1 second | after 3 to 8 seconds, it falls shut |
| Someone opens it, 3 seconds | with TAIT: letting go of `E` cancels | the long jump follows without a pause, 2 seconds |
| Someone jumps | nothing. With TAIT, letting go cancels the short jump | the last tick: escape, 100 hundredths |

A grab in the last two states gives the grabber 50 hundredths and shuts the hatch.

**Leaving the hatch should be a real decision.** Section 3 says how far that is true with the numbers of today. From the edge of the hatch, running to a locker, opening it and running back into reach takes 3.5 seconds. An escape takes 5 seconds from a shut hatch and 1 second from an open one. At a walk, the trip takes 4.8 seconds, after a hit with the basketball 4.4, and with ET 5.05: just too long. A rival with 4 stacks of RM escapes from a shut hatch in 4.3 seconds. With NOWE, the short jump takes 0.5 seconds. Seeing it and running around the hatch takes about as long, so in round 3 the rival has to stay very close. That is what the 4 points buy. Look at both when tuning. Whoever changes one of these numbers checks the others too.

**A new round** clears sweeps, items and effects, but nothing that belongs to a perk, shuts the hatch, starts all waiting times anew and puts both players at the same distance from the hatch.

**The end:** Practice ends with its one round. All other modes end when someone has won 2, so after round 2 at 2–0 and after round 3 at 2–1. There is never a round 4.

**Chance** comes from one generator inside the state. Both computers draw the same numbers in the same order.

### Perks

Each player has 4 points for these 8 perks before the match. No perk can be taken twice, and taking none is allowed. Picks are fixed when the match starts. Stacks, rest times, hits, the PESST timer and whether it was claimed last through all rounds, and end with the match.

| Perk | Price | What it does |
|---|---|---|
| **TAIT** Think About It Twice | 2 | Hold `E` to open. Letting go cancels at once, and the hatch is again as it was before. If the rival then grabs at air, you get 0.05 points. Then 8 seconds of rest, in which letting go does nothing. Never cancels the 2 second jump |
| **STML** Short-Term Memory Loss | 2 | What items do to you is half as strong: blur 2 s, basketball 12.5%, sweep 0.5 s, shotgun 10% and a stun of 0.5 s, explosion 12.5% and 1 s without a step. The slowdowns still last 4 seconds. A stun doesn't interrupt you at the hatch |
| **ET** Essential Tremor | 2 | What your items do to the rival is half as strong again: blur 6 s, basketball 37.5% for 4 s, sweep 1.5 s. Not the shotgun, and not on yourself |
| **PMDE** Purple Monkey Dishwasher | 2 | A stack each time the rival interrupts you at the hatch with a grab or a stun, during the opening or a jump. At most 4. When an item is due, every stack adds 10% that it is a hatch point, and 15% that this hatch point lies in a locker instead of on the floor |
| **RM** Resilience Matters | 2 | A stack for each empty locker you open. At most 4. Every stack makes you 8% faster at opening the hatch, and at the 1 second jump of an open one. The 2 second jump stays as it is |
| **NOWE** No One Waits Eternally | 4 | In round 3, your jumps take half the time: 0.5 instead of 1 second at an open hatch, and 1 instead of 2 after opening it yourself |
| **Smart Masochist** | 4 | The rival doesn't hear the hatch when you open it, nor when it opens by itself. You do. Each hit you take makes your opening 0.1% faster, and your body asks for more. In return, the rival sees an outline around you: blue while you press none of `W A S D`, red while you do. Steps, grabs and jumps sound as always |
| **PESST** Pushing Every Single Second Through | 4 | After 30 minutes without `W A S D`, 0.5 points, once per match |

**STML and ET cancel each other** between the two players: if one has STML and the other ET, neither of the two does anything for the whole match, not even against the shotgun. Someone may take both. Then each is checked against the other player's picks on its own.

**Details:**

- **Faster** means more speed, so 32% faster turns 3 seconds into 2.27, and 1 second into 0.76. NOWE halves the time itself.
- **TAIT** changes nothing for players who don't have it: a tap on `E` starts, and letting go does nothing. On a phone, it is holding the button.
- **STML at the hatch:** the opening or jump goes on through a stun. The sweep or the shot is still used up, and nobody gets a stack of PMDE. A grab interrupts as always.
- **PMDE** rolls before the normal draw, and only when an item is due anyway. If both players have it, their chances add up. The hatch point is for whoever gets it first. In a locker, it waits for the next time that this locker is opened, and is lost at the end of the round. That locker is then not empty.
- **PESST** goes on while you look around, use the hatch, grab, throw, or are pushed by the wind. On a phone, the left thumb must not touch the stick. Time between rounds and while the connection is lost doesn't count, and doesn't start it again.
- **Smart Masochist against Smart Masochist:** nothing cancels. Neither hears the other one's openings, and both see an outline.
- **The outline** is drawn from the body itself, in its own pass, and no darkness dims it. Furniture in front of the body hides it.

**The draft** shows 8 cards with prices, the points that are left, and what is too expensive in grey. STML and ET carry a fixed warning: "If your rival has the other one, both do nothing." It never depends on what the rival has chosen, because it would give that away. Of the rival, you only see whether they are ready.

**Hidden and fair:** with `Ready`, each side sends a fingerprint of its picks. Only when both are ready, the picks follow. Both sides check the fingerprint and the 4 points, and otherwise the match doesn't start.

**On the screen during the match,** only for their owner: the perks with their state (active, resting, cancelled out), the stacks of PMDE and RM as "3 of 4", the rest time of TAIT as a ring, a badge when NOWE is on, the current colour of the own outline, and the PESST timer with its progress, or "claimed".

### Mini skills

Each person has one, and it is always on. **No mini skill touches the times of the hatch, points or chances.** That is what perks are for.

| Person | Skill | What it does | Others |
|---|---|---|---|
| **Manolo Herrador** | Off and on again | moves again after 0.9 s when stunned or grabbed | 1.0 s |
| **Haruto Sato** | Rearview mirror | hears breathing behind him from 2.5 m | 1.5 m |
| **Tariq Al-Mansoor** | Still flying | camera 2.5 m behind and 1.8 m high | 2.2 and 1.6 m |
| **Mateo "Téo" Ferreira** | Never off beat | runs 3% faster: 0.07 s on a trip to the locker | |
| **Amara Osei** | Load-bearing | creaky boards are 1.25 times as loud as a normal step | 2.5 times |
| **Elena Novak** | One breath | is heard breathing only for 5 s after a run | always |
| **Priya Nair** | Trace evidence | sees a locker begin to shine 0.5 s earlier | |
| **Ye Park** | Steady hand | is ready again 0.5 s after a missed grab | 0.6 s |

- **Haruto against Elena:** he hears her only after a run, but then from 2.5 m.
- **Manolo with STML:** first half, then 10% off: 0.45 s.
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
| Waits for the 2 second jump instead of falling for a fake | 1 in 10 | 19 in 20 |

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
crates/hatch-net     getting together, staying together, rollback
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
| `net` | `crates/hatch-net/` |
| the CPU, which the brief doesn't have | `crates/hatch-cpu/` |
| `ui`, `audio` | `web/src/ui.ts`, `web/src/audio.ts` |
| the picture and the camera | `web/src/stage.ts`, `web/src/camera.ts` |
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
| `manolo.glb`, `haruto.glb`, `tariq.glb`, `teo.glb`, `amara.glb`, `elena.glb`, `priya.glb`, `ye.glb` | three meshes on the same skeleton: `head_1`, `torso_1` and `legs_1`, which is pants and shoes. The names are the `id` in `people.toml` |
| `faces/*.webp` | a portrait of each, 512 pixels, for the cards |

`blender/build.py` also writes the boxes into `crates/hatch-rules/cabin.toml`, so that rules and picture have the same walls.

**How the people look.** Realistic with a touch of cartoon:

- Real proportions, about seven and a half heads tall. Head, hands, nose, brows and eyes are a little larger than life.
- Faces with character. Age, tiredness and skin can be seen: folds, bags, stubble, freckles, scars.
- Worn clothes with folds, seams, thickness and dirt. One strong colour each, so that you know them in the dark from 8 metres away.
- Dead by Daylight is only a direction for proportions and mood. Nobody may look like one of its people or wear their clothes, and no page copies one of its pages. Its pictures stay out of this repository. Manolo comes closest to one of them, because he also works with computers. So he has no glasses, no tie and no office shirt.

**Sound files.** `sound/make.py` makes `web/sounds/*.mp3` from `sound/originals/`, 128 kbit/s.

| File | When | |
|---|---|---|
| `title.mp3` | the first page, and wherever someone waits for the other one or types a code | 32 s, loop |
| `practice.mp3` | choosing a person and perks for Practice with CPU or a quick match | 32 s, loop |
| `competition.mp3` | the same for Competition, also while the link is made | 32 s, loop |
| `end.mp3` | the results page | 32 s, loop |
| `rain.mp3` | during the match, outside of the shack. Quiet, because players listen for each other. No song plays then | 52 s, loop |
| `steps.mp3` | 16 single steps, one every half second | one per foot that comes down, never the same twice in a row. A run is the same steps, only closer together |

**Effects.** `sound/effects.py` makes all others from nothing, by formulas. Files have the name of the function that makes them.

| Files | When |
|---|---|
| `hatch_open` | 3 s, as long as the opening. Letting go stops it |
| `hatch_slam`, `hatch_spirit`, `jump_in`, `escaped` | it shuts, it stands open (loop, 12 s), someone jumps, someone is out |
| `locker_open`, `locker_close` | |
| `throw`, `snow_hit`, `ball_hit`, `ball_bounce`, `sweep`, `body_hit`, `shotgun`, `shotgun_bursts`, `shotgun_there` | items, the last one when the shotgun appears |
| `grab`, `grab_missed`, `score` | |
| `ouch_…_1`, `ouch_…_2` | two cries for each of the eight people, after every hit and grab |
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
| `jump_in` | 2.0 | no | played twice as fast for the short jump, and faster still with NOWE or RM. At the end, the body is below the floor |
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
- If the other one's keys are late, GGRS guesses them. If the guess was wrong, it goes back up to 8 ticks (133 ms) and computes again. So the rules must give exactly the same result every time.
- When a page closes, it says goodbye over the reliable channel, and the other one has won. Section 4 says what happens without a goodbye. For that, the server learns one more question: who is still here?
- **Escapes and points are shown only when both players' keys up to that tick have arrived.** So a grab in the last tick counts on both screens, and nobody sees an escape that is taken back.
- Before a match, both sides compare a fingerprint of rules, numbers and walls. If they differ, the page asks for a reload, and the app for its new version.
- Once per second they compare a fingerprint of the game itself. If it differs, the match stops and says so.
- The first number for chance is made from one number of each player. Both first send a fingerprint of theirs, so nobody can choose a lucky one. The perks are swapped in the same way.
- The clock of the game runs in a worker. Browsers slow down hidden tabs, and someone who only pretends to be away must not freeze the match.

## 9. Milestones

One at a time. After each one, the user tries it and says yes. `/?local` is the split screen: player 2 walks with the arrow keys, runs with `K`, and uses `O` for the hatch, `P` to grab and `L` to throw. The two cameras follow by themselves there. With `&fast`, the long waits last a second for every minute: items, lockers, wind, shotgun, PESST and the clock of Practice. The hatch, movements and effects keep their speed. `/?local` and `&fast` are for testing and don't exist in a room for two.

### 0. Ground check

**Build, part A:** Blender in the workspace, and the logo made with it. Done on 24 December. **Part B,** only before milestone 3b: Rust (done), and tailzap as a reference. The parts copied from it build and pass their own tests.

**Done when:** for part B, `cargo xtask build` and `cargo test` pass.

### 1a. Eight people

**Built on 24 and 25 December:** the five emotes of milestone 5a are already here, as the user wished on 25 December, and all eight people with skeleton, body in three parts, `idle`, `walk`, `run` and portrait, two plain test skins for each part of Manolo, and a private page to look at them. `check.py` passes for all eight. The test skins never go online.

**The user presses:** the private page that Claude sends. Choose a person and turn them with the mouse. Switch between `idle`, `walk` and `run`, between daylight and the light of the cabin, and between the test skins of `Head`, `Torso` and `Pants & shoes`. Then `All eight`, side by side.

**Done when:** `python blender/check.py` passes for all eight: the same skeleton with the same lengths, names and limits as in section 7, no holes, all normals outward. All 8 mixes of the test skins show no gap at neck and belt in any movement. The feet don't slide. All eight are made by our scripts alone. The user can tell all eight apart in the light of the cabin from 8 metres away, and finds everything in each of them that `looks` in `people.toml` says.

### 1b. Cabin

**Build:** cabin, lamps, dust, hatch and both lockers without a function, one of the eight people who walks and runs in it, the camera over the shoulder. A second one just stands there.

**The user presses:** `W A S D`, mouse, and the left `Shift` held down: a marching run that goes on as long as the key is held. Walk along all walls and into all corners, also backwards. Walk through the other person.

**Built on 25 December:** also the menu and all sounds, as the user wished. `crates/hatch-rules/tests/cabin.rs` walks 10,000 times and looks from 10,000 places. The speed on a real graphics card is not tested, because the workspace has none. The page shows it in the corner, and draws less sharply where it stays below 50 pictures per second.

**Done when:** in 10,000 random places and directions, the camera is never behind a wall. 10,000 random walks never leave the room. 60 pictures per second at 1080p on the user's computer.

### 2. Hatch

**Build:** the hatch with all its states, `open`, `jump_in`, `grab`, `grabbed`, points, the split screen. First sounds of steps and hatch, because from here on players listen for each other. In `/?local`, the left speaker plays what player 1 hears and the right one what player 2 hears.

**The user presses:** in `/?local`, player 1 goes to the hatch and presses `E`: 5 seconds, 1.0 points. Again, and player 2 comes and presses `P` meanwhile: 0.5 points, the hatch falls shut. Then wait until it opens by itself and press `E`: 1 second.

**Done when:** an escape takes exactly 300 or 60 ticks. A grab in the last tick counts, and one tick later it doesn't. This is tested for both jumps.

### 3a. Match

**Build:** the first page with the logo, the dropdown for the mode, Practice with its clock and its single round, Competition with best of three, the results page with `Wait harder`. Also the fourth hidden thing, `Old film`, on the results page.

**The user presses:** `/?local&fast`, `Practice`, `30 minutes`, which are 30 seconds there. Let it run out at 0 to 0: it is played again. Let it run out at 0.5 to 0: the results appear. `Wait harder`. Then `Competition`, until someone has 2 rounds.

**Done when:** Practice ends after one round with a winner. Competition ends at 2 rounds and never before, and has no clock. `Wait harder` starts from zero.

### 3b. Room for two

**Build:** making a room, its link and QR code, `Ready` for both, the connection with its fast channel, rollback.

**Ask the user first:** the first `npx wrangler deploy`, with their own Cloudflare account. A link from `localhost` only opens on the same computer, and browsers allow this connection to other devices only on https.

**The user presses:** `Create room`, choose a mode, copy the link, open it on another computer. Play one match. In a second match, close one of the two pages: the other one has won.

**Done when:** two browsers in two separate networks play a whole match with the same fingerprint every second, at a delay of 100 ms with 3% of the packets lost. A change from Wi-Fi to mobile data in mid-match works. A closed page, a killed browser and a pulled cable each give the win to the other one, the last two after 60 seconds, and never to both. An hour without a key loses nothing.

### 3c. CPU, first steps

**Build:** `Practice with CPU` with its bar from 1 to 10, rounds with a clock of 4 minutes, and a CPU that watches, walks, opens, jumps and grabs. It ignores everything that later milestones add, until milestone 7d.

**The user presses:** on the first page, `Practice with CPU`, bar at 1, `Start`. Play a match. Then with the bar at 10.

**Done when:** in 10,000 matches between neighbouring levels, the higher one wins between 55% and 75%, for all nine pairs. The CPU does exactly the same when hidden things in the state are changed. Its reaction is never faster than `[cpu]` in `config.toml` says. A match against it works with the network cable pulled.

### 4a. Balls

**Build:** new items with their arrival, picking them up, snowball and basketball with their effects.

**The user presses:** in `/?local&fast`, wait a few seconds for a ball, walk over it, turn towards the other player, `Space`. The snowball blurs the other half of the screen for 4 seconds. The basketball makes the other player slower for 4 seconds. Take a second item while you carry one: it takes the place of the first.

**Done when:** in 100,000 draws, each kind is within half a point of 60, 20, 14, 1 and 5 percent. Empty draws are in the log. A miss has no effect.

### 4b. Sweep, hatch points, touch

**Build:** both items, and the controls for phones.

**The user presses:** in `/?local&fast`, `Space` lays the sweep down. Walk into it: stuck for 1 second, then the sweep is gone. Lay one at the hatch while the other player opens it: the hatch falls shut. On a phone, open the link and tap to throw.

**Done when:** it goes off at 0.5 m and not before, also under someone who already stands there. A stun in any tick of the opening or a jump interrupts, without points. A new round starts without items and sweeps. Everything can be done by touch.

### 4c. Android app

**Build:** tailzap's app, changed as [docs/TAILZAP.md](docs/TAILZAP.md) says, with `brand/icon.png` as its icon.

**The user presses:** install the APK on the phone. `Create room` there, and open the link on a computer. Then the other way round.

**Done when:** an app and a browser play a whole match with the same fingerprint every second, whoever made the room. The picture fills the screen sideways, and no button lies under the bars of the phone. 30 pictures per second on the user's phone. A tap throws.

From here on, every milestone is tried in the app too.

### 5a. Lockers, emotes

**Build:** the two lockers, the flicker of the lamps, the five emotes on their wheel.

**The user presses:** `/?local&fast`. Stand at the hatch until light flickers behind one of the players, run to that locker and press `E`. Hold `Q`, choose an emote, and walk away in the middle of it.

**Done when:** a locker is empty in 60% of 100,000 tries. The two never shine together. Walking ends an emote in the same tick.

### 5b. Choosing a person

**Build:** the menu before the match with eight cards, portrait, bio and nickname. The skill already stands on the card, with a note that it comes later. The place for the three buttons for skins, tried with the test skins of milestone 1a behind `/?local&skins`.

**The user presses:** `Create room`, look at all eight cards and read a few bios. In `/?local&skins`, press `Head`, `Torso` and `Pants & shoes` for Manolo. Start a match with two different people, and one in which both choose the same.

**Done when:** all eight people have the same reach and the same size for hits. Two of the same can be told apart in the dark from 8 metres away. A match loads only the people who play in it. Without `&skins`, no button for skins is there. A nickname with `<b>` in it is shown as it was typed. Every bio can be read to its end at 844 × 390 and 390 × 844.

### 6a. Wind and shotgun

**Build:** wind, with sudden death ticked in Competition and a box to untick it in the waiting room. Shotgun.

**The user presses:** `/?local&fast`. Both stand still: a gust comes. Wait at 0 to 0 for the shotgun, pick it up, fire it at the other player with `Space`.

**Done when:** an hour without points is computed, not waited for. The shotgun explodes in 14% of 100,000 shots, and only then it hurts the one who fires. The wind never moves someone who walks. Neither of the two exists in Practice.

### 6b. Perk draft, TAIT, STML, ET

**Build:** the draft between nickname and `Ready`, the perks on the screen, and the first three perks.

**The user presses:** in `/?local&fast`, give player 1 TAIT, and player 2 STML. Hold `E` at the hatch and let go: it is shut again, and the ring runs for 8 seconds. Do it again, and press `P` right after that, with player 2 close by: player 1 gets 0.05. `Wait harder`, now with ET for player 1 and STML for player 2: the screen says that both are cancelled out. Once more, without STML: the snowball of player 1 blurs for 6 seconds.

**Done when:** all 256 combinations of picks were tried, and exactly those that cost 4 points or less are accepted, also when the other side sends something else. Every number in the table of section 5 is measured, with and without STML and ET. A fake pays up to 0.5 seconds after letting go and not one tick later, once, and only within reach. A new price in `config.toml` changes card, budget and check. Before both are ready, nothing that is sent says what someone has chosen.

### 6c. RM, PMDE, NOWE

**Build:** the stacks, their effects and their place on the screen. NOWE with its badge.

**The user presses:** `/?local&fast`. Player 1 has RM and PMDE and opens empty lockers: the stacks grow, and the hatch opens faster. Player 2 grabs player 1 at the hatch: a stack of PMDE. In a new match, player 1 has NOWE, and each player wins a round: in round 3 the badge appears, and the jump at an open hatch takes half a second.

**Done when:** the fifth stack does nothing. Stacks last through all rounds and are gone in the next match. In 100,000 draws for each number of stacks, hatch points and lockers are within half a point of what is expected. A rival's TAIT gives no stack, a stun gives one. NOWE never comes on in rounds 1 and 2 or in Practice.

### 6d. Smart Masochist, PESST

**Build:** the outline, the silent hatch, `emote_more` with its 0.1%, the timer with its points.

**The user presses:** in `/?local&fast`, with headphones, player 1 has Smart Masochist: blue while standing, red while walking, on the half of player 2. Player 1 opens the hatch: a creak on the left, none on the right. Player 2 opens it: a creak on both. Hit player 1 with a ball: the body asks for more. In a new match, player 1 has PESST and presses none of `W A S D` for 30 seconds: 0.5 points, and nothing about it on the half of player 2.

**Done when:** the outline can be read from every corner of the cabin in pictures at 1080p and on a phone, for all eight people. With the perk on both sides, neither hears the other one's openings. 5 hits change nothing yet, and the 6th saves one tick. 107,999 ticks without a step give nothing, and 108,000 give 50 hundredths, once. One step starts it again, also in the last tick. It goes on into the next round. Looking around changes nothing.

### 6e. Quick match

**Build:** the mode `Quick match`: the long waits are 10 times shorter, and rounds have the clock from milestone 3c. `Practice with CPU` uses it too, and gets the box `Full length`.

**The user presses:** `/?local`, `Quick match`. Within a minute, an item lies on the floor. Let the clock of a round run out at 0.5 to 0, and of another one at 0 to 0: that one goes on until the next point.

**Done when:** every wait that `[quick]` shortens is measured in all four modes, and nothing else changes. Hatch, movements, effects and points are the same everywhere.

### 7a. Chat and voice

**Build:** chat in the lobby and in the match, voice.

**The user presses:** `Enter`, a message, `Enter`. Then `M`, and speak. Both also in the lobby.

**Done when:** the game works when the microphone is refused. What is typed in the chat doesn't move the player. The voice arrives on the other side, measured as in tailzap's tests.

### 7b. Sound

**Build:** all sounds in their final form: steps, creaky boards, breathing, wood, wind, hatch, hits, and the heartbeat of round 3.

**The user presses:** with headphones, in a room for two. Close your eyes and listen while the other one walks, runs, turns and stops. Do the steps sound like a person on old wood? Walk to a locker straight ahead, and then around the boards. Look at the hatch while the other one comes up behind you: you hear them breathe. Win one round each: round 3 begins with a heartbeat.

**Done when:** in 1,000 steps, no two next to each other are the same, left and right differ, and each one falls on the tick in which the foot touches the floor. Each of the four boards creaks under every foot, in every match at the same place, and no other board does. Nobody mistakes a board for the hatch. Breathing is heard within 1.5 m from behind, and never from the front or from farther away. The heartbeat comes in every round 3, with every choice of perks, and in no other round.

### 7c. Mini skills

**Build:** the eight mini skills. They come after the sound, because three of them are about what someone hears.

**The user presses:** with headphones, in a room for two. One plays Haruto, the other Tariq: Tariq comes up behind Haruto and is heard earlier than usual. Then the other way round with Elena: she isn't heard at all, unless she has just run. In `/?local&fast`, Téo and Manolo race from wall to wall.

**Done when:** each skill is measured with and without it, and gives what `[skills]` in `config.toml` says. None of them changes a time of the hatch, a point or a chance. Manolo, Téo and Ye are the three that touch the rules: in 10,000 rounds between two equal players run by the computer, one of them with the skill, nobody wins more than 53%. The other five only change what someone sees or hears, so the user judges those.

### 7d. CPU, everything

**Build:** the CPU uses items, lockers, all perks, emotes and its mini skill, and learns the habits of its rival. The numbers behind the bar are set by thousands of matches between levels.

**The user presses:** `Practice with CPU` at 1, 5 and 10, one match each. Was 1 easy, 5 a fight and 10 hard? Did it ever feel unfair, or like a machine?

**Done when:** the same as in milestone 3c, now with all 19 choices of perks and all eight people. No choice of perks wins more than 60% against every other one between equal levels, or the user hears about it. On the user's phone, the CPU needs less than 1 millisecond per tick. In 1,000 hours of play against itself, it never gets stuck.

### 7e. Clips

**Build:** the list of moments on the results page, the replay from its own camera, and saving it as a video.

**The user presses:** play a match with an escape, a grab and a fake that paid. On the results page, choose one, watch it, `Save clip`. Open the file on the phone, and send it to someone.

**Done when:** the replay shows the same as the match did, tick by tick. The video is upright, 15 seconds long plus the end card, with sound, and opens in the gallery of the phone and on the computer. No voice, no chat and not the nickname of the rival are in it. It works for a match of 3 hours too, and in the app.

### 7f. Polish, stats

**Build:** light and dust in their final form. The logo that flickers. The stats, and the title for someone who dozed off.

**The user presses:** hold `Q`, doze off, wake up and escape at once. Finish the match: "Did a pretty good job at least" stands next to your name. Then `Stats`, and take a screenshot.

**Done when:** the title comes for an escape up to 10 seconds after waking up and not one tick later. No text is cut off at 1920 × 1080, 1366 × 768 and, for phones, 844 × 390, with nicknames of 16 wide letters. The menus also fit an upright phone, 390 × 844, because that is how people open a link. The stats are the same as in the log of the match. The donate button is where section 2 says. The README is written. A match of 3 hours between two browsers, and one between a browser and a phone, runs without a stop, without growing memory and with the same fingerprint every second. The APK is signed with a key that the user has made and keeps.

## 10. Small things that will bite

- `Ctrl` is never a key of the game. `Ctrl` and `W` together close the tab, and outside of full screen no page can prevent that.
- Only the left `Shift` is a key of the game. On Windows, holding the right one for 8 seconds opens a window, and while both are held, letting go of one is not reported. Five quick taps open a window too.
- Keys are read by their place (`code`), not by their letter (`key`). With `Shift` held down, `w` becomes `W`.
- `Esc` gives the mouse back. That is the browser's rule, so it also opens our menu.
- Browsers play no sound before the first click.
- Not every browser can record MP4. Ask `MediaRecorder.isTypeSupported` and take WebM otherwise. Recording runs in real time, so a clip of 15 seconds takes 15 seconds to save.
- A replay needs no video of the match: the game keeps the state 15 seconds before each moment, and the keys from there on.
- A page can ask "Leave?" when someone closes it (`beforeunload`), but it can't choose the words, and phones often skip the question. The goodbye is sent on `pagehide`. That is why the room says before the match that closing loses.
- Many keyboards can't report more than a few keys at once. The split screen is a test, not a promise.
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
- Tailzap's longest tested call was 31 minutes. A match of hours is new ground until milestone 7f has tested it.
- Someone who is losing can block the direct connection and stay online. Then the match has no winner. No referee sees who did it.
- The CPU gets better at timing than at people. Someone who plays it for hours will find its habits.

## 12. Ideas, not decided

Nothing here is part of the game until the user says yes to it. Then it moves to section 3.

| | Idea | Why it fits |
|---|---|---|
| 1 | **ET feels the floor:** its owner feels a short tremor when an item appears, from the side where it lies | ET needs a use while items are this rare |
| 2 | **RM pays off:** the first locker after the fourth stack is never empty | Something to look forward to after half an hour of empty lockers |
| 3 | **Statistics of nerves:** longest stare, fakes, fakes that paid, longest doze, time away from the hatch | They tell the story of a match of hours |
| 4 | **Challenge card:** a picture with "Manolo stared at the hatch for 47 minutes. Your turn." and a link to a room | Every match can bring the next player |
| 5 | **Voices from the body:** you hear the other one speak from where they stand | They can whisper right behind you. Good for clips |
| 6 | **Streamer mode:** hides the own perks and the link of the room, and sends everything through a relay, so that nobody sees the IP address | Without it, streamers can't play with strangers. The relay is a TURN server and may cost money |

For the README and the first page, there is a line that the user has not commented on: "The game where a toilet break can cost you the match."

**The user said no to these,** so don't suggest them again: standing still longer after falling for a fake, lamps that go out, an outline that lies, a false creak for PMDE, a pause, going on after a closed page, best of five.

## 13. Later, if the pilot works

The game in the browser and the Android app are a pilot. The user looks at whether people play it, and only then decides about this. **Nothing of it is built before that.**

- **Steam:** the same page in a desktop wrapper with the same connection between the players, so that people on Steam can still play against browsers and phones. Costs $100 once. Using Steam's own friends and invites needs an extra permission beside the AGPL, which the user can give as the author. A relay for players who can't connect directly becomes more important.
- **Accounts:** logins and a database for names, statistics and skins. Until then, the game keeps nothing about anybody on a server.
