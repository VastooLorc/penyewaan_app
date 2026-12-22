import unittest

from models import Gudang, Peralatan
from models.rekomendasi import Rekomendasi, jumlah_kelompok


class TestRekomendasi(unittest.TestCase):
    def setUp(self):
        self.gudang = Gudang("Test")
        for nama, sewa, stok in [
            ("Tenda", 40_000, 5), ("Sleeping bag", 15_000, 10),
            ("Matras", 5_000, 10), ("Carrier", 25_000, 10),
            ("Headlamp", 8_000, 10), ("Kompor kotak", 10_000, 5),
            ("Cooking set", 12_000, 1),
        ]:
            self.gudang.simpan(Peralatan(nama, sewa * 10, sewa), stok)
        self.rek = Rekomendasi(self.gudang)

    def _jumlah(self, hasil):
        return {i.nama: i.dibutuhkan for i in hasil.items}

    def test_jumlah_kelompok(self):
        self.assertEqual([jumlah_kelompok(n) for n in (1, 4, 5, 8, 9)], [1, 1, 2, 2, 3])

    def test_1_sampai_4_orang(self):
        for n in (1, 3, 4):
            j = self._jumlah(self.rek.rekomendasikan(n))
            self.assertEqual(j["Tenda"], 1)
            self.assertEqual(j["Kompor kotak"], 1)
            self.assertEqual(j["Cooking set"], 1)
            self.assertEqual(j["Sleeping bag"], n)

    def test_5_orang_tenda_jadi_2(self):
        j = self._jumlah(self.rek.rekomendasikan(5))
        self.assertEqual(j["Tenda"], 2)
        self.assertEqual(j["Sleeping bag"], 5)

    def test_stok_tidak_cukup_dibatasi(self):
        hasil = self.rek.rekomendasikan(8)      # butuh 2 cooking set, stok 1
        cook = [i for i in hasil.items if i.nama == "Cooking set"][0]
        self.assertEqual((cook.dibutuhkan, cook.disarankan, cook.kurang), (2, 1, 1))
        self.assertFalse(hasil.stok_cukup)

    def test_total_dan_pesanan(self):
        hasil = self.rek.rekomendasikan(2, durasi_hari=3)
        # tenda 1x40k + sleeping bag 2x15k + matras 2x5k + carrier 2x25k
        # + headlamp 2x8k + kompor 1x10k + cooking 1x12k = 168k per hari
        self.assertEqual(hasil.total, 168_000 * 3)
        self.assertIn(("Tenda", 1, 3), hasil.ke_pesanan())

    def test_paket_lengkap_alat_tak_ada_di_gudang(self):
        hasil = self.rek.rekomendasikan(2, paket="Lengkap")
        jacket = [i for i in hasil.items if i.nama == "Jacket"][0]
        self.assertEqual(jacket.tersedia, 0)
        self.assertNotIn("Jacket", [p[0] for p in hasil.ke_pesanan()])

    def test_input_tidak_valid(self):
        for args in [(0,), (-1,), (2, 0), (2, 1, "Mewah")]:
            with self.assertRaises(ValueError):
                self.rek.rekomendasikan(*args)


if __name__ == "__main__":
    unittest.main()