from utils.validasi import valid_jumlah


class Gudang:
    def __init__(self, nama):
        self.nama = nama
        self.stok = {}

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
        if not valid_jumlah(jml):
            raise ValueError("Jumlah harus lebih dari 0")
        if peralatan.nama in self.stok:
            self.stok[peralatan.nama]["jumlah"] += jml
        else:
            self.stok[peralatan.nama] = {"peralatan": peralatan, "jumlah": jml}

    def ambil(self, nama, jml):
        if not valid_jumlah(jml):
            raise ValueError("Jumlah harus lebih dari 0")
        if self.cek_stok(nama) < jml:
            raise ValueError(f"Stok {nama} tidak cukup")
        self.stok[nama]["jumlah"] -= jml
        return self.stok[nama]["peralatan"]

    def kembalikan(self, nama, jml):
        if not valid_jumlah(jml):
            raise ValueError("Jumlah harus lebih dari 0")
        self.cari(nama)
        self.stok[nama]["jumlah"] += jml
