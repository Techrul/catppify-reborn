![](https://raw.githubusercontent.com/Techrul/catppify-reborn/master/example.png)
# Catppify Reborn
This is a fork of the original project by raluvy95 (CatnowBlue), you can find that [here](https://github.com/raluvy95/catppify).<br>
Convert your images to a Catppuccin theme! Supports transparent images and CLI only!
> [!WARNING]
> This is vibe-coded using [Claude](https://www.anthropic.com/claude)
> If you don't want to use a vibe-coded project please don't use this.
> Alternatives include the [original](https://github.com/raluvy95/catppify) and [gowall](https://github.com/Achno/gowall) which is significantly more powerful.

## Installation
You need Python 3.11 or newer. Install with [uv](https://docs.astral.sh/uv/):
```sh
uv tool install catppify-reborn
```
or with [pipx](https://pipx.pypa.io):
```sh
pipx install catppify-reborn
```
If your terminal can't find `catppify` afterwards, run `uv tool update-shell` or `pipx ensurepath` and open a new terminal.

## Examples
Convert an image with the default settings. The result is saved as `generated.png`:
```sh
catppify wallpaper.png
```
Use the light theme and choose the name of the result:
```sh
catppify wallpaper.png -p latte -o wallpaper-latte.png
```
Make skies and gradients look smooth instead of blocky:
```sh
catppify wallpaper.png --smooth
```
Run `catppify -h` to see all options.
