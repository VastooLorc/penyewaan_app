import unittest

from models import Peralatan, PeralatanTidur


class TestPeralatan(unittest.TestCase):
    def setUp(self):
        self.alat = Peralatan("Sleeping bag", 250_000, 15_000)

    def test_hitung_sewa(self):
        self.assertEqual(self.alat.hitung_sewa(3), 45_000)

    def test_denda(self):
        self.assertEqual(self.alat.denda_rusak(95), 237_500)
        self.assertEqual(self.alat.denda_hilang(100), 250_000)
        self.assertEqual(self.alat.denda_telat(1, 75), 11_250)

    def test_harga_sewa_tidak_boleh_nol(self):
        with self.assertRaises(ValueError):
            Peralatan("X", 1000, 0)

    def test_kategori_turunan(self):
        self.assertEqual(Peralatan("X", 1000, 100).kategori, "Umum")
        self.assertEqual(PeralatanTidur("Tenda", 800_000, 40_000).kategori, "Tidur")


if __name__ == "__main__":
    unittest.main()
