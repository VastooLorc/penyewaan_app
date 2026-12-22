import unittest

from models import Gudang, Pelanggan, Peralatan
from services import LayananPenyewaan

PERSEN = {"rusak": 95, "hilang": 100, "telat": 75}


class TestLayanan(unittest.TestCase):
    def setUp(self):
        self.gudang = Gudang("Test")
        self.gudang.simpan(Peralatan("Sleeping bag", 250_000, 15_000), 5)
        self.layanan = LayananPenyewaan(self.gudang, PERSEN)
        self.budi = Pelanggan("Budi", "0812", "KTP")

    def test_sewa_mengurangi_stok_dan_hitung_total(self):
        sewa = self.layanan.sewa(self.budi, [("Sleeping bag", 2, 3)])
        self.assertEqual(sewa.total, 90_000)
        self.assertEqual(self.gudang.cek_stok("Sleeping bag"), 3)

    def test_kembalikan_dengan_denda(self):
        sewa = self.layanan.sewa(self.budi, [("Sleeping bag", 2, 3)])
        hasil = self.layanan.kembalikan(
            sewa, hari_telat=2, rusak={"Sleeping bag": 1}, hilang={"Sleeping bag": 1}
        )
        self.assertEqual(hasil["denda_rusak"], 237_500)
        self.assertEqual(hasil["denda_hilang"], 250_000)
        self.assertEqual(hasil["denda_telat"], 45_000)
        self.assertEqual(self.gudang.cek_stok("Sleeping bag"), 4)

    def test_sewa_gagal_stok_dikembalikan(self):
        with self.assertRaises(ValueError):
            self.layanan.sewa(self.budi, [("Sleeping bag", 2, 3), ("Sleeping bag", 99, 3)])
        self.assertEqual(self.gudang.cek_stok("Sleeping bag"), 5)


if __name__ == "__main__":
    unittest.main()
