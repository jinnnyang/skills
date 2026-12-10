import sys
import unittest
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import uiloc

FIX = ROOT / "fixtures"


def scaled(name, fx, fy):
    img = uiloc.read_gray(FIX / name)
    return cv2.resize(img, None, fx=fx, fy=fy,
                      interpolation=cv2.INTER_AREA if fx < 1 else cv2.INTER_CUBIC)


class LayoutTests(unittest.TestCase):
    def test_scale_08(self):
        anchor, scale, err = uiloc.calibrate(scaled("trade_preview.png", 0.8, 0.8))
        self.assertAlmostEqual(scale, 0.8, delta=0.02)
        self.assertLess(err, 4.0)

    def test_scale_125(self):
        anchor, scale, err = uiloc.calibrate(scaled("trade_preview.png", 1.25, 1.25))
        self.assertAlmostEqual(scale, 1.25, delta=0.02)
        self.assertLess(err, 4.0)

    def test_verify_fast_path(self):
        img = uiloc.read_gray(FIX / "trade_preview.png")
        anchor, scale, _ = uiloc.calibrate(img)
        self.assertTrue(uiloc.verify(img, anchor, scale))
        shifted = np.roll(img, 40, axis=1)
        self.assertIsNone(uiloc.verify(shifted, anchor, scale))

    def test_nonuniform_rejected(self):
        with self.assertRaises(uiloc.LayoutMismatch):
            uiloc.calibrate(scaled("trade_preview.png", 0.9, 1.1))

    def test_crop_window_shadow(self):
        import layout
        img = np.zeros((100, 120), dtype=np.uint8)
        img[10:90, 20:100] = 255
        crop = layout._crop_window(img, (80, 80), 1.0)
        self.assertEqual(crop.shape, (80, 80))
        self.assertTrue((crop == 255).all())

    def test_crop_window_retina(self):
        import layout
        img = np.full((160, 160), 200, dtype=np.uint8)
        crop = layout._crop_window(img, (80, 80), 2.0)
        self.assertEqual(crop.shape, (80, 80))
        self.assertTrue((crop == 200).all())


if __name__ == "__main__":
    unittest.main()
