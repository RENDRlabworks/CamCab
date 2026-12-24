# Forge

Builds the 3D models in `public/models` from code. The app never runs any of this, it only downloads the finished files.

Each camera is one Python file in `cameras/`, written from measurements of photos of that exact model. Shapes are millimetres.

## Build a model

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python build.py leica-m3 --draft   # lifted version only, rougher light, under a minute
.venv/bin/python build.py leica-m3           # both versions, a few minutes
.venv/bin/python build.py leica-m3 --paint   # new colours and materials only, keeps the shape and its light, seconds
python3 index.py                             # lists the finished models for the app
```

`index.py` writes `src/lib/models.json`. A model counts as finished when both of its files exist.

## Add a camera

1. Write `cameras/<name>.py` with a `build(m)` function. `cameras/leica_m3.py` is a good example.
2. Build it, then run `index.py`.
3. Add its name, year and spelling variants to `src/lib/library.ts`.

A camera file also holds four tables:

| Table | What it says |
| --- | --- |
| `ZONES` | Which material each part has, from `src/scene/photo/surfaces.ts`. At most 40, counting one for each front glass |
| `FACTORY` | The finish the real camera has: black, chrome or two-tone |
| `ROLES` | Which parts change with the finish presets: metal, base, ink, skin, barrel, barrel ink |
| `BLACK`, `SILVER` | What the metal turns into. Optional |

A material can be varied right in its name, always in this order:

| Written as | Means |
| --- | --- |
| `leatherette@0.7` | A smaller pattern |
| `leatherette*0.8` | A flatter one |
| `satin-black~0.85` | Less shine |
| `plastic#2b2b2d` | Another colour |

The greys and tints in the finished files are matched to photos part by part, so change them with care.

Zones named `inkmaker...` and `inkmodel...` carry the maker's and the model's name. The app hides them when a model stands in for a camera it does not know.

## Coverings

Leather is a flat surface with a drawn pattern. `unroll.py` lays every covering out like the sheet it was cut from, so the pattern runs round the ends of a body without a seam. The patterns themselves are recipes in `src/scene/photo/grain.ts`, drawn on the phone's graphics chip when the app starts. Changing a recipe needs no new build. Giving a part a covering it did not have before needs `--paint`.

## Worn edges

`enamel`, `enamel-worn` and `anodised` lose their coat along the edges hands touch. The baker marks the crest of every rounded edge for them, so round those edges by 0.15 to 0.3 mm. A sharp edge shows no wear.

## Space

The camera faces +Z, up is +Y, and +X is on the right when you look at its front. It stands on y = 0 with the body centred. A lens stands on its mount with the front glass on top.

## Files

| File | What is in it |
| --- | --- |
| `kit.py` | Solids, turned and knurled parts, lettering, lenses |
| `parts.py` | Parts many cameras share: flash shoes, cranks, lugs, finder windows |
| `strokes.py` | Single line lettering as an engraver cuts it |
| `unroll.py` | Lays coverings out flat |
| `bake.py` | Leaves out what nobody can see, then works out how light reaches every point and where edges wear. Writes the `.cam` file |
| `fonts/` | Fonts for printed names, each with its licence |

## Two versions

| | For | Triangles | Size |
| --- | --- | --- | --- |
| `.shelf.cam` | The rack, about 180 pixels wide | up to 17,000 | about 200 kB |
| `.hero.cam` | The lifted item, loaded when you tap it | up to 175,000 | about 2 MB |

Both come from the same code. `m.hero` is false for the rack version, which leaves out the smallest parts.
