from datetime import datetime

from models import ItemSewa, Penyewaan
from utils import file_txt
from utils.format_uang import rupiah


class LayananPenyewaan:
    def __init__(self, gudang, persen_denda, file_log=None):
        self.gudang = gudang
        self.persen_denda = persen_denda
        self.file_log = file_log

    def _catat(self, jenis, penyewaan, nominal):
        """Tulis satu baris log ke file TXT (mode "a"), jika file_log diisi."""
        if self.file_log is None:
            return
        waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        baris = f"{waktu} | {jenis} | {penyewaan.nomor} | {penyewaan.pelanggan.nama} | {rupiah(nominal)}"
        file_txt.tambah_baris(self.file_log, baris)

    def sewa(self, pelanggan, pesanan):
        daftar_item = []
        for nama, jumlah, durasi in pesanan:
            peralatan = self.gudang.cari(nama)
            item = ItemSewa(peralatan, jumlah, durasi)
            if self.gudang.cek_stok(nama) < jumlah:
                raise ValueError(f"Stok {nama} tidak cukup")
            daftar_item.append(item)

        penyewaan = Penyewaan.baru(pelanggan)
        for item in daftar_item:
            self.gudang.ambil(item.peralatan.nama, item.jumlah)
            penyewaan.tambah(item)
        self._catat("SEWA", penyewaan, penyewaan.total)
        return penyewaan

    def denda_telat(self, penyewaan, hari_telat):
        if hari_telat <= 0:
            return 0
        total = 0
        for item in penyewaan.items:
            denda = item.peralatan.denda_telat(hari_telat, self.persen_denda["telat"])
            total += denda * item.jumlah
        return total

    def kembalikan(self, penyewaan, hari_telat=0, rusak=None, hilang=None):
        if rusak is None:
            rusak = {}
        if hilang is None:
            hilang = {}

        denda_rusak = 0
        denda_hilang = 0

        for item in penyewaan.items:
            nama = item.peralatan.nama
            jml_rusak = rusak.get(nama, 0)
            jml_hilang = hilang.get(nama, 0)

            if jml_rusak + jml_hilang > item.jumlah:
                raise ValueError(f"Jumlah rusak dan hilang {nama} melebihi yang disewa")

            denda_rusak += item.peralatan.denda_rusak(self.persen_denda["rusak"]) * jml_rusak
            denda_hilang += item.peralatan.denda_hilang(self.persen_denda["hilang"]) * jml_hilang

            jml_kembali = item.jumlah - jml_hilang
            if jml_kembali > 0:
                self.gudang.kembalikan(nama, jml_kembali)

        denda_telat = self.denda_telat(penyewaan, hari_telat)
        total_denda = denda_rusak + denda_hilang + denda_telat

        self._catat("KEMBALI", penyewaan, penyewaan.total + total_denda)

        return {
            "biaya_sewa": penyewaan.total,
            "denda_rusak": denda_rusak,
            "denda_hilang": denda_hilang,
            "denda_telat": denda_telat,
            "total_denda": total_denda,
            "total_bayar": penyewaan.total + total_denda,
        }
