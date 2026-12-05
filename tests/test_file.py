import os
import tempfile
import unittest

from data.stok_persewaan import isi_gudang, muat_pelanggan
from models import Gudang, Pelanggan, Peralatan, Penyewaan, ItemSewa
from services import LayananPenyewaan, laporan
from utils import file_csv, file_json, file_txt
from utils.lokasi import path_data


class TestFileData(unittest.TestCase):
    """File data bawaan harus berisi minimal 10 data."""

    def test_peralatan_csv_minimal_10(self):
        df = file_csv.baca_csv(path_data("peralatan.csv"))
        self.assertGreaterEqual(len(df), 10)

    def test_pelanggan_json_minimal_10(self):
        self.assertGreaterEqual(len(muat_pelanggan(hanya_aktif=False)), 10)

    def test_aturan_txt_minimal_10_baris(self):
        baris = file_txt.baca_per_baris(path_data("aturan_sewa.txt"))
        self.assertGreaterEqual(len(baris), 10)

    def test_isi_gudang_dari_csv(self):
        gudang = Gudang("Test")
        isi_gudang(gudang)
        self.assertEqual(gudang.total_jenis, 14)
        self.assertEqual(gudang.total_stok, 455)
        self.assertEqual(gudang.cari("Tenda").kategori, "Tidur")
        self.assertEqual(gudang.cari("Tenda").kode, "P001")
        self.assertEqual(gudang.cari("Kursi lipat").kategori, "Umum")

    def test_pelanggan_aktif(self):
        self.assertEqual(len(muat_pelanggan()), 10)
        self.assertIsInstance(muat_pelanggan()[0], Pelanggan)

    def test_file_tidak_ada(self):
        with self.assertRaises(FileNotFoundError):
            isi_gudang(Gudang("Test"), "tidak_ada.csv")
        with self.assertRaises(FileNotFoundError):
            muat_pelanggan("tidak_ada.json")


class TestFileTxt(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "a.txt")

    def tearDown(self):
        self.tmp.cleanup()

    def test_tulis_ulang_menghapus_isi_lama(self):
        file_txt.tulis_ulang(self.path, ["a", "b", "c"])
        file_txt.tulis_ulang(self.path, ["x"])
        self.assertEqual(file_txt.baca_per_baris(self.path), ["x"])

    def test_tambah_baris_mempertahankan_isi_lama(self):
        file_txt.tulis_ulang(self.path, ["Monitor", "Kabel HDMI"])
        file_txt.tambah_baris(self.path, "Webcam")
        self.assertEqual(file_txt.baca_per_baris(self.path), ["Monitor", "Kabel HDMI", "Webcam"])

    def test_metode_baca(self):
        file_txt.tulis_ulang(self.path, ["Keyboard 12", "Mouse 30"])
        self.assertEqual(file_txt.baca_semua(self.path), "Keyboard 12\nMouse 30\n")
        self.assertEqual(file_txt.baca_awal(self.path, 5), "Keybo")
        self.assertEqual(file_txt.baca_judul(self.path), "Keyboard 12")
        self.assertEqual(file_txt.baca_baris(self.path), ["Keyboard 12\n", "Mouse 30\n"])

    def test_log_layanan(self):
        gudang = Gudang("Test")
        gudang.simpan(Peralatan("Matras", 80_000, 5_000), 10)
        layanan = LayananPenyewaan(gudang, {"rusak": 95, "hilang": 100, "telat": 75}, file_log=self.path)
        sewa = layanan.sewa(Pelanggan("Budi", "0812", "KTP"), [("Matras", 2, 1)])
        layanan.kembalikan(sewa)
        log = file_txt.baca_per_baris(self.path)
        self.assertEqual(len(log), 2)
        self.assertIn("SEWA | SW", log[0])
        self.assertIn("KEMBALI | SW", log[1])


class TestFileCsv(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "restok.csv")

    def tearDown(self):
        self.tmp.cleanup()

    def test_list_of_dictionaries(self):
        data = [{"kode": "K003", "nama": "Monitor 24 inch", "pesan": 10},
                {"kode": "K004", "nama": "Kabel HDMI, 2 m", "pesan": 20}]
        file_csv.simpan_csv(data, self.path)
        df = file_csv.baca_csv(self.path)
        self.assertEqual(df["nama"].tolist(), ["Monitor 24 inch", "Kabel HDMI, 2 m"])
        self.assertEqual(df["pesan"].sum(), 30)

    def test_dictionary_of_lists(self):
        data = {"kode": ["K003", "K004"], "pesan": [10, 20]}
        file_csv.simpan_csv(data, self.path)
        self.assertEqual(len(file_csv.baca_csv(self.path)), 2)

    def test_tanpa_kolom_index(self):
        file_csv.simpan_csv({"a": [1]}, self.path)
        self.assertEqual(file_txt.baca_baris(self.path)[0].strip(), "a")

    def test_laporan_stok_dan_restok(self):
        gudang = Gudang("Test")
        isi_gudang(gudang)
        self.assertEqual(laporan.simpan_laporan_stok(gudang, self.path), 14)
        df = file_csv.baca_csv(self.path)
        self.assertEqual(df["nilai_aset"].sum(), 123_600_000)
        self.assertGreaterEqual(laporan.simpan_restok(gudang, self.path), 10)

    def test_analisis_persediaan(self):
        hasil = laporan.analisis_persediaan(path_data("peralatan.csv"))
        self.assertEqual(hasil["nilai_persediaan"], 123_600_000)
        self.assertEqual(hasil["menipis"], ["Jacket", "Hammock", "Meja lipat"])


class TestFileJson(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "cabang.json")

    def tearDown(self):
        self.tmp.cleanup()

    def test_tulis_baca_tipe_json(self):
        data = {"gudang": "Gudang Cabang Malang",
                "barang": [{"kode": "K010", "stok": 0, "aktif": False, "diskon": None}]}
        file_json.simpan_json(data, self.path)
        self.assertEqual(file_json.muat_json(self.path), data)
        self.assertIn("false", file_txt.baca_semua(self.path))
        self.assertIn("null", file_txt.baca_semua(self.path))

    def test_dumps_loads(self):
        teks = file_json.ke_teks({"aktif": False, "diskon": None})
        self.assertIsInstance(teks, str)
        self.assertEqual(teks, '{"aktif": false, "diskon": null}')
        self.assertEqual(file_json.dari_teks(teks), {"aktif": False, "diskon": None})

    def test_penyewaan_ke_dict(self):
        alat = Peralatan("Matras", 80_000, 5_000)
        sewa = Penyewaan.baru(Pelanggan("Budi", "0812", "KTP"))
        sewa.tambah(ItemSewa(alat, 2, 3))
        d = sewa.ke_dict()
        self.assertEqual(d["total"], 30_000)
        self.assertEqual(d["pelanggan"]["nama"], "Budi")
        self.assertEqual(d["items"][0]["subtotal"], 30_000)
        file_json.simpan_json(d, self.path)
        self.assertEqual(file_json.muat_json(self.path), d)


if __name__ == "__main__":
    unittest.main()
