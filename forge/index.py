"""
Lists the finished models for the app: python index.py

Writes src/lib/models.json with what the app needs before a model has loaded: its real size, the
finish it was made in, and a stamp per file so browsers can keep files forever.
"""

import hashlib
import json
import struct
from pathlib import Path

HERE = Path(__file__).parent
MODELS = HERE.parent / "public" / "models"


def main():
    out = {}
    for shelf in sorted(MODELS.glob("*.shelf.cam")):
        name = shelf.name.removesuffix(".shelf.cam")
        hero = MODELS / f"{name}.hero.cam"
        if not hero.exists():
            continue
        data = shelf.read_bytes()
        size = struct.unpack("<I", data[4:8])[0]
        head = json.loads(data[8 : 8 + size])
        out[name] = {
            "factory": head["factory"],
            "low": [round(v, 1) + 0.0 for v in head["low"]],
            "high": [round(v, 1) + 0.0 for v in head["high"]],
            "shelf": hashlib.sha1(data).hexdigest()[:8],
            "hero": hashlib.sha1(hero.read_bytes()).hexdigest()[:8],
        }
    path = HERE.parent / "src" / "lib" / "models.json"
    path.write_text(json.dumps(out, indent=2) + "\n")
    print(f"{len(out)} models in {path.name}")


if __name__ == "__main__":
    main()
