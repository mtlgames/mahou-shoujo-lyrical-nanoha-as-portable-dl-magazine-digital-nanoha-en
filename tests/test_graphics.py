"""The redrawn images and the staff credits. The movie itself is checked by `tools/staff.py check` (it is slow to encode)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import gfx  # noqa: E402
import staff  # noqa: E402


class Graphics(unittest.TestCase):
    def test_images(self):
        self.assertEqual({p.stem for p in gfx.GFX.glob("*.png")}, set(gfx.DRAW))
        for name, found in gfx.all_problems().items():
            with self.subTest(name):
                self.assertEqual(found, [])

    def test_credits_fit(self):
        self.assertEqual(staff.layout_problems(), [])


if __name__ == "__main__":
    unittest.main()
