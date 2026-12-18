import tempfile
import unittest
from pathlib import Path

from camera_shift_check.check import Policy, measure
from camera_shift_check.demo import POLICY, demo, target, transform
from camera_shift_check.images import GrayImage, read_image


class CameraTests(unittest.TestCase):
    def setUp(self):
        self.ref = target()
        self.policy = Policy.load(POLICY)

    def test_healthy_and_translation(self):
        self.assertEqual(measure(self.ref, self.ref, self.policy)["decision"], "PASS")
        r = measure(self.ref, transform(self.ref, dx=3, dy=-2), self.policy)
        self.assertEqual((r["metrics"]["dx_px"], r["metrics"]["dy_px"]), (3, -2))
        self.assertIn("camera_shift", r["findings"])

    def test_light_and_focus(self):
        self.assertIn(
            "illumination_change",
            measure(self.ref, transform(self.ref, light=-31), self.policy)["findings"],
        )
        self.assertIn(
            "focus_degradation",
            measure(self.ref, transform(self.ref, blur=2), self.policy)["findings"],
        )

    def test_bad_registration_and_boundary(self):
        blank = GrayImage(80, 64, bytes([80]) * 80 * 64)
        self.assertEqual(measure(blank, blank, self.policy)["decision"], "REVIEW")
        self.assertIn(
            "registration_uncertain",
            measure(self.ref, transform(self.ref, dx=6), self.policy)["findings"],
        )

    def test_file_demo(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            result = demo(root)
            self.assertEqual(result["healthy"]["decision"], "PASS")
            self.assertTrue(
                all(
                    result[x]["decision"] == "REVIEW"
                    for x in ("shift", "dim", "blur", "glare")
                )
            )
            self.assertEqual(read_image(root / "reference.pgm"), self.ref)
            self.assertTrue((root / "shift/index.html").exists())


if __name__ == "__main__":
    unittest.main()
