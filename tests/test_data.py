
from data.stok_persewaan import PERSEN_DENDA, isi_gudang
from models import Gudang 
import unittest


class TestDataStok(unittest.TestCase):
    def setUp(self):
        self.gudang = Gudang("Test")
        isi_gudang(self.gudang)

    def test_jumlah_jenis_dan_total_stok(self):
        self.assertEqual(self.gudang.total_jenis, 14)
        self.assertEqual(self.gudang.total_stok, 455)

    def test_denda_sesuai_excel(self):
        tenda = self.gudang.cari("Tenda")
        self.assertEqual(tenda.denda_rusak(PERSEN_DENDA["rusak"]), 760_000)
        self.assertEqual(tenda.denda_telat(1, PERSEN_DENDA["telat"]), 30_000)
        carrier = self.gudang.cari("Carrier")
        self.assertEqual(carrier.denda_telat(1, PERSEN_DENDA["telat"]), 18_750)


if __name__ == "__main__":
    unittest.main()
