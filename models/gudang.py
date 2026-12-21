from utils.validasi import valid_jumlah


class Gudang:
    def __init__(self, nama):
        self.nama = nama
        self.stok = {}

    # ---- pemeriksaan (cukup ditulis sekali, dipakai berkali-kali) ----
    @staticmethod
    def _cek_jumlah(jumlah):
        if not valid_jumlah(jumlah):
            raise ValueError("Jumlah harus lebih dari 0")

    @staticmethod
    def _cek_stok_awal(jumlah):
        if not isinstance(jumlah, int) or jumlah < 0:
            raise ValueError("Stok tidak boleh negatif")

    @property
    def total_jenis(self):
        return len(self.stok)

    @property
    def total_stok(self):
        total = 0
        for isi in self.stok.values():
            total += isi["jumlah"]
        return total

    def cari(self, nama):
        if nama not in self.stok:
            raise ValueError(f"{nama} tidak ada di gudang")
        return self.stok[nama]["peralatan"]

    def cek_stok(self, nama):
        self.cari(nama)
        return self.stok[nama]["jumlah"]

    def simpan(self, peralatan, jml):
        self._cek_jumlah(jml)
        if peralatan.nama in self.stok:
            self.stok[peralatan.nama]["jumlah"] += jml
        else:
            self.stok[peralatan.nama] = {"peralatan": peralatan, "jumlah": jml}

    def ambil(self, nama, jml):
        self._cek_jumlah(jml)
        if self.cek_stok(nama) < jml:
            raise ValueError(f"Stok {nama} tidak cukup")
        self.stok[nama]["jumlah"] -= jml
        return self.stok[nama]["peralatan"]

    def kembalikan(self, nama, jml):
        self._cek_jumlah(jml)
        self.cari(nama)
        self.stok[nama]["jumlah"] += jml

    # ---- tambahan untuk manajemen inventaris (admin) ----
    def tambah_jenis(self, peralatan, jumlah=0):
        """Daftarkan jenis baru. Berbeda dengan simpan(), stok awal 0 diperbolehkan
        (barang yang habis tetap harus bisa dimuat ulang dari file)."""
        self._cek_stok_awal(jumlah)
        if peralatan.nama in self.stok:
            raise ValueError(f"{peralatan.nama} sudah ada di gudang")
        self.stok[peralatan.nama] = {"peralatan": peralatan, "jumlah": jumlah}

    def atur_stok(self, nama, jumlah):
        self.cari(nama)
        self._cek_stok_awal(jumlah)
        self.stok[nama]["jumlah"] = jumlah

    def ganti(self, nama_lama, peralatan_baru):
        """Ganti objek peralatan (mis. setelah diedit) dengan mempertahankan stok & urutan."""
        jumlah = self.cek_stok(nama_lama)
        if peralatan_baru.nama != nama_lama and peralatan_baru.nama in self.stok:
            raise ValueError(f"{peralatan_baru.nama} sudah ada di gudang")
        baru = {}
        for nama, isi in self.stok.items():
            if nama == nama_lama:
                baru[peralatan_baru.nama] = {"peralatan": peralatan_baru, "jumlah": jumlah}
            else:
                baru[nama] = isi
        self.stok = baru

    def hapus(self, nama):
        self.cari(nama)
        return self.stok.pop(nama)
