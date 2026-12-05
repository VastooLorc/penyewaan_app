"""GUI tkinter untuk aplikasi penyewaan peralatan mendaki (TrekRent).

Jalankan dengan:  python gui.py

GUI hanya lapisan tampilan: seluruh logika bisnis tetap memakai
Gudang, LayananPenyewaan, dan laporan yang sudah ada.
"""
import os
import subprocess
import sys


def pastikan_pandas():
    """Pasang pandas otomatis jika belum ada, agar GUI bisa langsung dijalankan."""
    try:
        import pandas  # noqa: F401
    except ImportError:
        print("pandas belum terpasang, memasang otomatis (butuh internet)...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pandas"])


pastikan_pandas()

import tkinter as tk
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from data.stok_persewaan import PERSEN_DENDA, isi_gudang, muat_pelanggan
from models import Gudang, Penyewaan, Rekomendasi
from services import LayananPenyewaan, laporan
from utils import file_json, file_txt
from utils.format_uang import rupiah
from utils.lokasi import path_data, path_output

BATAS_MENIPIS = 20
FILE_RIWAYAT = "riwayat_sewa.json"
FILE_LOG = "log_transaksi.txt"

WARNA_HEADER = "#2f5d3a"
WARNA_MENIPIS = "#fde2e0"


def angka(var, default=0):
    """Ubah isi StringVar menjadi int; kembalikan default bila tidak valid."""
    try:
        return int(var.get())
    except (ValueError, tk.TclError):
        return default


def kosongkan(tree):
    tree.delete(*tree.get_children())


def buat_tabel(induk, kolom, tinggi=12):
    """Treeview + scrollbar. kolom = [(id, judul, lebar, rata)]."""
    bingkai = ttk.Frame(induk)
    tree = ttk.Treeview(bingkai, columns=[k[0] for k in kolom],
                        show="headings", height=tinggi, selectmode="browse")
    for kid, judul, lebar, rata in kolom:
        tree.heading(kid, text=judul)
        tree.column(kid, width=lebar, anchor=rata, stretch=True)
    scroll = ttk.Scrollbar(bingkai, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    tree.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")
    return bingkai, tree


class AplikasiTrekRent(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("TrekRent - Penyewaan Peralatan Mendaki")
        self.geometry("1040x700")
        self.minsize(900, 600)

        # ---- data & layanan (logika bisnis dari paket yang sudah ada) ----
        self.gudang = Gudang("Gudang Pusat")
        isi_gudang(self.gudang)
        self.pelanggan = muat_pelanggan()
        self.layanan = LayananPenyewaan(
            self.gudang, PERSEN_DENDA, file_log=path_output(FILE_LOG))
        self.rekomendasi = Rekomendasi(self.gudang)
        self.hasil_rekomendasi = None
        self.aktif = {}          # nomor -> Penyewaan yang belum dikembalikan
        self.keranjang = {}      # nama alat -> (jumlah, durasi)
        self.riwayat = self._muat_riwayat()

        # ---- variabel form ----
        self.status = tk.StringVar(value="Siap.")
        self.var_cari = tk.StringVar()
        self.var_kategori = tk.StringVar(value="Semua")
        self.var_pelanggan = tk.StringVar()
        self.var_alat = tk.StringVar()
        self.var_jumlah = tk.StringVar(value="1")
        self.var_durasi = tk.StringVar(value="1")
        self.var_info_alat = tk.StringVar()
        self.var_total_sewa = tk.StringVar(value="Total sewa: Rp0")
        self.var_pilih_kembali = tk.StringVar()
        self.var_telat = tk.StringVar(value="0")
        self.var_catatan = tk.StringVar()
        self.var_orang = tk.StringVar(value="2")
        self.var_durasi_rek = tk.StringVar(value="2")
        self.var_paket = tk.StringVar(value="Standar")
        self.var_total_rek = tk.StringVar(value="Estimasi sewa: Rp0")
        self.var_rusak = {}
        self.var_hilang = {}
        self._kunci_aktif = []

        self._atur_gaya()
        self._bangun_header()
        self._bangun_tab()
        self._bangun_statusbar()
        self._segarkan_semua()
        self.protocol("WM_DELETE_WINDOW", self._tutup)

    # ------------------------------------------------------------------
    # Persiapan
    # ------------------------------------------------------------------
    def _muat_riwayat(self):
        """Baca riwayat lama (jika ada) & lanjutkan nomor SW berikutnya."""
        nama_file = path_output(FILE_RIWAYAT)
        if not os.path.exists(nama_file):
            return []
        try:
            data = file_json.muat_json(nama_file)["riwayat"]
        except (ValueError, KeyError, OSError):
            return []
        terakhir = 0
        for r in data:
            try:
                terakhir = max(terakhir, int(r["nomor"][2:]))
            except (ValueError, KeyError):
                pass
        Penyewaan.jumlah_dibuat = terakhir
        return data

    def _atur_gaya(self):
        gaya = ttk.Style(self)
        if "clam" in gaya.theme_names():
            gaya.theme_use("clam")
        gaya.configure("Header.TFrame", background=WARNA_HEADER)
        gaya.configure("Judul.TLabel", background=WARNA_HEADER,
                       foreground="white", font=("Segoe UI", 16, "bold"))
        gaya.configure("Sub.TLabel", background=WARNA_HEADER,
                       foreground="#cfe5d3", font=("Segoe UI", 10))
        gaya.configure("Total.TLabel", font=("Segoe UI", 12, "bold"))
        gaya.configure("Treeview", rowheight=24)
        gaya.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))
        gaya.configure("Aksi.TButton", font=("Segoe UI", 10, "bold"), padding=6)

    def _bangun_header(self):
        header = ttk.Frame(self, style="Header.TFrame", padding=(16, 10))
        header.pack(fill="x")
        ttk.Label(header, text="TrekRent", style="Judul.TLabel").pack(anchor="w")
        self.lbl_ringkas = ttk.Label(header, style="Sub.TLabel")
        self.lbl_ringkas.pack(anchor="w")

    def _bangun_statusbar(self):
        bar = ttk.Frame(self, padding=(10, 3))
        bar.pack(fill="x", side="bottom")
        ttk.Label(bar, textvariable=self.status).pack(anchor="w")

    def _bangun_tab(self):
        self.tab = ttk.Notebook(self)
        self.tab.pack(fill="both", expand=True, padx=10, pady=8)
        self._tab_stok()
        self._tab_sewa()
        self._tab_sewa()
        self.tab_sewa = self.tab.tabs()[-1]
        self._tab_rekomendasi()
        self._tab_kembali()
        self._tab_riwayat()
        self._tab_info()

    # ------------------------------------------------------------------
    # Tab 1: Stok gudang
    # ------------------------------------------------------------------
    def _tab_stok(self):
        t = ttk.Frame(self.tab, padding=10)
        self.tab.add(t, text="  Stok Gudang  ")

        filt = ttk.Frame(t)
        filt.pack(fill="x", pady=(0, 8))
        ttk.Label(filt, text="Cari:").pack(side="left")
        ttk.Entry(filt, textvariable=self.var_cari, width=22).pack(side="left", padx=(4, 14))
        ttk.Label(filt, text="Kategori:").pack(side="left")
        cb = ttk.Combobox(filt, textvariable=self.var_kategori, state="readonly", width=12,
                          values=["Semua", "Tidur", "Masak", "Pendakian", "Umum"])
        cb.pack(side="left", padx=4)
        self.var_cari.trace_add("write", lambda *_: self._segarkan_stok())
        cb.bind("<<ComboboxSelected>>", lambda _e: self._segarkan_stok())

        kolom = [("kode", "Kode", 60, "center"), ("nama", "Nama", 160, "w"),
                 ("kategori", "Kategori", 90, "center"),
                 ("harga_barang", "Harga Barang", 110, "e"),
                 ("harga_sewa", "Sewa/Hari", 100, "e"),
                 ("stok", "Stok", 60, "center"), ("nilai", "Nilai Aset", 120, "e")]
        bingkai, self.tree_stok = buat_tabel(t, kolom)
        bingkai.pack(fill="both", expand=True)
        self.tree_stok.tag_configure("menipis", background=WARNA_MENIPIS)

        self.lbl_stok = ttk.Label(t, justify="left", wraplength=950)
        self.lbl_stok.pack(anchor="w", pady=(8, 4))

        tombol = ttk.Frame(t)
        tombol.pack(fill="x")
        ttk.Button(tombol, text="Simpan Laporan Stok (CSV)",
                   command=self._simpan_laporan).pack(side="left")
        ttk.Button(tombol, text="Simpan Daftar Restok (CSV)",
                   command=self._simpan_restok).pack(side="left", padx=6)
        ttk.Button(tombol, text="Simpan stok.txt",
                   command=self._simpan_stok_txt).pack(side="left")

    def _segarkan_stok(self):
        kosongkan(self.tree_stok)
        kata = self.var_cari.get().strip().lower()
        kat = self.var_kategori.get()
        menipis = []
        nilai_total = 0
        for isi in self.gudang.stok.values():
            alat, jml = isi["peralatan"], isi["jumlah"]
            nilai_total += alat.harga_barang * jml
            if jml < BATAS_MENIPIS:
                menipis.append(f"{alat.nama} ({jml})")
            if kata and kata not in alat.nama.lower():
                continue
            if kat != "Semua" and alat.kategori != kat:
                continue
            self.tree_stok.insert(
                "", "end", tags=("menipis",) if jml < BATAS_MENIPIS else (),
                values=(alat.kode, alat.nama, alat.kategori, rupiah(alat.harga_barang),
                        rupiah(alat.harga_sewa), jml, rupiah(alat.harga_barang * jml)))
        teks = f"Nilai persediaan: {rupiah(nilai_total)}"
        if menipis:
            teks += f"   |   Stok menipis (<{BATAS_MENIPIS}): " + ", ".join(menipis)
        self.lbl_stok.config(text=teks)

    def _simpan_laporan(self):
        n = laporan.simpan_laporan_stok(self.gudang, path_output("laporan_stok.csv"))
        self.status.set(f"laporan_stok.csv tersimpan ({n} baris) di folder output.")

    def _simpan_restok(self):
        n = laporan.simpan_restok(self.gudang, path_output("restok.csv"))
        self.status.set(f"restok.csv tersimpan ({n} baris) di folder output.")

    def _simpan_stok_txt(self):
        n = laporan.simpan_stok_txt(self.gudang, path_output("stok.txt"))
        self.status.set(f"stok.txt tersimpan ({n} baris) di folder output.")

    # ------------------------------------------------------------------
    # Tab 2: Sewa baru
    # ------------------------------------------------------------------
    def _tab_sewa(self):
        t = ttk.Frame(self.tab, padding=10)
        self.tab.add(t, text="  Sewa Baru  ")

        kiri = ttk.LabelFrame(t, text="Data Sewa", padding=10)
        kiri.pack(side="left", fill="y", padx=(0, 10))

        ttk.Label(kiri, text="Pelanggan").grid(row=0, column=0, sticky="w")
        self.cb_pelanggan = ttk.Combobox(
            kiri, textvariable=self.var_pelanggan, state="readonly", width=30,
            values=[f"{p.nama} ({p.jaminan})" for p in self.pelanggan])
        self.cb_pelanggan.grid(row=1, column=0, columnspan=2, sticky="we", pady=(0, 10))

        ttk.Label(kiri, text="Peralatan").grid(row=2, column=0, sticky="w")
        self.cb_alat = ttk.Combobox(kiri, textvariable=self.var_alat, state="readonly",
                                    width=30, values=list(self.gudang.stok))
        self.cb_alat.grid(row=3, column=0, columnspan=2, sticky="we")
        self.cb_alat.bind("<<ComboboxSelected>>", lambda _e: self._info_alat())
        ttk.Label(kiri, textvariable=self.var_info_alat, foreground="#555").grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(2, 10))

        ttk.Label(kiri, text="Jumlah").grid(row=5, column=0, sticky="w")
        ttk.Label(kiri, text="Durasi (hari)").grid(row=5, column=1, sticky="w", padx=(10, 0))
        ttk.Spinbox(kiri, from_=1, to=999, width=8, textvariable=self.var_jumlah).grid(
            row=6, column=0, sticky="w")
        ttk.Spinbox(kiri, from_=1, to=365, width=8, textvariable=self.var_durasi).grid(
            row=6, column=1, sticky="w", padx=(10, 0))

        ttk.Button(kiri, text="Tambah / Perbarui Item",
                   command=self._tambah_item).grid(row=7, column=0, columnspan=2,
                                                    sticky="we", pady=(14, 0))

        kanan = ttk.LabelFrame(t, text="Keranjang Sewa", padding=10)
        kanan.pack(side="left", fill="both", expand=True)
        kolom = [("nama", "Peralatan", 150, "w"), ("jumlah", "Jml", 50, "center"),
                 ("durasi", "Hari", 50, "center"), ("harga", "Harga/Hari", 100, "e"),
                 ("subtotal", "Subtotal", 110, "e")]
        bingkai, self.tree_cart = buat_tabel(kanan, kolom, tinggi=10)
        bingkai.pack(fill="both", expand=True)

        bawah = ttk.Frame(kanan)
        bawah.pack(fill="x", pady=(8, 0))
        ttk.Button(bawah, text="Hapus Item", command=self._hapus_item).pack(side="left")
        ttk.Button(bawah, text="Kosongkan", command=self._kosongkan_keranjang).pack(
            side="left", padx=6)
        ttk.Label(bawah, textvariable=self.var_total_sewa, style="Total.TLabel").pack(
            side="right")
        ttk.Button(kanan, text="PROSES SEWA", style="Aksi.TButton",
                   command=self._proses_sewa).pack(fill="x", pady=(8, 0))

    def _info_alat(self):
        nama = self.var_alat.get()
        if nama not in self.gudang.stok:
            self.var_info_alat.set("")
            return
        alat = self.gudang.cari(nama)
        self.var_info_alat.set(
            f"{alat.kategori} | sewa {rupiah(alat.harga_sewa)}/hari | "
            f"stok {self.gudang.cek_stok(nama)}")

    def _tambah_item(self):
        nama = self.var_alat.get()
        if not nama:
            messagebox.showwarning("Peralatan belum dipilih", "Pilih peralatan terlebih dahulu.")
            return
        jumlah, durasi = angka(self.var_jumlah), angka(self.var_durasi)
        if jumlah <= 0 or durasi <= 0:
            messagebox.showwarning("Input tidak valid",
                                   "Jumlah dan durasi harus berupa bilangan bulat lebih dari 0.")
            return
        stok = self.gudang.cek_stok(nama)
        if jumlah > stok:
            messagebox.showwarning("Stok tidak cukup",
                                   f"Stok {nama} hanya {stok} unit.")
            return
        self.keranjang[nama] = (jumlah, durasi)  # satu baris per alat
        self._segarkan_keranjang()

    def _hapus_item(self):
        pilih = self.tree_cart.selection()
        if not pilih:
            messagebox.showinfo("Hapus item", "Pilih item di keranjang terlebih dahulu.")
            return
        nama = self.tree_cart.item(pilih[0], "values")[0]
        self.keranjang.pop(nama, None)
        self._segarkan_keranjang()

    def _kosongkan_keranjang(self):
        self.keranjang.clear()
        self._segarkan_keranjang()

    def _segarkan_keranjang(self):
        kosongkan(self.tree_cart)
        total = 0
        for nama, (jumlah, durasi) in self.keranjang.items():
            alat = self.gudang.cari(nama)
            harga = alat.harga_sewa
            sub = alat.hitung_sewa(durasi) * jumlah
            total += sub
            self.tree_cart.insert("", "end", values=(
                nama, jumlah, durasi, rupiah(harga), rupiah(sub)))
        self.var_total_sewa.set(f"Total sewa: {rupiah(total)}")

    def _proses_sewa(self):
        idx = self.cb_pelanggan.current()
        if idx < 0:
            messagebox.showwarning("Pelanggan belum dipilih", "Pilih pelanggan terlebih dahulu.")
            return
        if not self.keranjang:
            messagebox.showwarning("Keranjang kosong", "Tambahkan minimal satu peralatan.")
            return
        pesanan = [(n, j, d) for n, (j, d) in self.keranjang.items()]
        try:
            penyewaan = self.layanan.sewa(self.pelanggan[idx], pesanan)
        except ValueError as err:
            messagebox.showerror("Sewa gagal", str(err))
            return
        self.aktif[penyewaan.nomor] = penyewaan
        self.keranjang.clear()
        self._segarkan_semua()
        self.status.set(f"{penyewaan.nomor} dibuat untuk {penyewaan.pelanggan.nama}, "
                        f"total sewa {rupiah(penyewaan.total)}.")
        messagebox.showinfo("Sewa berhasil",
                            f"Nomor sewa : {penyewaan.nomor}\n"
                            f"Pelanggan  : {penyewaan.pelanggan.nama}\n"
                            f"Total sewa : {rupiah(penyewaan.total)}")

    def _tab_rekomendasi(self):
        t = ttk.Frame(self.tab, padding=10)
        self.tab.add(t, text="  Rekomendasi  ")

        kiri = ttk.LabelFrame(t, text="Kebutuhan Camping", padding=10)
        kiri.pack(side="left", fill="y", padx=(0, 10))

        ttk.Label(kiri, text="Jumlah orang").grid(row=0, column=0, sticky="w")
        ttk.Spinbox(kiri, from_=1, to=100, width=8,
                    textvariable=self.var_orang).grid(row=1, column=0, sticky="w")
        ttk.Label(kiri, text="Durasi (hari)").grid(row=0, column=1, sticky="w", padx=(10, 0))
        ttk.Spinbox(kiri, from_=1, to=365, width=8,
                    textvariable=self.var_durasi_rek).grid(
            row=1, column=1, sticky="w", padx=(10, 0))

        ttk.Label(kiri, text="Paket").grid(row=2, column=0, sticky="w", pady=(10, 0))
        ttk.Combobox(kiri, textvariable=self.var_paket, state="readonly", width=20,
                     values=self.rekomendasi.daftar_paket()).grid(
            row=3, column=0, columnspan=2, sticky="we")

        ttk.Label(kiri, justify="left", foreground="#555",
                  text="Tenda, kompor, & cooking set:\n1 unit per 4 orang.\n"
                       "Sleeping bag, matras, carrier,\ndll: 1 unit per orang."
                  ).grid(row=4, column=0, columnspan=2, sticky="w", pady=(10, 0))

        ttk.Button(kiri, text="Tampilkan Rekomendasi",
                   command=self._tampilkan_rekomendasi).grid(
            row=5, column=0, columnspan=2, sticky="we", pady=(14, 0))

        kanan = ttk.LabelFrame(t, text="Paket yang Disarankan", padding=10)
        kanan.pack(side="left", fill="both", expand=True)
        kolom = [("nama", "Peralatan", 140, "w"), ("kategori", "Kategori", 80, "w"),
                 ("butuh", "Butuh", 50, "center"), ("stok", "Stok", 50, "center"),
                 ("saran", "Disewa", 55, "center"), ("subtotal", "Subtotal", 100, "e"),
                 ("ket", "Keterangan", 120, "w")]
        bingkai, self.tree_rek = buat_tabel(kanan, kolom, tinggi=12)
        bingkai.pack(fill="both", expand=True)
        self.tree_rek.tag_configure("kurang", background=WARNA_MENIPIS)

        bawah = ttk.Frame(kanan)
        bawah.pack(fill="x", pady=(8, 0))
        ttk.Label(bawah, textvariable=self.var_total_rek, style="Total.TLabel").pack(
            side="right")
        ttk.Button(kanan, text="MASUKKAN KE KERANJANG SEWA", style="Aksi.TButton",
                   command=self._rekomendasi_ke_keranjang).pack(fill="x", pady=(8, 0))

    def _tampilkan_rekomendasi(self):
        orang, durasi = angka(self.var_orang), angka(self.var_durasi_rek)
        try:
            hasil = self.rekomendasi.rekomendasikan(orang, durasi, self.var_paket.get())
        except ValueError as err:
            messagebox.showwarning("Input tidak valid", str(err))
            return

        self.hasil_rekomendasi = hasil
        kosongkan(self.tree_rek)
        for i in hasil.items:
            if i.cukup:
                ket, tag = "Cukup", ()
            elif i.tersedia == 0:
                ket, tag = "Stok habis / tidak ada", ("kurang",)
            else:
                ket, tag = f"Kurang {i.kurang} unit", ("kurang",)
            self.tree_rek.insert("", "end", tags=tag, values=(
                i.nama, i.kategori, i.dibutuhkan, i.tersedia, i.disarankan,
                rupiah(i.subtotal), ket))
        self.var_total_rek.set(f"Estimasi sewa: {rupiah(hasil.total)}")
        pesan = f"Rekomendasi untuk {hasil.jumlah_orang} orang, {hasil.durasi_hari} hari."
        if not hasil.stok_cukup:
            pesan += f" {len(hasil.item_kurang)} alat stoknya kurang."
        self.status.set(pesan)

    def _rekomendasi_ke_keranjang(self):
        if self.hasil_rekomendasi is None:
            messagebox.showinfo("Rekomendasi", "Tampilkan rekomendasi terlebih dahulu.")
            return
        pesanan = self.hasil_rekomendasi.ke_pesanan()
        if not pesanan:
            messagebox.showwarning("Rekomendasi", "Tidak ada alat yang tersedia untuk disewa.")
            return
        if not self.hasil_rekomendasi.stok_cukup:
            if not messagebox.askyesno(
                    "Stok kurang",
                    "Sebagian alat stoknya kurang. Masukkan jumlah yang tersedia saja "
                    "ke keranjang?"):
                return
        for nama, jumlah, durasi in pesanan:
            self.keranjang[nama] = (jumlah, durasi)
        self._segarkan_keranjang()
        self.tab.select(self.tab_sewa)
        self.status.set("Paket rekomendasi dimasukkan ke keranjang. Pilih pelanggan lalu proses sewa.")
    # ------------------------------------------------------------------
    # Tab 3: Pengembalian
    # ------------------------------------------------------------------
    def _tab_kembali(self):
        t = ttk.Frame(self.tab, padding=10)
        self.tab.add(t, text="  Pengembalian  ")

        atas = ttk.Frame(t)
        atas.pack(fill="x")
        ttk.Label(atas, text="Penyewaan aktif:").pack(side="left")
        self.cb_kembali = ttk.Combobox(atas, textvariable=self.var_pilih_kembali,
                                       state="readonly", width=36)
        self.cb_kembali.pack(side="left", padx=6)
        self.cb_kembali.bind("<<ComboboxSelected>>", lambda _e: self._bangun_form_kembali())
        ttk.Label(atas, text="Hari telat:").pack(side="left", padx=(16, 4))
        ttk.Spinbox(atas, from_=0, to=365, width=6, textvariable=self.var_telat).pack(side="left")
        self.var_telat.trace_add("write", lambda *_: self._preview_kembali())

        self.frm_item = ttk.LabelFrame(t, text="Kondisi peralatan saat kembali", padding=10)
        self.frm_item.pack(fill="x", pady=10)

        cat = ttk.Frame(t)
        cat.pack(fill="x")
        ttk.Label(cat, text="Catatan:").pack(side="left")
        ttk.Entry(cat, textvariable=self.var_catatan).pack(side="left", fill="x",
                                                           expand=True, padx=6)

        self.txt_rincian = tk.Text(t, height=9, state="disabled", font=("Consolas", 10),
                                   background="#f6f6f6", relief="flat", padx=10, pady=8)
        self.txt_rincian.pack(fill="both", expand=True, pady=10)

        ttk.Button(t, text="PROSES PENGEMBALIAN", style="Aksi.TButton",
                   command=self._proses_kembali).pack(fill="x")

    def _penyewaan_terpilih(self):
        idx = self.cb_kembali.current()
        if idx < 0 or idx >= len(self._kunci_aktif):
            return None
        return self.aktif.get(self._kunci_aktif[idx])

    def _segarkan_pilihan_kembali(self):
        self._kunci_aktif = list(self.aktif)
        self.cb_kembali["values"] = [
            f"{n} - {self.aktif[n].pelanggan.nama} ({rupiah(self.aktif[n].total)})"
            for n in self._kunci_aktif]
        self.var_pilih_kembali.set("")
        self.var_telat.set("0")
        self.var_catatan.set("")
        self._bangun_form_kembali()

    def _bangun_form_kembali(self):
        for w in self.frm_item.winfo_children():
            w.destroy()
        self.var_rusak.clear()
        self.var_hilang.clear()
        penyewaan = self._penyewaan_terpilih()
        if penyewaan is None:
            ttk.Label(self.frm_item, text="Pilih penyewaan aktif untuk mengisi kondisi peralatan.",
                      foreground="#777").grid(row=0, column=0)
            self._tulis_rincian("")
            return
        for c, judul in enumerate(["Peralatan", "Disewa", "Rusak", "Hilang"]):
            ttk.Label(self.frm_item, text=judul, font=("Segoe UI", 9, "bold")).grid(
                row=0, column=c, padx=12, sticky="w")
        for r, item in enumerate(penyewaan.items, start=1):
            nama = item.peralatan.nama
            self.var_rusak[nama] = tk.StringVar(value="0")
            self.var_hilang[nama] = tk.StringVar(value="0")
            ttk.Label(self.frm_item, text=nama).grid(row=r, column=0, padx=12, sticky="w")
            ttk.Label(self.frm_item, text=f"{item.jumlah} unit / {item.durasi_hari} hari").grid(
                row=r, column=1, padx=12, sticky="w")
            for kolom, var in ((2, self.var_rusak[nama]), (3, self.var_hilang[nama])):
                ttk.Spinbox(self.frm_item, from_=0, to=item.jumlah, width=5,
                            textvariable=var).grid(row=r, column=kolom, padx=12, pady=2, sticky="w")
                var.trace_add("write", lambda *_: self._preview_kembali())
        self._preview_kembali()

    def _ambil_kondisi(self, penyewaan):
        """Baca spinbox rusak/hilang -> dict; ValueError bila tidak valid."""
        rusak, hilang = {}, {}
        for item in penyewaan.items:
            nama = item.peralatan.nama
            jr, jh = angka(self.var_rusak[nama], -1), angka(self.var_hilang[nama], -1)
            if jr < 0 or jh < 0:
                raise ValueError(f"Jumlah rusak/hilang {nama} harus bilangan bulat >= 0")
            if jr + jh > item.jumlah:
                raise ValueError(f"Jumlah rusak dan hilang {nama} melebihi yang disewa "
                                 f"({item.jumlah} unit)")
            if jr:
                rusak[nama] = jr
            if jh:
                hilang[nama] = jh
        return rusak, hilang

    def _tulis_rincian(self, teks):
        self.txt_rincian.config(state="normal")
        self.txt_rincian.delete("1.0", "end")
        self.txt_rincian.insert("1.0", teks)
        self.txt_rincian.config(state="disabled")

    def _preview_kembali(self):
        """Hitung perkiraan denda dengan rumus yang sama seperti layanan."""
        penyewaan = self._penyewaan_terpilih()
        if penyewaan is None:
            return
        telat = angka(self.var_telat, -1)
        if telat < 0:
            self._tulis_rincian("Hari telat harus berupa bilangan bulat >= 0.")
            return
        try:
            rusak, hilang = self._ambil_kondisi(penyewaan)
        except ValueError as err:
            self._tulis_rincian(str(err))
            return
        p = self.layanan.persen_denda
        d_rusak = sum(i.peralatan.denda_rusak(p["rusak"]) * rusak.get(i.peralatan.nama, 0)
                      for i in penyewaan.items)
        d_hilang = sum(i.peralatan.denda_hilang(p["hilang"]) * hilang.get(i.peralatan.nama, 0)
                       for i in penyewaan.items)
        d_telat = self.layanan.denda_telat(penyewaan, telat)
        self._tulis_rincian(self._format_rincian(
            penyewaan.total, d_telat, d_rusak, d_hilang, "Perkiraan"))

    @staticmethod
    def _format_rincian(sewa, telat, rusak, hilang, judul):
        total_denda = telat + rusak + hilang
        return (f"{judul} pembayaran\n"
                f"{'-' * 34}\n"
                f"Biaya sewa    : {rupiah(sewa):>14}\n"
                f"Denda telat   : {rupiah(telat):>14}\n"
                f"Denda rusak   : {rupiah(rusak):>14}\n"
                f"Denda hilang  : {rupiah(hilang):>14}\n"
                f"{'-' * 34}\n"
                f"Total denda   : {rupiah(total_denda):>14}\n"
                f"TOTAL BAYAR   : {rupiah(sewa + total_denda):>14}")

    def _proses_kembali(self):
        penyewaan = self._penyewaan_terpilih()
        if penyewaan is None:
            messagebox.showwarning("Belum dipilih", "Pilih penyewaan aktif terlebih dahulu.")
            return
        telat = angka(self.var_telat, -1)
        if telat < 0:
            messagebox.showwarning("Input tidak valid", "Hari telat harus bilangan bulat >= 0.")
            return
        try:
            rusak, hilang = self._ambil_kondisi(penyewaan)
            hasil = self.layanan.kembalikan(penyewaan, hari_telat=telat,
                                            rusak=rusak, hilang=hilang)
        except ValueError as err:
            messagebox.showerror("Pengembalian gagal", str(err))
            return

        catatan = self.var_catatan.get().strip() or None
        rekam = penyewaan.ke_dict()
        rekam["hari_telat"] = telat
        rekam["terlambat"] = telat > 0
        rekam["total_denda"] = hasil["total_denda"]
        rekam["total_bayar"] = hasil["total_bayar"]
        rekam["catatan"] = catatan
        self.riwayat.append(rekam)
        file_json.simpan_json({"riwayat": self.riwayat}, path_output(FILE_RIWAYAT))
        del self.aktif[penyewaan.nomor]

        rincian = self._format_rincian(hasil["biaya_sewa"], hasil["denda_telat"],
                                       hasil["denda_rusak"], hasil["denda_hilang"], "Rincian")
        self._segarkan_semua()
        self._tulis_rincian(rincian)  # tampilkan hasil setelah form di-reset
        self.status.set(f"{penyewaan.nomor} dikembalikan, total bayar "
                        f"{rupiah(hasil['total_bayar'])}.")
        messagebox.showinfo("Pengembalian berhasil",
                            f"{penyewaan.nomor} - {penyewaan.pelanggan.nama}\n\n{rincian}")

    # ------------------------------------------------------------------
    # Tab 4: Riwayat
    # ------------------------------------------------------------------
    def _tab_riwayat(self):
        t = ttk.Frame(self.tab, padding=10)
        self.tab.add(t, text="  Riwayat  ")

        kolom = [("nomor", "Nomor", 70, "center"), ("pelanggan", "Pelanggan", 130, "w"),
                 ("items", "Peralatan", 260, "w"), ("sewa", "Biaya Sewa", 100, "e"),
                 ("telat", "Telat", 50, "center"), ("denda", "Denda", 100, "e"),
                 ("bayar", "Total Bayar", 110, "e"), ("catatan", "Catatan", 170, "w")]
        bingkai, self.tree_riwayat = buat_tabel(t, kolom, tinggi=16)
        bingkai.pack(fill="both", expand=True)
        self.tree_riwayat.bind("<Double-1>", lambda _e: self._detail_riwayat())

        bawah = ttk.Frame(t)
        bawah.pack(fill="x", pady=(8, 0))
        ttk.Label(bawah, text="Klik dua kali pada baris untuk melihat detail.",
                  foreground="#666").pack(side="left")
        self.lbl_omzet = ttk.Label(bawah, style="Total.TLabel")
        self.lbl_omzet.pack(side="right")

    def _segarkan_riwayat(self):
        kosongkan(self.tree_riwayat)
        omzet = 0
        for r in self.riwayat:
            omzet += r["total_bayar"]
            ringkas = ", ".join(f"{i['nama']} x{i['jumlah']}" for i in r["items"])
            self.tree_riwayat.insert("", "end", iid=r["nomor"], values=(
                r["nomor"], r["pelanggan"]["nama"], ringkas, rupiah(r["total"]),
                r.get("hari_telat", 0), rupiah(r["total_denda"]), rupiah(r["total_bayar"]),
                r.get("catatan") or "-"))
        self.lbl_omzet.config(
            text=f"{len(self.riwayat)} transaksi | Pemasukan: {rupiah(omzet)}")

    def _detail_riwayat(self):
        pilih = self.tree_riwayat.selection()
        if not pilih:
            return
        r = next((x for x in self.riwayat if x["nomor"] == pilih[0]), None)
        if r is None:
            return
        baris = [f"Nomor     : {r['nomor']}",
                 f"Pelanggan : {r['pelanggan']['nama']} ({r['pelanggan']['jaminan']}, "
                 f"{r['pelanggan']['no_hp']})", "", "Item:"]
        for i in r["items"]:
            baris.append(f"  - {i['nama']} x{i['jumlah']} @ {i['durasi_hari']} hari "
                         f"= {rupiah(i['subtotal'])}")
        baris += ["", f"Biaya sewa  : {rupiah(r['total'])}",
                  f"Hari telat  : {r.get('hari_telat', 0)}",
                  f"Total denda : {rupiah(r['total_denda'])}",
                  f"Total bayar : {rupiah(r['total_bayar'])}",
                  f"Catatan     : {r.get('catatan') or '-'}"]
        messagebox.showinfo(f"Detail {r['nomor']}", "\n".join(baris))

    # ------------------------------------------------------------------
    # Tab 5: Info (aturan & pelanggan)
    # ------------------------------------------------------------------
    def _tab_info(self):
        t = ttk.Frame(self.tab, padding=10)
        self.tab.add(t, text="  Aturan & Pelanggan  ")

        kiri = ttk.LabelFrame(t, text="Aturan Penyewaan", padding=8)
        kiri.pack(side="left", fill="both", expand=True, padx=(0, 10))
        teks = ScrolledText(kiri, wrap="word", width=48, font=("Segoe UI", 10),
                            relief="flat", background="#f6f6f6")
        try:
            baris = file_txt.baca_per_baris(path_data("aturan_sewa.txt"))
            teks.insert("1.0", "\n\n".join(b for b in baris if b))
        except FileNotFoundError:
            teks.insert("1.0", "File aturan_sewa.txt tidak ditemukan.")
        teks.config(state="disabled")
        teks.pack(fill="both", expand=True)

        kanan = ttk.LabelFrame(t, text="Pelanggan Aktif", padding=8)
        kanan.pack(side="left", fill="both", expand=True)
        kolom = [("nama", "Nama", 140, "w"), ("hp", "No. HP", 110, "w"),
                 ("jaminan", "Jaminan", 70, "center")]
        bingkai, tree = buat_tabel(kanan, kolom, tinggi=14)
        bingkai.pack(fill="both", expand=True)
        for p in self.pelanggan:
            tree.insert("", "end", values=(p.nama, p.no_hp, p.jaminan))

    # ------------------------------------------------------------------
    # Penyegaran & penutupan
    # ------------------------------------------------------------------
    def _segarkan_semua(self):
        self._segarkan_stok()
        self._segarkan_keranjang()
        self._segarkan_pilihan_kembali()
        self._segarkan_riwayat()
        self._info_alat()
        self.lbl_ringkas.config(
            text=f"{self.gudang.nama}  |  {self.gudang.total_jenis} jenis, "
                 f"{self.gudang.total_stok} unit  |  {len(self.aktif)} sewa aktif  |  "
                 f"{len(self.riwayat)} transaksi selesai")

    def _tutup(self):
        if self.aktif:
            ok = messagebox.askyesno(
                "Keluar",
                f"Masih ada {len(self.aktif)} penyewaan yang belum dikembalikan.\n"
                "Data penyewaan aktif tidak disimpan. Tetap keluar?")
            if not ok:
                return
        self.destroy()


def main():
    AplikasiTrekRent().mainloop()


if __name__ == "__main__":
    main()
