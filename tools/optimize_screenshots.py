"""Compress real Chromium captures and derive the repository preview."""

import sys
from pathlib import Path

from PIL import Image, ImageOps


def write_png(image: Image.Image, path: Path) -> None:
    image.convert("RGB").quantize(colors=256).save(path, optimize=True)
    size = path.stat().st_size
    if size > 600_000:
        image.convert("RGB").quantize(colors=128).save(path, optimize=True)
        size = path.stat().st_size
    if size > 600_000:
        raise ValueError(f"{path.name} exceeds 600 KB")
    print(f"{path.name}: {size:,} bytes")


def main() -> None:
    source, output = map(Path, sys.argv[1:])
    for path in sorted(source.glob("*.png")):
        with Image.open(path) as image:
            write_png(image, output / path.name)
    with Image.open(source / "ControlCenter.png") as image:
        preview = ImageOps.pad(
            image.convert("RGB"), (1280, 640), Image.Resampling.LANCZOS, color="#f4fbfc"
        )
        write_png(preview, output / "social-preview.png")


if __name__ == "__main__":
    main()
