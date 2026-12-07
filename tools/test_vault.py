import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vault


class VaultTests(unittest.TestCase):
    def test_round_trip_text_and_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, out, v = Path(tmp, "src"), Path(tmp, "out"), Path(tmp, "vault.json")
            (src / "data").mkdir(parents=True)
            (src / "data" / "pipeline.json").write_text('{"sites": ["Müşteri"]}')
            (src / "shot.webp").write_bytes(bytes(range(256)))
            vault.seal("pw-1", src, v)
            self.assertNotIn("sites", v.read_text())
            self.assertEqual(vault.unseal("pw-1", out, v), 2)
            self.assertEqual((out / "data" / "pipeline.json").read_text(), '{"sites": ["Müşteri"]}')
            self.assertEqual((out / "shot.webp").read_bytes(), bytes(range(256)))

    def test_wrong_password_fails(self):
        box = vault.encrypt(b"secret", "right")
        with self.assertRaises(ValueError):
            vault.decrypt(box, "wrong")
        self.assertEqual(vault.decrypt(box, "right"), b"secret")


if __name__ == "__main__":
    unittest.main()
