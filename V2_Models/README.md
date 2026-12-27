# V2 models

Better people and a better shack, beside the first ones. Nothing here replaces a file of version 1.

**Verdict of the study (26 December 2026):** a look that belongs to the same genre is possible with free tools only.
A studio's sculpted characters are not. Triangles are not what we lack: our people have 46,000 to 61,000. We lack
anatomy, skin, hair, folds and scanned surfaces.

**Made on 27 December 2026:** seven people and the Archon. The bodies start from MakeHuman's CC0 shapes, mixed with the numbers
in `blender/who.py`. Skin, hair, clothes, cap and creature are ours. Ye stays the first one in the game. Her new version waits in
`characters/ye`, and copying it to `web/` would show it.

```sh
git clone https://github.com/makehumancommunity/mpfb2 /tmp/mh/mpfb2   # or MPFB=/another/place
python V2_Models/blender/make.py manolo                               # about 5 minutes. QUICK=1 for a rough one
python V2_Models/blender/faces.py manolo                              # the portrait
python V2_Models/blender/archon.py
```

## Folders

| Folder | What it is |
|---|---|
| `web/` | Finished files, with the same names as in `web/models` (`manolo.glb`, `cabin.glb`, `faces/manolo.webp`). Only this folder goes online |
| `characters/NAME/` | Models that wait and aren't online |
| `maps/` | Textures and things for the shack |
| `blender/` | New scripts. `/blender` stays as it is |
| `SOURCES.csv` | Where everything comes from. No line, no file |

## Switch between the two

The new ones are shown by default. Settings → "Models: new / old" switches. The page takes `V2_Models/web/X` if there is one, and `web/models/X` otherwise. So one
new person is enough to try it, and deleting the file brings back the old one. The button only shows when this folder has
something. Models are only a look: two players may use different ones, because sizes and collisions come from
`people.toml` and `cabin.toml`.

## What may come in

| Source | Licence | Here |
|---|---|---|
| MPFB 2: base body, shapes, skeleton weights | program GPL-3.0-or-later, data and results CC0 | yes, the base of everyone |
| MakeHuman asset packs marked CC0 (skins, hair, clothes, eyes, teeth) | CC0 | yes |
| MakeHuman asset packs marked CC-BY (Hair 02, Hair 03, Shoes 03 …) | CC BY | no: credit forever, and trouble with copy protection in shops |
| GNM Head (Google) | Apache-2.0 | yes, for faces only, with its licence text beside the result |
| CharMorph, base Vitruvian | program GPL-3.0, base CC0 | second choice |
| CharMorph, bases Antonia and Reom | CC BY in its documentation | no |
| MB-Lab, and the MB-Lab base in CharMorph | AGPL-3.0, also for every person made with it | no: fits today, but nobody could ever offer these people under other terms |
| Portrait Lab | GPL-3.0-or-later, data from MakeHuman | no: only Windows, no skeleton for movements, first prototype |
| Poly Haven, ambientCG | CC0 | yes. By hand or by a plain download, no scraping |
| Quaternius Universal Animation Library, free version | CC0 | yes, if we need movements |
| Mixamo, MetaHuman, FLAME, SMPL, Hunyuan3D, anything with credits or "non-commercial" | closed or limited | never |

CC0 and Apache-2.0 can go into this AGPL-3.0 project. The other way round, the AGPL doesn't reach what comes out of
Blender, or the CC0 originals. Scripts that import MPFB are fine under AGPL-3.0, but none of its code is copied here.

## How a person is made

1. MPFB makes the body and the head from numbers. One file of numbers per person.
2. The body gets our own 32 joints with the same names, so that `moves.glb` works unchanged.
3. A finer copy gets pores, wrinkles and folds. They are baked into a normal map.
4. Skin from a CC0 base, painted over for each person: colour, veins, dirt, stubble.
5. Clothes: our own designs, draped with Blender's cloth simulation, then baked.
6. Hair as cards with a strand texture instead of solid tufts.
7. Export and checks as in version 1.

Limits for each person: 60,000 triangles, 6 MB, the height and width of `people.toml`.

## The pilot

Manolo and one corner of the shack (floor, one wall, the barrels). It has passed if

- the switch shows him with every movement, and no line of the page has changed for it,
- he is better than the first one from close up, in the lobby and from the other side of the room,
- the limits above hold, and `SOURCES.csv` has only CC0 and Apache-2.0.

**Wished by the user on 26 December:** together with the new models, better movements for the grab: `grab`, `hold` and `grabbed`. Hands that really hold cloth and arms, a tug of war, and different ones for someone who opens the hatch and someone who already jumps.

If the face isn't better, we stop and keep version 1. Ye stays as she is in any case.
