from __future__ import annotations

import io
import random
from pathlib import Path
from PIL import Image, ImageOps


def normalized_image(path: Path, size: int) -> Image.Image:
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im)
        if "A" in im.getbands() or "transparency" in im.info:
            rgba = im.convert("RGBA")
            background = Image.new("RGBA", rgba.size, "white")
            background.alpha_composite(rgba)
            im = background.convert("RGB")
        else:
            im = im.convert("RGB")
        return ImageOps.pad(im, (size, size), color="white", method=Image.Resampling.LANCZOS)


def shuffle_blocks(im: Image.Image, grid: int, seed: int) -> Image.Image:
    # Pad to a multiple of grid: every pixel belongs to exactly one equal-sized tile.
    w, h = im.size
    padded = Image.new("RGB", (w + (-w % grid), h + (-h % grid)), "white")
    padded.paste(im, (0, 0))
    tw, th = padded.width // grid, padded.height // grid
    tiles = [padded.crop((x*tw, y*th, (x+1)*tw, (y+1)*th))
             for y in range(grid) for x in range(grid)]
    order = list(range(len(tiles)))
    random.Random(seed).shuffle(order)
    if order == list(range(len(tiles))):
        order = order[1:] + order[:1]
    out = Image.new("RGB", padded.size)
    for dest, src in enumerate(order):
        out.paste(tiles[src], ((dest % grid)*tw, (dest // grid)*th))
    return out.crop((0, 0, w, h))


def render_condition(path: Path, dest: Path, condition: str, size: int, grid: int, seed: int):
    im = normalized_image(path, size)
    if condition == "blank":
        im = Image.new("RGB", im.size, "white")
    elif condition == "shuffled":
        im = shuffle_blocks(im, grid, seed)
    elif condition not in ("original", "counterfactual"):
        raise ValueError(f"Unknown image condition: {condition}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, format="PNG")


def png_bytes(path: Path) -> bytes:
    out = io.BytesIO()
    with Image.open(path) as im:
        im.convert("RGB").save(out, format="PNG")
    return out.getvalue()

