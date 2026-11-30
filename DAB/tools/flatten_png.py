"""Schematic PNGs are saved with a transparent background, which viewers show as black.
flatten(path) pastes the drawing onto solid white."""
from PIL import Image


def flatten(path):
    im = Image.open(path)
    if im.mode in ("RGBA", "LA"):
        bg = Image.new("RGB", im.size, "white")
        bg.paste(im, mask=im.getchannel("A"))
        bg.save(path)
