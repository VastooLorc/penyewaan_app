from utils.validasi import valid_hari, valid_jumlah


class ItemSewa:
    def __init__(self, peralatan, jumlah, durasi_hari):
        if not valid_jumlah(jumlah):
            raise ValueError("Jumlah harus lebih dari 0")
        if not valid_hari(durasi_hari):
            raise ValueError("Durasi hari harus lebih dari 0")
        self.peralatan = peralatan
        self.jumlah = jumlah
        self.durasi_hari = durasi_hari
        self.harga = peralatan.hitung_sewa(durasi_hari)

    def subtotal(self):
        return self.harga * self.jumlah

    def ke_dict(self):
        return {
            "nama": self.peralatan.nama,
            "jumlah": self.jumlah,
            "durasi_hari": self.durasi_hari,
            "harga": self.harga,
            "subtotal": self.subtotal(),
        }

    def __str__(self):
        return f"{self.peralatan} x{self.jumlah} ({self.durasi_hari} hari)"



