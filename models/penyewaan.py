from dataclasses import asdict


class Penyewaan:
    jumlah_dibuat = 0

    def __init__(self, nomor, pelanggan):
        self.nomor = nomor
        self.pelanggan = pelanggan
        self._items = []

    @classmethod
    def baru(cls, pelanggan):
        cls.jumlah_dibuat += 1
        nomor = f"SW{cls.jumlah_dibuat:03d}"
        return cls(nomor, pelanggan)

    @property
    def items(self):
        return list(self._items)

    @property
    def total(self):
        total = 0
        for item in self._items:
            total += item.subtotal()
        return total

    def tambah(self, item):
        self._items.append(item)

    def ke_dict(self):
        return {
            "nomor": self.nomor,
            "pelanggan": asdict(self.pelanggan),
            "items": [item.ke_dict() for item in self._items],
            "total": self.total,
        }
