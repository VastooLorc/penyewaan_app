"""File TXT: siklus buka -> proses -> tutup (open, read/write, close)."""


def baca_semua(nama_file):
    f = open(nama_file, "r", encoding="utf-8")
    isi = f.read()
    f.close()
    return isi


def baca_awal(nama_file, n):
    f = open(nama_file, "r", encoding="utf-8")
    awal = f.read(n)
    f.close()
    return awal


def baca_judul(nama_file):
    f = open(nama_file, "r", encoding="utf-8")
    judul = f.readline()
    f.close()
    return judul.strip()


def baca_baris(nama_file):
    f = open(nama_file, "r", encoding="utf-8")
    semua = f.readlines()
    f.close()
    return semua


def baca_per_baris(nama_file):
    hasil = []
    f = open(nama_file, "r", encoding="utf-8")
    for b in f:
        hasil.append(b.strip())
    f.close()
    return hasil


def tulis_ulang(nama_file, daftar_baris):
    """Mode "w": isi lama DIHAPUS. daftar_baris = list string tanpa \\n."""
    f = open(nama_file, "w", encoding="utf-8")
    f.writelines([b + "\n" for b in daftar_baris])
    f.close()


def tambah_baris(nama_file, teks):
    """Mode "a": isi lama tetap, teks ditambah di akhir file."""
    f = open(nama_file, "a", encoding="utf-8")
    print(teks, file=f)
    f.close()
