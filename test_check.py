from pathlib import Path
import tempfile
import unittest
import numpy as np
from compare import compare, fixture, read_hex


class Check(unittest.TestCase):
    def test_padding(self):
        a = fixture()
        self.assertEqual(a.shape, (41, 256))
        self.assertEqual(a.dtype, np.float32)
        self.assertTrue(np.all(a[-1] == 0.))
        self.assertLess(np.max(np.abs(a)), 0.5)

    def test_reject_shift(self):
        v = read_hex(Path(__file__).with_name("output.hex"))
        compare(v, v)
        with self.assertRaises(ValueError):
            compare(np.roll(v, 1), v)

    def test_reject_corruption(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)/'stream.hex'
            for invalid in ('', 'q0000000\n', '7fc00000\n', '123456789\n', '7f800000\n'):
                p.write_text('00000000\n'*10495+invalid)
                with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                    read_hex(p)


if __name__ == '__main__':
    unittest.main()
