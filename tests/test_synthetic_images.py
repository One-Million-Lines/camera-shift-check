"""Calibrated pixel displacement is recovered from committed target frames."""

import json
import unittest
from pathlib import Path

from camera_shift_check.check import Policy, measure
from camera_shift_check.images import read_image

ROOT = Path(__file__).resolve().parents[1] / "examples/synthetic_images"


class CalibrationImageTests(unittest.TestCase):
    def test_reference_target_perturbations(self):
        reference = read_image(ROOT / "reference.png")
        policy = Policy.load(json.loads((ROOT / "policy.json").read_text()))
        for case in json.loads((ROOT / "manifest.json").read_text()):
            with self.subTest(file=case["file"]):
                result = measure(reference, read_image(ROOT / case["file"]), policy)
                self.assertEqual(result["decision"], case["decision"])
                if case["finding"]:
                    self.assertIn(case["finding"], result["findings"])
                if case["dx_px"] is not None:
                    self.assertEqual(
                        (result["metrics"]["dx_px"], result["metrics"]["dy_px"]),
                        (case["dx_px"], case["dy_px"]),
                    )


if __name__ == "__main__":
    unittest.main()
