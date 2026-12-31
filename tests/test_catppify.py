import sys

import numpy as np
import pytest
from PIL import Image

from catppify import cli
from catppify.convert import available_palettes, load_table, recolor


def original_algorithm(img, clut):
    """The per-pixel loop from the original catppify script."""
    img = img.convert("RGBA")
    out = Image.new("RGBA", img.size)
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = img.getpixel((x, y))
            if a == 0:
                continue
            r, g, b = r // 4, g // 4, b // 4
            pixel = clut[b * 8 + g // 8, r + g % 8 * 64]
            out.putpixel((x, y), (*map(int, pixel), a))
    return out


@pytest.fixture
def run(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    def _run(*args):
        monkeypatch.setattr(sys, "argv", ["catppify", *map(str, args)])
        return cli.main()
    return _run


def picture(path, size=(8, 4), color=(200, 30, 90), **save_args):
    Image.new("RGB", size, color).save(path, **save_args)


@pytest.mark.parametrize("noise", range(5))
@pytest.mark.parametrize("palette", ["frappe", "latte", "macchiato", "mocha", "oled"])
def test_matches_original_algorithm(palette, noise):
    pixels = np.random.default_rng(0).integers(0, 256, (40, 50, 4), dtype=np.uint8)
    pixels[:5, :, 3] = 0
    img = Image.fromarray(pixels)
    table = load_table(palette, noise)
    expected = original_algorithm(img, table.reshape(512, 512, 3))
    assert np.array_equal(np.asarray(recolor(img, table)), np.asarray(expected))


def test_palettes():
    assert available_palettes() == ["frappe", "latte", "macchiato", "mocha", "oled"]


def test_smooth_gives_more_shades_and_keeps_alpha():
    ramp = np.repeat(np.arange(256, dtype=np.uint8)[None, :, None], 4, axis=2)
    img, table = Image.fromarray(ramp), load_table("mocha", 4)
    normal, smooth = (np.asarray(recolor(img, table, s))[0] for s in (False, True))
    assert len(np.unique(smooth[1:, :3], axis=0)) > len(np.unique(normal[1:, :3], axis=0))
    assert np.array_equal(smooth[:, 3], ramp[0, :, 3])


def test_default_output(run, tmp_path, capsys):
    picture("in.png")
    assert run("in.png") == 0
    assert capsys.readouterr().out == "Saved generated.png\n"
    assert (tmp_path / "generated.png").exists()


def test_jpeg_output(run):
    picture("in.png")
    assert run("in.png", "-o", "out.jpg") == 0
    assert Image.open("out.jpg").format == "JPEG"


@pytest.mark.parametrize("extension", ["jpg", "jfif", "bmp", "dib", "ppm", "gif"])
def test_refuses_to_lose_transparency(run, tmp_path, capsys, extension):
    Image.new("RGBA", (4, 4), (1, 2, 3, 100)).save("in.png")
    assert run("in.png", "-o", f"out.{extension}") == 1
    assert "transparency" in capsys.readouterr().err
    assert not (tmp_path / f"out.{extension}").exists()


def test_gif_keeps_fully_transparent_areas(run):
    img = Image.new("RGBA", (4, 4), (200, 30, 90, 255))
    img.putpixel((0, 0), (0, 0, 0, 0))
    img.save("in.png")
    assert run("in.png", "-o", "out.gif") == 0
    alpha = Image.open("out.gif").convert("RGBA").getchannel("A")
    assert alpha.getpixel((0, 0)) == 0 and alpha.getpixel((2, 2)) == 255


@pytest.mark.parametrize("name", ["out.jxl", "out"])
def test_unknown_extension_suggests_others(run, capsys, name):
    picture("in.png")
    with pytest.raises(SystemExit):
        run("in.png", "-o", name)
    assert ".png, .jpg, .webp or .avif" in capsys.readouterr().err


def test_default_output_does_not_overwrite_original(run, tmp_path):
    picture("generated.png")
    before = (tmp_path / "generated.png").read_bytes()
    with pytest.raises(SystemExit):
        run("generated.png")
    assert (tmp_path / "generated.png").read_bytes() == before


def test_rotated_photo_is_upright(run):
    exif = Image.Exif()
    exif[274] = 6
    picture("in.jpg", exif=exif)
    run("in.jpg")
    assert Image.open("generated.png").size == (4, 8)


def test_several_files(run, tmp_path):
    picture("a.png")
    picture("b.jpg")
    assert run("a.png", "b.jpg", "-o", "out") == 0
    assert sorted(p.name for p in (tmp_path / "out").iterdir()) == ["a.png", "b.png"]


def test_bad_file_does_not_stop_the_rest(run, tmp_path, capsys):
    picture("good.png")
    (tmp_path / "bad.png").write_text("not an image")
    assert run("missing.png", "bad.png", "good.png", "-o", "out") == 1
    assert (tmp_path / "out/good.png").exists()
    err = capsys.readouterr().err
    assert "missing.png" in err and "bad.png" in err


@pytest.mark.parametrize("args", [
    ["a.png", "-o", "a.png"],          # overwrites the original
    ["a.png", "b.png"],                # no folder
    ["a.png", "b.png", "-o", "."],     # overwrites originals
    ["a.png", "a.jpg", "-o", "out"],   # same output name
    ["a.png", "b.png", "-o", "a.jpg"],  # output is a file
    ["a.png", "-p", "nope"],
    ["a.png", "-n", "9"],
    ["a.png", "-n", "0", "--smooth"],
])
def test_usage_errors(run, tmp_path, args):
    for name in ("a.png", "b.png", "a.jpg"):
        picture(name)
    before = (tmp_path / "a.png").read_bytes()
    with pytest.raises(SystemExit) as error:
        run(*args)
    assert error.value.code == 2
    assert (tmp_path / "a.png").read_bytes() == before
    assert len(list(tmp_path.iterdir())) == 3


def test_help_describes_every_palette():
    for palette in available_palettes():
        assert f"\n  {palette} " in cli.PALETTE_HELP
