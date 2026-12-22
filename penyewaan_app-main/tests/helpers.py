import os
import shutil
import tempfile
from datetime import date, timedelta

from services.autentikasi import Autentikasi
from services.layanan_toko import LayananToko
from services.penyimpanan import Penyimpanan
from utils import keamanan
from utils.lokasi import FOLDER_DATA, FOLDER_OUTPUT

keamanan.ITERASI = 1000          # PBKDF2 ringan agar test cepat


class LingkunganUji:
    """Folder data sementara berisi salinan peralatan.csv & pelanggan.json asli."""
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data = os.path.join(self.tmp.name, "data")
        os.makedirs(self.data)
        for f in ("peralatan.csv", "pelanggan.json"):
            shutil.copy(os.path.join(FOLDER_DATA, f), self.data)
        self.output = os.path.join(self.tmp.name, "output")
        os.makedirs(self.output)
        shutil.copy(os.path.join(FOLDER_OUTPUT, "riwayat_sewa.json"), self.output)   # 10 transaksi lama
        self.foto = os.path.join(self.tmp.name, "foto")

    def buka(self):
        """Seperti membuka aplikasi baru: objek baru, data dibaca dari disk."""
        db = Penyimpanan(self.data, self.output, self.foto)
        return LayananToko(db), Autentikasi(db)

    def bersihkan(self):
        self.tmp.cleanup()


def besok(n=1):
    return date.today() + timedelta(days=n)
