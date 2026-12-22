"""Rekomendasi paket peralatan camping berdasarkan jumlah orang (rule-based).

Aturan dasar:
  - Alat "per orang"    : jumlahnya = jumlah orang        (sleeping bag, matras, carrier, ...)
  - Alat "per kelompok" : jumlahnya = ceil(orang / 4)     (tenda, kompor, cooking set, ...)

Contoh paket Standar:
    1 - 4 orang -> 1 tenda, 1 kompor, 1 cooking set + sleeping bag/matras/carrier/headlamp per orang
    5 - 8 orang -> 2 tenda, 2 kompor, 2 cooking set + ... per orang
    9 - 12 orang -> 3 tenda, dst.

Hasil rekomendasi langsung disesuaikan dengan stok yang ada di Gudang.
"""
import math
from dataclasses import dataclass, field

from utils.validasi import valid_hari, valid_jumlah

KAPASITAS_KELOMPOK = 4   # 1 tenda / kompor / cooking set untuk maksimal 4 orang

PER_ORANG = "orang"
PER_KELOMPOK = "kelompok"

# (nama alat di gudang, basis perhitungan). Nama harus sama persis dengan kolom
# "nama" di peralatan.csv.
_STANDAR = [
    ("Tenda", PER_KELOMPOK),
    ("Sleeping bag", PER_ORANG),
    ("Matras", PER_ORANG),
    ("Carrier", PER_ORANG),
    ("Headlamp", PER_ORANG),
    ("Kompor kotak", PER_KELOMPOK),
    ("Cooking set", PER_KELOMPOK),
]

_TAMBAHAN_LENGKAP = [
    ("Jacket", PER_ORANG),
    ("Sepatu", PER_ORANG),
    ("Tracking pool", PER_ORANG),
    ("Senter mini", PER_KELOMPOK),
]

PAKET = {
    "Standar": _STANDAR,
    "Lengkap": _STANDAR + _TAMBAHAN_LENGKAP,
}


def jumlah_kelompok(jumlah_orang, kapasitas=KAPASITAS_KELOMPOK):
    """1-4 orang -> 1, 5-8 orang -> 2, 9-12 orang -> 3, dst."""
    return math.ceil(jumlah_orang / kapasitas)


@dataclass
class ItemRekomendasi:
    nama: str
    kategori: str
    dibutuhkan: int      # jumlah ideal menurut aturan
    tersedia: int        # stok di gudang saat ini
    harga_sewa: int      # per hari per unit
    durasi_hari: int

    @property
    def disarankan(self):
        """Jumlah yang benar-benar bisa disewa (dibatasi stok)."""
        return min(self.dibutuhkan, self.tersedia)

    @property
    def kurang(self):
        return self.dibutuhkan - self.disarankan

    @property
    def cukup(self):
        return self.kurang == 0

    @property
    def subtotal(self):
        return self.harga_sewa * self.durasi_hari * self.disarankan


@dataclass
class HasilRekomendasi:
    jumlah_orang: int
    durasi_hari: int
    paket: str
    items: list = field(default_factory=list)

    @property
    def total(self):
        return sum(item.subtotal for item in self.items)

    @property
    def stok_cukup(self):
        return all(item.cukup for item in self.items)

    @property
    def item_kurang(self):
        return [item for item in self.items if not item.cukup]

    def ke_pesanan(self):
        """Format yang sama dengan LayananPenyewaan.sewa: [(nama, jumlah, durasi)]."""
        return [(i.nama, i.disarankan, self.durasi_hari)
                for i in self.items if i.disarankan > 0]


class Rekomendasi:
    def __init__(self, gudang, kapasitas_kelompok=KAPASITAS_KELOMPOK):
        if not valid_jumlah(kapasitas_kelompok):
            raise ValueError("Kapasitas kelompok harus lebih dari 0")
        self.gudang = gudang
        self.kapasitas_kelompok = kapasitas_kelompok

    @staticmethod
    def daftar_paket():
        return list(PAKET)

    def hitung_kebutuhan(self, jumlah_orang, paket="Standar"):
        """Kembalikan list [(nama, jumlah_ideal)] sesuai aturan paket."""
        if not valid_jumlah(jumlah_orang):
            raise ValueError("Jumlah orang harus bilangan bulat lebih dari 0")
        if paket not in PAKET:
            raise ValueError(f"Paket tidak dikenal: {paket}")

        kelompok = jumlah_kelompok(jumlah_orang, self.kapasitas_kelompok)
        kebutuhan = []
        for nama, basis in PAKET[paket]:
            jumlah = jumlah_orang if basis == PER_ORANG else kelompok
            kebutuhan.append((nama, jumlah))
        return kebutuhan

    def rekomendasikan(self, jumlah_orang, durasi_hari=1, paket="Standar"):
        if not valid_hari(durasi_hari):
            raise ValueError("Durasi hari harus bilangan bulat lebih dari 0")

        hasil = HasilRekomendasi(jumlah_orang, durasi_hari, paket)
        for nama, jumlah in self.hitung_kebutuhan(jumlah_orang, paket):
            if nama in self.gudang.stok:
                alat = self.gudang.cari(nama)
                item = ItemRekomendasi(
                    nama, alat.kategori, jumlah,
                    self.gudang.cek_stok(nama), alat.harga_sewa, durasi_hari)
            else:
                # alat tidak ada di gudang: tetap ditampilkan sebagai "kurang"
                item = ItemRekomendasi(nama, "-", jumlah, 0, 0, durasi_hari)
            hasil.items.append(item)
        return hasil