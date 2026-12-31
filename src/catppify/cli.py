import argparse
import sys
from pathlib import Path

from PIL import Image

from . import __version__
from .convert import NOISE_LEVELS, available_palettes, load_table, output_format, recolor, save


DESCRIPTION = """\
Recolor images to match the Catppuccin theme.

Your original image is kept. The result is saved as generated.png in the
current folder, unless you choose another name with -o."""

PALETTE_HELP = """\
color theme to use (default: mocha)
  latte      light
  frappe     dark, the softest of the dark ones
  macchiato  darker
  mocha      darkest official one
  oled       nearly black (not an official one)"""

NOISE_HELP = """\
how much the theme's colors are mixed together, 0 to 4 (default: 4)
  0  no mixing, only the exact theme colors (vivid and flat)
  4  most mixing (soft and muted)"""

SMOOTH_HELP = """\
make skies and gradients look smooth instead of blocky
(doesn't work with -n 0)"""

OUTPUT_HELP = """\
where to save the result, for example: wall.png, wall.jpg or wall.webp
for several images, give a folder instead"""

EXAMPLES = """\
examples:
  catppify wall.png                       convert with the default settings
  catppify wall.png -o new.png            choose the name of the result
  catppify wall.png -p latte              use the light theme
  catppify wall.png -n 1                  get more vivid colors
  catppify wall.png --smooth              avoid blocky skies and gradients
  catppify one.png two.jpg -o converted   convert several into a folder"""


def build_parser():
    parser = argparse.ArgumentParser(
        prog="catppify", usage="catppify IMAGE [IMAGE ...] [options]",
        description=DESCRIPTION, epilog=EXAMPLES,
        formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument(
        "file", nargs="+", type=Path, metavar="IMAGE", help="image(s) to convert")
    parser.add_argument(
        "-p", "--palette", metavar="NAME", choices=available_palettes(),
        default="mocha", help=PALETTE_HELP)
    parser.add_argument(
        "-n", "--noise", metavar="LEVEL", type=int, choices=NOISE_LEVELS,
        default=4, help=NOISE_HELP)
    parser.add_argument(
        "-s", "--smooth", action="store_true", help=SMOOTH_HELP)
    parser.add_argument(
        "-o", "--output", metavar="PATH", type=Path, help=OUTPUT_HELP)
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}",
        help="show the version")
    return parser


def plan_outputs(files, output):
    """Pair every input with its output path, or raise ValueError."""
    if len(files) == 1 and not (output and output.is_dir()):
        target = output or Path("generated.png")
        if output_format(target) is None:
            raise ValueError(f"can't save as {target}, use a name ending in "
                             ".png, .jpg, .webp or .avif")
        if target.exists() and files[0].exists() and target.samefile(files[0]):
            raise ValueError(f"{target} would overwrite the original, "
                             "choose another name with -o")
        return [(files[0], target)]
    if output is None:
        raise ValueError("several files need an output folder, for example: -o converted")
    if output.exists() and not output.is_dir():
        raise ValueError(f"{output} is a file, several files need an output folder")

    jobs = [(file, output / f"{file.stem}.png") for file in files]
    originals = {file.resolve() for file in files}
    seen = set()
    for _, target in jobs:
        if target.resolve() in originals:
            raise ValueError(f"{target} would overwrite an original, choose another folder")
        if target in seen:
            raise ValueError(f"more than one file would be saved as {target}")
        seen.add(target)
    return jobs


def main():
    parser = build_parser()
    args = parser.parse_args()
    if args.smooth and args.noise == 0:
        parser.error("--smooth needs noise 1 or higher, "
                     "noise 0 only uses exact palette colors")
    try:
        jobs = plan_outputs(args.file, args.output)
    except ValueError as error:
        parser.error(str(error))

    failed = False
    try:
        table = load_table(args.palette, args.noise)
        if len(jobs) > 1:
            args.output.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        print(f"catppify: error: {error}", file=sys.stderr)
        return 1
    for source, target in jobs:
        try:
            with Image.open(source) as img:
                result = recolor(img, table, args.smooth)
            save(result, target)
            print(f"Saved {target}")
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            print(f"catppify: error: {source}: {error}", file=sys.stderr)
            failed = True
    return int(failed)
