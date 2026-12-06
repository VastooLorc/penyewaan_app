"""Laporan stok: menulis/membaca CSV (pandas) dan TXT dari data Gudang."""
from utils import file_csv, file_txt

TARGET_STOK = 50


def analisis_persediaan(nama_file, batas_menipis=20):
    """Baca CSV peralatan dengan pandas lalu hitung nilai persediaan."""
    df = file_csv.baca_csv(nama_file)
    df["nilai"] = df["harga_barang"] * df["stok"]
    menipis = df[df["stok"] < batas_menipis]
    return {
        "df": df,
        "menipis": menipis["nama"].tolist(),
        "nilai_persediaan": int(df["nilai"].sum()),
    }


def simpan_laporan_stok(gudang, nama_file):
    """CSV dari List of Dictionaries: satu dict = satu baris."""
    laporan = []
    for isi in gudang.stok.values():
        alat = isi["peralatan"]
        laporan.append({
            "kode": alat.kode,
            "nama": alat.nama,
            "kategori": alat.kategori,
            "harga_barang": alat.harga_barang,
            "harga_sewa": alat.harga_sewa,
            "stok": isi["jumlah"],
            "nilai_aset": alat.harga_barang * isi["jumlah"],
        })
    file_csv.simpan_csv(laporan, nama_file)
    return len(laporan)


def simpan_restok(gudang, nama_file, target=TARGET_STOK):
    """CSV dari Dictionary of Lists: satu key = satu kolom.

    Peralatan dengan stok di bawah target dipesan sampai mencapai target.
    """
    restok = {"kode": [], "nama": [], "pesan": []}
    for isi in gudang.stok.values():
        alat = isi["peralatan"]
        if isi["jumlah"] < target:
            restok["kode"].append(alat.kode)
            restok["nama"].append(alat.nama)
            restok["pesan"].append(target - isi["jumlah"])
    file_csv.simpan_csv(restok, nama_file)
    return len(restok["kode"])


def simpan_stok_txt(gudang, nama_file):
    """TXT mode "w", satu baris per peralatan, contoh: 'Sleeping bag 60'."""
    baris = []
    for nama, isi in gudang.stok.items():
        baris.append(f"{nama} {isi['jumlah']}")
    file_txt.tulis_ulang(nama_file, baris)
    return len(baris)


def baca_stok_txt(nama_file):
    """Baca stok.txt dengan readlines() lalu ubah menjadi dict {nama: jumlah}."""
    hasil = {}
    for b in file_txt.baca_baris(nama_file):
        nama, jumlah = b.strip().rsplit(" ", 1)
        hasil[nama] = int(jumlah)
    return hasil
