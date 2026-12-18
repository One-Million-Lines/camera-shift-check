"""Generate a textured reference target and controlled perturbations."""

import random
from pathlib import Path

from .check import check
from .common import write_json
from .images import GrayImage, write_pgm

POLICY = {
    "search_px": 6,
    "sample_step": 2,
    "max_shift_px": 1.5,
    "max_brightness_delta": 18,
    "min_focus_ratio": 0.55,
    "max_clipping_increase": 0.06,
    "min_correlation": 0.62,
    "min_peak_margin": 0.025,
}


def target() -> GrayImage:
    rng = random.Random(814)
    w, h = 80, 64
    pixels = [80] * (w * h)
    for _ in range(25):
        x, y = rng.randrange(5, w - 12), rng.randrange(5, h - 12)
        ww, hh = rng.randrange(4, 13), rng.randrange(4, 13)
        val = rng.choice([25, 55, 140, 195, 230])
        for yy in range(y, y + hh):
            for xx in range(x, x + ww):
                pixels[yy * w + xx] = val
    return GrayImage(w, h, bytes(pixels))


def transform(image: GrayImage, dx=0, dy=0, light=0, blur=0) -> GrayImage:
    w, h = image.width, image.height
    shifted = GrayImage(
        w,
        h,
        bytes(
            max(
                0,
                min(
                    255,
                    (
                        image.at(x - dx, y - dy)
                        if 0 <= x - dx < w and 0 <= y - dy < h
                        else 80
                    )
                    + light,
                ),
            )
            for y in range(h)
            for x in range(w)
        ),
    )
    if blur:
        return GrayImage(
            w,
            h,
            bytes(
                round(
                    sum(
                        shifted.at(xx, yy)
                        for yy in range(max(0, y - blur), min(h, y + blur + 1))
                        for xx in range(max(0, x - blur), min(w, x + blur + 1))
                    )
                    / (
                        (min(h, y + blur + 1) - max(0, y - blur))
                        * (min(w, x + blur + 1) - max(0, x - blur))
                    )
                )
                for y in range(h)
                for x in range(w)
            ),
        )
    return shifted


def demo(output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    reference = target()
    write_pgm(output / "reference.pgm", reference)
    write_json(output / "policy.json", POLICY)
    results = {}
    for name, capture in {
        "healthy": transform(reference),
        "shift": transform(reference, dx=3, dy=-2),
        "dim": transform(reference, light=-31),
        "blur": transform(reference, blur=2),
        "glare": transform(reference, light=90),
    }.items():
        path = output / (name + ".pgm")
        write_pgm(path, capture)
        results[name] = check(
            output / "reference.pgm", path, output / "policy.json", output / name
        )
    write_json(output / "summary.json", results)
    return results
