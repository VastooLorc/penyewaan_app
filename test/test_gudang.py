import unittest

from models import Gudang, Peralatan


class TestGudang(unittest.TestCase):
    def setUp(self):
        self.gudang = Gudang("Test")
        self.gudang.simpan(Peralatan("Matras", 100_000, 5_000), 10)

    def test_ambil_dan_kembalikan(self):
        self.gudang.ambil("Matras", 4)
        self.assertEqual(self.gudang.cek_stok("Matras"), 6)
        self.gudang.kembalikan("Matras", 4)
        self.assertEqual(self.gudang.cek_stok("Matras"), 10)

    def test_stok_tidak_cukup(self):
        with self.assertRaises(ValueError):
            self.gudang.ambil("Matras", 99)

    def test_alat_tidak_ada(self):
        with self.assertRaises(ValueError):
            self.gudang.ambil("Kapak", 1)


if __name__ == "__main__":
    unittest.main()
