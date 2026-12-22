class Peralatan:
    kategori = "Umum"

    def __init__(self, nama, harga_barang, harga_sewa, kode=None):
        self.kode = kode
        self.nama = nama
        self.harga_barang = harga_barang
        self.harga_sewa = harga_sewa

    @property
    def harga_sewa(self):
        return self._harga_sewa

    @harga_sewa.setter
    def harga_sewa(self, nilai):
        if nilai <= 0:
            raise ValueError("Harga sewa harus lebih dari 0")
        self._harga_sewa = nilai

    def hitung_sewa(self, hari):
        return self.harga_sewa * hari

    def denda_rusak(self, persen):
        return self.harga_barang * persen / 100

    def denda_hilang(self, persen):
        return self.harga_barang * persen / 100

    def denda_telat(self, hari, persen):
        return self.harga_sewa * hari * persen / 100

    def __str__(self):
        return self.nama


class PeralatanTidur(Peralatan):
    kategori = "Tidur"


class PeralatanMasak(Peralatan):
    kategori = "Masak"


class PeralatanPendakian(Peralatan):
    kategori = "Pendakian"
