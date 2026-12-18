"""Measure translation, illumination and focus in a fixed reference-target ROI."""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from statistics import mean, pvariance

from .common import digest, metric, number, read_json, report, table, text, write_json
from .images import GrayImage, read_image, write_png


@dataclass(frozen=True)
class Policy:
    search_px: int
    sample_step: int
    max_shift_px: float
    max_brightness_delta: float
    min_focus_ratio: float
    max_clipping_increase: float
    min_correlation: float
    min_peak_margin: float

    @classmethod
    def load(cls, data: dict) -> Policy:
        ints = {}
        for name in ("search_px", "sample_step"):
            value = number(data[name], name, 1, 64)
            if not value.is_integer():
                raise ValueError(f"{name} must be integer")
            ints[name] = int(value)
        return cls(
            **ints,
            max_shift_px=number(data["max_shift_px"], "max_shift_px"),
            max_brightness_delta=number(
                data["max_brightness_delta"], "max_brightness_delta", 0, 255
            ),
            min_focus_ratio=number(data["min_focus_ratio"], "min_focus_ratio", 0, 1),
            max_clipping_increase=number(
                data["max_clipping_increase"], "max_clipping_increase", 0, 1
            ),
            min_correlation=number(data["min_correlation"], "min_correlation", 0, 1),
            min_peak_margin=number(data["min_peak_margin"], "min_peak_margin", 0, 1),
        )


def correlation(a: list[int], b: list[int]) -> float | None:
    am, bm = mean(a), mean(b)
    av = [v - am for v in a]
    bv = [v - bm for v in b]
    scale = math.sqrt(sum(v * v for v in av) * sum(v * v for v in bv))
    if scale == 0:
        return None
    return max(-1.0, min(1.0, sum(x * y for x, y in zip(av, bv)) / scale))


def focus(image: GrayImage, coords: list[tuple[int, int]], dx=0, dy=0) -> float:
    values = []
    for x, y in coords:
        x, y = x + dx, y + dy
        values.append(
            4 * image.at(x, y)
            - image.at(x - 1, y)
            - image.at(x + 1, y)
            - image.at(x, y - 1)
            - image.at(x, y + 1)
        )
    return pvariance(values)


def measure(reference: GrayImage, current: GrayImage, policy: Policy) -> dict:
    if (reference.width, reference.height) != (current.width, current.height):
        raise ValueError("reference and capture dimensions must match")
    pad = policy.search_px + 1
    if min(reference.width, reference.height) < 2 * pad + 8:
        raise ValueError("image is too small for the configured search region")
    coords = [
        (x, y)
        for y in range(pad, reference.height - pad, policy.sample_step)
        for x in range(pad, reference.width - pad, policy.sample_step)
    ]
    if len(coords) < 25:
        raise ValueError("too few registration samples")
    anchor = [reference.at(x, y) for x, y in coords]
    variance = focus(reference, coords)
    if pvariance(anchor) < 1 or variance < 1:
        return {
            "decision": "REVIEW",
            "findings": ["reference_lacks_texture"],
            "metrics": {},
        }
    candidates = []
    for dy in range(-policy.search_px, policy.search_px + 1):
        for dx in range(-policy.search_px, policy.search_px + 1):
            values = [current.at(x + dx, y + dy) for x, y in coords]
            score = correlation(anchor, values)
            if score is not None:
                candidates.append((score, dx, dy))
    if not candidates:
        return {
            "decision": "REVIEW",
            "findings": ["registration_unobservable"],
            "metrics": {},
        }
    candidates.sort(key=lambda c: (-c[0], abs(c[1]) + abs(c[2]), c[1], c[2]))
    corr, dx, dy = candidates[0]
    # Adjacent peaks from subpixel blur do not establish an independent match.
    alternative = next(
        (v[0] for v in candidates[1:] if max(abs(v[1] - dx), abs(v[2] - dy)) > 1), -1
    )
    margin = corr - alternative
    shift = math.hypot(dx, dy)
    aligned = [current.at(x + dx, y + dy) for x, y in coords]
    brightness = mean(aligned) - mean(anchor)

    def clipped(samples):
        return sum(v <= 4 or v >= 251 for v in samples) / len(samples)

    clipping = clipped(aligned) - clipped(anchor)
    ratio = focus(current, coords, dx, dy) / variance
    metrics = {
        "dx_px": dx,
        "dy_px": dy,
        "shift_px": shift,
        "correlation": corr,
        "peak_margin": margin,
        "brightness_delta": brightness,
        "focus_ratio": ratio,
        "clipping_increase": clipping,
        "reference_focus": variance,
        "samples": len(coords),
    }
    flags = []
    reliable = (
        corr >= policy.min_correlation
        and margin >= policy.min_peak_margin
        and max(abs(dx), abs(dy)) < policy.search_px
    )
    if not reliable:
        flags.append("registration_uncertain")
    if reliable and shift > policy.max_shift_px:
        flags.append("camera_shift")
    if abs(brightness) > policy.max_brightness_delta:
        flags.append("illumination_change")
    if ratio < policy.min_focus_ratio:
        flags.append("focus_degradation")
    if clipping > policy.max_clipping_increase:
        flags.append("clipping_increase")
    return {
        "decision": "REVIEW" if flags else "PASS",
        "findings": flags,
        "metrics": metrics,
    }


def check(
    reference_path: Path, capture_path: Path, policy_path: Path, output: Path
) -> dict:
    reference, current = read_image(reference_path), read_image(capture_path)
    data = read_json(policy_path)
    result = {
        "schema_version": 1,
        "policy": data,
        **measure(reference, current, Policy.load(data)),
        "inputs": {
            "reference": digest(reference_path),
            "capture": digest(capture_path),
            "policy": digest(policy_path),
        },
    }
    write_json(output / "check.json", result)
    write_png(output / "reference.png", reference)
    write_png(output / "capture.png", current)
    m = result["metrics"]
    body = (
        '<div class="metrics">'
        + metric("Decision", result["decision"])
        + metric("Shift", f"{m.get('shift_px', 'n/a'):.2f} px" if m else "n/a")
        + metric("Focus ratio", f"{m['focus_ratio']:.2f}" if m else "n/a")
        + metric("Brightness change", f"{m['brightness_delta']:+.1f}" if m else "n/a")
        + "</div>"
    )
    body += '<h2>Reference and capture</h2><div style="display:flex;gap:16px;flex-wrap:wrap"><figure><img src="reference.png" alt="Reference target" style="width:min(320px,100%);image-rendering:pixelated"><figcaption>Reference</figcaption></figure><figure><img src="capture.png" alt="Current capture" style="width:min(320px,100%);image-rendering:pixelated"><figcaption>Current capture</figcaption></figure></div>'
    body += "<h2>Findings</h2>" + (
        "<ul>" + "".join(f"<li>{text(v)}</li>" for v in result["findings"]) + "</ul>"
        if result["findings"]
        else "<p>All configured checks passed.</p>"
    )
    body += "<h2>Measurements</h2>" + table(
        ["Metric", "Value"], [[k, round(v, 5)] for k, v in m.items()]
    )
    body += "<p>Positive dx means target content moved right in the capture. Lighting and focus are measured on aligned samples; inspect unreliable registrations manually.</p>"
    report(
        output / "index.html",
        "Camera Shift Check",
        "Camera station health",
        "Fixed reference target · local grayscale measurement",
        body,
    )
    return result
