"""Small grayscale image primitives for local inspection; optional Pillow decoder."""

from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class GrayImage:
    width: int
    height: int
    pixels: bytes

    def __post_init__(self):
        if (
            self.width < 1
            or self.height < 1
            or len(self.pixels) != self.width * self.height
        ):
            raise ValueError("invalid image dimensions")

    def at(self, x: int, y: int) -> int:
        return self.pixels[y * self.width + x]

    def crop(self, x: int, y: int, width: int, height: int) -> GrayImage:
        if (
            min(x, y) < 0
            or min(width, height) < 1
            or x + width > self.width
            or y + height > self.height
        ):
            raise ValueError("crop lies outside image")
        return GrayImage(
            width,
            height,
            b"".join(
                self.pixels[row * self.width + x : row * self.width + x + width]
                for row in range(y, y + height)
            ),
        )


def read_image(path: Path) -> GrayImage:
    if path.suffix.lower() == ".pgm":
        with path.open("rb") as f:
            magic = f.readline().strip()
            dimensions = f.readline().strip().split()
            maximum = f.readline().strip()
            if magic != b"P5" or len(dimensions) != 2 or maximum != b"255":
                raise ValueError(
                    "expected binary P5 PGM with dimensions and maxval on separate lines"
                )
            width, height = map(int, dimensions)
            return GrayImage(width, height, f.read())
    try:
        from PIL import Image
    except ImportError as exc:
        raise ValueError(
            "install the images extra to read PNG/JPEG/TIFF: pip install '.[images]'"
        ) from exc
    with Image.open(path) as source:
        image = source.convert("L")
        return GrayImage(image.width, image.height, image.tobytes())


def write_pgm(path: Path, image: GrayImage) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(f"P5\n{image.width} {image.height}\n255\n".encode() + image.pixels)


def write_png(path: Path, image: GrayImage) -> None:
    """Write an 8-bit grayscale PNG without external dependencies."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        )

    header = struct.pack(">IIBBBBB", image.width, image.height, 8, 0, 0, 0, 0)
    scanlines = b"".join(
        b"\0" + image.pixels[y * image.width : (y + 1) * image.width]
        for y in range(image.height)
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(scanlines))
        + chunk(b"IEND", b"")
    )
