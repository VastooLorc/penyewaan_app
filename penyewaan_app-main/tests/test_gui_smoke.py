"""Uji asap GUI dengan tkinter palsu (lihat stub_tk.py untuk batasannya).

Dilewati otomatis bila tkinter ASLI tersedia? Tidak: stub selalu dipakai agar hasilnya
konsisten di semua mesin dan tidak butuh layar."""
import os
import sys
import unittest
from datetime import date

from tests import stub_tk

stub_tk.pasang()
from tampilan import komponen                                   # noqa: E402  (setelah stub dipasang)
import tampilan.admin.app as app_admin                          # noqa: E402
import tampilan.admin.inventaris as inv_admin                   # noqa: E402
import tampilan.admin.login                                     # noqa: E402
import tampilan.admin.transaksi as trx_admin                    # noqa: E402
import tampilan.pelanggan.app as app_pel                        # noqa: E402
from tests.helpers import LingkunganUji, besok                  # noqa: E402


def sinkron(widget, kerja, sukses, gagal=None, sela=40):
    """Ganti jalankan_latar dengan versi sinkron agar alur bisa diuji berurutan."""
    try:
        hasil = kerja()
    except Exception as err:
        (gagal or komponen.tampilkan_galat)(err)
        return
    sukses(hasil)


for nama, modul in list(sys.modules.items()):
    if nama.startswith("tampilan") and hasattr(modul, "jalankan_latar"):
        modul.jalankan_latar = sinkron


class SmokeGUI(unittest.TestCase):
    def setUp(self):
        stub_tk.PESAN.clear()
        stub_tk.JAWABAN["askyesno"] = True
        self.env = LingkunganUji()
        self.toko, self.auth = self.env.buka()
        from PIL import Image
        self.foto = os.path.join(self.env.tmp.name, "f.png")
        Image.new("RGB", (400, 300), "blue").save(self.foto)

    def tearDown(self):
        self.env.bersihkan()

    def tidak_ada_error(self):
        galat = [p for p in stub_tk.PESAN if p[0] == "showerror"]
        self.assertEqual(galat, [], galat)

    def pesan(self, jenis):
        return [p for p in stub_tk.PESAN if p[0] == jenis]

    def test_alur_pelanggan_lengkap(self):
        app = app_pel.AplikasiPelanggan(self.toko, self.auth)
        login = app.layar
        # registrasi lalu login
        login.v_nama.set("Citra Dewi")
        login.v_hp2.set("081355550001")
        login.v_pw2.set("rahasia1")
        login.v_pw3.set("rahasia2")
        login._daftar()
        self.assertIn("tidak sama", login.v_pesan_daftar.get())
        login.v_pw3.set("rahasia1")
        login._daftar()
        self.assertEqual(self.pesan("showinfo")[0][1], "Registrasi berhasil")
        login.v_pw.set("salah")
        login._masuk()
        self.assertIn("salah", login.v_pesan_masuk.get())
        login.v_pw.set("rahasia1")
        login._masuk()
        b = app.layar
        self.assertIsInstance(b, app_pel.Beranda)
        self.assertEqual(b.sesi.nama, "Citra Dewi")

        # rekomendasi -> kartu & keranjang
        rek = b.halaman["rekomendasi"]
        rek.v_orang.set("5")
        rek.tampilkan()
        self.assertEqual(len(rek.grid_kartu._kartu), 7)
        rek.ke_keranjang()
        self.assertEqual(b.keranjang.items[self.kode("Tenda")], 2)
        self.assertEqual(b._aktif, "keranjang")

        # katalog: cari/filter & tambah
        kat = b.halaman["katalog"]
        b.tampilkan("katalog")
        self.assertEqual(len(kat.grid_kartu._kartu), 14)
        kat.v_cari.set("hammock")
        kat.muat()
        self.assertEqual(len(kat.grid_kartu._kartu), 1)
        kartu = kat.grid_kartu._kartu[0]
        kartu.v_jumlah.set("3")
        kartu.tombol.kw["command"]()
        self.assertEqual(b.keranjang.items[self.kode("Hammock")], 3)
        kartu.v_jumlah.set("99")
        kartu.tombol.kw["command"]()
        self.assertTrue(self.pesan("showwarning"))                 # melebihi stok ditolak

        # keranjang: ubah jumlah, tanggal, konfirmasi
        b.tampilkan("keranjang")
        ker = b.halaman["keranjang"]
        ker.tabel.tree.selection_set(self.kode("Hammock"))
        ker.v_jumlah.set("1")
        ker._ubah()
        self.assertEqual(b.keranjang.items[self.kode("Hammock")], 1)
        ker.p_mulai.set(date.today())
        ker.p_kembali.set(besok(3))
        self.assertEqual(b.keranjang.durasi, 3)
        ker._konfirmasi()
        ker._konfirmasi()            # klik kedua tidak boleh membuat transaksi kedua
        aktif = self.toko.db.muat_aktif()
        self.assertEqual(len(aktif), 1)
        self.assertEqual(aktif[0]["pelanggan"]["no_hp"], "081355550001")
        self.assertEqual(b.keranjang.items, {})
        self.assertEqual(b._aktif, "transaksi")
        trx = b.halaman["transaksi"]
        self.assertEqual(len(trx.tabel.tree.rows), 1)
        trx.tabel.tree.selection_set(aktif[0]["nomor"])
        trx._detail()

        # profil
        b.tampilkan("profil")
        prof = b.halaman["profil"]
        prof.v_nama.set("Citra Dewi Lestari")
        prof._simpan()
        self.assertEqual(b.sesi.nama, "Citra Dewi Lestari")
        prof.v_lama.set("rahasia1"), prof.v_baru.set("baru1234"), prof.v_ulang.set("baru1234")
        prof._ubah_password()
        self.assertTrue(self.auth.login_pelanggan("081355550001", "baru1234"))
        b._logout()
        self.assertIsInstance(app.layar, app_pel.LayarLogin)
        self.tidak_ada_error()

    def kode(self, nama):
        return next(k["kode"] for k in self.toko.daftar_peralatan() if k["nama"] == nama)

    def test_alur_admin_lengkap(self):
        sesi = self.auth.registrasi("Ani Wijaya", "085611112222", "rahasia1")
        rec = self.toko.buat_transaksi(sesi, {self.kode("Tenda"): 2, self.kode("Carrier"): 1},
                                       date.today(), besok(2))
        app = app_admin.AplikasiAdmin(self.toko, self.auth)
        login = app.layar
        login.v_pw.set("salah")
        login._masuk()
        self.assertIn("salah", login.v_pesan.get())
        login.v_pw.set("admin123")
        login._masuk()
        dlg = app.layar if False else [w for w in app.children if isinstance(w, tampilan.admin.login.DialogUbahPasswordAdmin)][0]
        dlg.v[0].set("admin123"), dlg.v[1].set("adminbaru1"), dlg.v[2].set("adminbaru1")
        dlg._simpan()
        b = app.layar
        self.assertIsInstance(b, app_admin.BerandaAdmin)
        dasbor = b.halaman[0][1]
        self.assertEqual(dasbor.v["aktif"].get(), "1")
        self.assertEqual(dasbor.v["pelanggan"].get(), "1")
        dasbor._ekspor()

        # inventaris
        inv = b.halaman[1][1]
        inv.muat()
        self.assertEqual(len(inv.tabel.tree.rows), 14)
        form = inv_admin.FormPeralatan(inv, self.toko, app.foto, None, inv.muat)
        form.v["nama"].set("Trekking pole")
        form.v["ukuran"].set("120 cm")
        form.v["harga_barang"].set("200000"), form.v["harga_sewa"].set("15000"), form.v["stok"].set("7")
        form.foto_baru = self.foto
        form._simpan()
        self.assertEqual(len(inv.tabel.tree.rows), 15)
        inv.tabel.tree.selection_set("P015")
        inv._pratinjau()
        inv._ubah()
        inv._toggle()
        self.assertFalse(self.toko.katalog_peta()["P015"]["aktif"])
        inv._hapus()
        self.assertNotIn("P015", self.toko.katalog_peta())
        inv.tabel.tree.selection_set(self.kode("Tenda"))
        inv._hapus()                                   # ditolak: masih dipakai transaksi aktif
        self.assertIn(self.kode("Tenda"), self.toko.katalog_peta())

        # transaksi: proses pengembalian
        trx = b.halaman[2][1]
        trx.muat()
        trx.tabel.tree.selection_set(rec["nomor"])
        trx._detail()
        trx._proses()
        pd = [w for w in trx.children if isinstance(w, trx_admin.DialogPengembalian)][0]
        pd.p_tgl.set(besok(4))
        pd.v_rusak["Tenda"].set("1")
        pd._hitung()
        self.assertIn("Terlambat 2", pd.lbl_telat.kw["text"])
        pd._proses()
        self.assertEqual(self.toko.db.muat_aktif(), [])
        self.assertEqual(self.toko.transaksi_pelanggan(sesi, "Selesai")[0]["hari_telat"], 2)
        self.assertEqual({k["nama"]: k["stok"] for k in self.toko.daftar_peralatan()}["Tenda"], 19)

        # pelanggan
        pel = b.halaman[3][1]
        pel.muat()
        pel.tabel.tree.selection_set("085611112222")
        pel._riwayat()
        self.assertEqual(len(pel.tabel_riwayat.tree.rows), 1)
        pel._bukti() if pel.tabel_riwayat.terpilih() else None
        b._ubah_password()
        b._logout()
        self.assertIsInstance(app.layar, tampilan.admin.login.LayarLoginAdmin)
        self.tidak_ada_error()


if __name__ == "__main__":
    unittest.main()
