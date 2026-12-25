"""
Builds camera models for the app.

    python build.py leica-m3            both versions, finished quality
    python build.py leica-m3 --draft    the lifted version only, quick and rough
    python build.py leica-m3 --paint    new colours, coverings and lens coatings on the shape it has, in seconds
    python build.py                     everything
"""

import importlib
import pathlib
import sys
import time

from bake import bake, repaint, write
from kit import HERE, Model

OUT = HERE.parent / "public" / "models"

#: How many zones, one per lens glass included, and how many glasses the app's material has room for
ZONES, GLASSES = 40, 4

LEATHER = {"tan": "#8f5729", "oxblood": "#6b1f28", "forest": "#23493a", "navy": "#223f6d"}


def finishes(module) -> dict[str, dict[str, str]]:
    """
    What the app's finish presets change on this camera. The module says which finish the real
    one has (FACTORY) and which zones play which part (ROLES): "metal" for plated or painted
    plates, "base" for those that stay black on a two-tone, "ink" for lettering on them, "skin"
    for the covering, "barrel" and "barrel-ink" for the lens. FINISHES overrides single zones.
    """
    roles, zones = getattr(module, "ROLES", {}), module.ZONES
    black, silver = getattr(module, "BLACK", "enamel-new"), getattr(module, "SILVER", "chrome")
    factory = getattr(module, "FACTORY", "chrome")
    skin = {z: zones[z].partition("#")[0] for z in roles.get("skin", ())}

    def paint(**surfaces):
        return {z: s for role, s in surfaces.items() for z in roles.get(role.replace("_", "-"), ())}

    bright = paint(metal=silver, base=silver, ink="ink-black")
    out = {
        "black": paint(metal=black, base=black, ink="ink-white", barrel="anodised", barrel_ink="ink-white") | skin,
        "chrome": bright | skin,
        "two-tone": paint(metal=silver, base=black, ink="ink-black") | skin,
        **{name: bright | {z: s + colour for z, s in skin.items()} for name, colour in LEATHER.items()},
    }
    out[factory] = {}
    for name, changes in getattr(module, "FINISHES", {}).items():
        out[name] |= changes
    unknown = {z for changes in out.values() for z in changes} - set(zones)
    if unknown:
        raise KeyError(f"Finishes name zones that do not exist: {sorted(unknown)}")
    return {name: {z: s for z, s in changes.items() if zones[z] != s} for name, changes in out.items()}


def build(name: str, draft=False, paint=False, out=OUT):
    module = importlib.import_module(f"cameras.{name.replace('-', '_')}")
    out.mkdir(parents=True, exist_ok=True)
    for detail in ["hero"] if draft else ["hero", "shelf"]:
        start = time.time()
        model = Model(name, dict(module.ZONES), detail=detail)
        module.build(model)
        if len(model.zones) > ZONES or len(model.glass) > GLASSES:
            raise ValueError(f"{name} has {len(model.zones)} zones and {len(model.glass)} glasses, the app takes {ZONES} and {GLASSES}")
        solid = time.time() - start
        path = out / f"{name}.{detail}.cam"
        meta = dict(
            id=name,
            zones=list(model.zones),
            surfaces=list(model.zones.values()),
            glass=[
                dict(at=[float(x) for x in g.at], radius=g.radius, axis=g.axis, bulge=g.bulge, depth=g.depth, iris=g.iris, blades=g.blades, coats=list(g.coats), strength=g.strength, wide=g.wide)
                for g in model.glass
            ],
            factory=getattr(module, "FACTORY", "chrome"),
            finishes=finishes(module),
        )
        if paint:
            repaint(path, meta)
            print(f"{path.name:28} painted", flush=True)
            continue
        if draft:
            baked = bake(model, 512, 24)
        elif detail == "hero":
            baked = bake(model, 1024, 96, extra=384, longest=8)
        else:
            baked = bake(model, 256, 96, longest=30)
        # On the shelf a camera is a finger wide and many load at once, so its pictures can be coarser
        info = write(path, baked, meta) if detail == "hero" else write(path, baked, meta, quality=72, exact=84)
        print(f"{path.name:28} {info['triangles']:7,} triangles  {path.stat().st_size / 1024:6.0f} kB  shape {solid:.1f} s, light {time.time() - start - solid:.1f} s", flush=True)


if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not names:
        names = sorted(p.stem.replace("_", "-") for p in (HERE / "cameras").glob("*.py") if p.stem != "__init__")
    for one in names:
        build(one, draft="--draft" in sys.argv, paint="--paint" in sys.argv)
