import argparse
import sys
from pathlib import Path

from PIL import Image

from . import __version__
from .convert import NOISE_LEVELS, available_palettes, load_table, recolor, save


def build_parser():
    parser = argparse.ArgumentParser(
        prog="catppify", description="Convert the image to match your setup!")
    parser.add_argument("file", nargs="+", type=Path, help="File(s) to convert")
    parser.add_argument(
        "-p", "--palette", choices=available_palettes(), default="mocha",
        help="Choose different palette (defaults to 'mocha')")
    parser.add_argument(
        "-n", "--noise", type=int, choices=NOISE_LEVELS, default=4,
        help="Choose different noises (0 - lowest, 4 - highest, defaults to 4)")
    parser.add_argument(
        "-o", "--output", type=Path,
        help="Output file, or a folder (required for several files). "
             "Defaults to 'generated.png'")
    parser.add_argument(
        "-s", "--smooth", action="store_true",
        help="Blend between colors to reduce banding (needs noise 1 or higher)")
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def plan_outputs(files, output):
    """Pair every input with its output path, or raise ValueError."""
    if len(files) == 1 and not (output and output.is_dir()):
        return [(files[0], output or Path("generated.png"))]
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
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            print(f"catppify: error: {source}: {error}", file=sys.stderr)
            failed = True
    return int(failed)
