from models import (
    Pelanggan, Peralatan, PeralatanMasak, PeralatanPendakian, PeralatanTidur,
)
from utils import file_csv, file_json
from utils.lokasi import path_data

PERSEN_DENDA = {
    "rusak": 95,
    "hilang": 100,
    "telat": 75,
}

FILE_PERALATAN = "peralatan.csv"
FILE_PELANGGAN = "pelanggan.json"

KELAS_KATEGORI = {
    "Umum": Peralatan,
    "Tidur": PeralatanTidur,
    "Masak": PeralatanMasak,
    "Pendakian": PeralatanPendakian,
}


def isi_gudang(gudang, nama_file=None):
    """Baca peralatan.csv (pandas) lalu simpan tiap baris ke gudang."""
    if nama_file is None:
        nama_file = path_data(FILE_PERALATAN)

    try:
        df = file_csv.baca_csv(nama_file)
    except FileNotFoundError:
        raise FileNotFoundError(f"File data peralatan tidak ditemukan: {nama_file}")

    for baris in df.to_dict("records"):
        kategori = baris["kategori"]
        if kategori not in KELAS_KATEGORI:
            raise ValueError(f"Kategori tidak dikenal: {kategori}")
        # int(): pandas memberi numpy.int64, sedangkan validasi memakai int biasa
        alat = KELAS_KATEGORI[kategori](
            baris["nama"], int(baris["harga_barang"]), int(baris["harga_sewa"]),
            kode=baris["kode"],
        )
        gudang.simpan(alat, int(baris["stok"]))


def muat_pelanggan(nama_file=None, hanya_aktif=True):
    """Baca pelanggan.json (json.load) menjadi list object Pelanggan."""
    if nama_file is None:
        nama_file = path_data(FILE_PELANGGAN)

    try:
        data = file_json.muat_json(nama_file)
    except FileNotFoundError:
        raise FileNotFoundError(f"File data pelanggan tidak ditemukan: {nama_file}")

    daftar = []
    for p in data["pelanggan"]:
        if hanya_aktif and not p["aktif"]:
            continue
        daftar.append(Pelanggan(p["nama"], p["no_hp"], p["jaminan"]))
    return daftar
