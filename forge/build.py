"""
Builds camera models for the app.

    python build.py leica-m3            both versions, finished quality
    python build.py leica-m3 --draft    the lifted version only, quick and rough
    python build.py                     everything
"""

import importlib
import pathlib
import sys
import time

from bake import bake, write
from kit import HERE, Model

OUT = HERE.parent / "public" / "models"


def build(name: str, draft=False, out=OUT):
    module = importlib.import_module(f"cameras.{name.replace('-', '_')}")
    out.mkdir(parents=True, exist_ok=True)
    for detail in ["hero"] if draft else ["hero", "shelf"]:
        start = time.time()
        model = Model(name, dict(module.ZONES), detail=detail)
        module.build(model)
        solid = time.time() - start
        size, rays = (512, 24) if draft else (1024, 96) if detail == "hero" else (256, 96)
        baked = bake(model, size, rays)
        meta = dict(
            id=name,
            zones=list(model.zones),
            surfaces=list(model.zones.values()),
            glass=[
                dict(at=[float(x) for x in g.at], radius=g.radius, axis=g.axis, bulge=g.bulge, depth=g.depth, iris=g.iris, blades=g.blades, coats=list(g.coats), strength=g.strength)
                for g in model.glass
            ],
            finishes=getattr(module, "FINISHES", {}),
        )
        path = out / f"{name}.{detail}.cam"
        info = write(path, baked, meta)
        print(f"{path.name:28} {info['triangles']:7,} triangles  {path.stat().st_size / 1024:6.0f} kB  shape {solid:.1f} s, light {time.time() - start - solid:.1f} s", flush=True)


if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not names:
        names = sorted(p.stem.replace("_", "-") for p in (HERE / "cameras").glob("*.py") if p.stem != "__init__")
    for one in names:
        build(one, draft="--draft" in sys.argv)
