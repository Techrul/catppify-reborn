"""Recolor images with the bundled 64x64x64 color lookup tables."""

from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageOps

NOISE_LEVELS = range(5)
NO_TRANSPARENCY = {"JPEG", "BMP", "DIB", "PPM"}


def palette_dir():
    """Return the palette folder of an installed package or a git clone."""
    here = Path(__file__).resolve().parent
    installed = here / "palette"
    return installed if installed.is_dir() else here.parents[1] / "palette"


def available_palettes():
    return sorted(p.name for p in palette_dir().iterdir() if p.is_dir())


def load_table(palette, noise):
    """Return a (64**3, 3) array where red changes fastest, then green, then blue."""
    with Image.open(palette_dir() / palette / f"noise_{noise}.png") as clut:
        return np.asarray(clut.convert("RGB")).reshape(-1, 3)


def recolor(img, table, smooth=False):
    """Return a recolored RGBA copy of img, keeping its transparency."""
    # Cameras store rotation as metadata, which would be lost on save.
    rgba = ImageOps.exif_transpose(img).convert("RGBA")

    if smooth:
        lut = ImageFilter.Color3DLUT(64, (table / 255).ravel().tolist())
        out = rgba.convert("RGB").filter(lut)
        out.putalpha(rgba.getchannel("A"))
        return out

    pixels = np.array(rgba)
    cells = (pixels[..., :3] >> 2).astype(np.int32)
    index = cells[..., 0] | cells[..., 1] << 6 | cells[..., 2] << 12
    pixels[..., :3] = table[index]
    pixels[pixels[..., 3] == 0] = 0
    return Image.fromarray(pixels)


def output_format(output):
    """Return the format Pillow would save output as, or None if it can't."""
    name = Image.registered_extensions().get(Path(output).suffix.lower())
    return name if name in Image.SAVE else None


def save(img, output):
    """Save img in the format given by the extension of output."""
    name = output_format(output)
    alpha = img.getchannel("A")
    if name in NO_TRANSPARENCY and alpha.getextrema()[0] < 255:
        raise ValueError(f"{name} can't store transparency, use .png or .webp")
    # GIF pixels are either fully see-through or fully solid.
    if name == "GIF" and any(alpha.histogram()[1:255]):
        raise ValueError("GIF can't store partial transparency, use .png or .webp")

    if name == "JPEG":
        img.convert("RGB").save(output, quality=95)
    else:
        img.save(output)
