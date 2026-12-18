"""Render a fixed asymmetrical machine calibration target and controlled perturbations."""

import json
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parent / "synthetic_images"
W, H = 256, 192


def calibration_target():
    rng = random.Random(351)
    img = Image.new("L", (W, H))
    img.putdata(
        [
            max(0, min(255, round(101 + 15 * (x / W) + rng.gauss(0, 1.8))))
            for y in range(H)
            for x in range(W)
        ]
    )
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((21, 19, 235, 173), radius=7, fill=218, outline=55, width=3)
    # Asymmetric checker field with a black fiducial on one side.
    for y in range(7):
        for x in range(9):
            if (x + y) % 2 == 0:
                d.rectangle(
                    (39 + x * 13, 38 + y * 13, 51 + x * 13, 50 + y * 13), fill=36
                )
    d.rectangle((169, 36, 218, 86), fill=27)
    d.rectangle((177, 44, 210, 78), fill=237)
    for x, y in ((179, 47), (191, 59), (202, 48), (191, 69)):
        d.rectangle((x, y, x + 7, y + 7), fill=22)
    # Focus line pair target with decreasing stripe widths.
    for i, w in enumerate((5, 3, 2, 1)):
        for j in range(5):
            x = 172 + j * 2 * w
            d.rectangle((x, 105 + i * 12, x + w - 1, 111 + i * 12), fill=30)
    for x, y in ((33, 30), (225, 30), (33, 162), (225, 162)):
        d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=58, outline=12)
        d.line((x - 2, y, x + 2, y), fill=205, width=1)
    d.line((45, 150, 153, 150), fill=46, width=2)
    for x in range(45, 154, 9):
        d.line((x, 145, x, 155), fill=46, width=1)
    return img


def generate():
    ROOT.mkdir(parents=True, exist_ok=True)
    ref = calibration_target()
    shift = Image.new("L", ref.size, 110)
    shift.paste(ref, (5, -3))
    glare = ref.point(lambda p: min(255, int(p + 65)))
    samples = [
        ("reference", ref, "reference", None),
        ("healthy", ref.copy(), "PASS", None),
        ("shifted", shift, "REVIEW", "camera_shift"),
        (
            "dimmed",
            ImageEnhance.Brightness(ref).enhance(0.62),
            "REVIEW",
            "illumination_change",
        ),
        (
            "defocused",
            ref.filter(ImageFilter.GaussianBlur(2.0)),
            "REVIEW",
            "focus_degradation",
        ),
        ("overexposed", glare, "REVIEW", "clipping_increase"),
    ]
    manifest = []
    for name, img, state, flag in samples:
        filename = name + ".png"
        img.save(ROOT / filename)
        if state != "reference":
            manifest.append(
                {
                    "file": filename,
                    "decision": state,
                    "finding": flag,
                    "dx_px": 5 if name == "shifted" else None,
                    "dy_px": -3 if name == "shifted" else None,
                }
            )
    policy = {
        "search_px": 8,
        "sample_step": 3,
        "max_shift_px": 1.5,
        "max_brightness_delta": 18,
        "min_focus_ratio": 0.55,
        "max_clipping_increase": 0.06,
        "min_correlation": 0.60,
        "min_peak_margin": 0.02,
    }
    (ROOT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (ROOT / "policy.json").write_text(json.dumps(policy, indent=2) + "\n")


if __name__ == "__main__":
    generate()
