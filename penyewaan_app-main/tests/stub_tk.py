"""tkinter PALSU untuk uji asap (smoke test) tanpa layar.

Tidak merender apa pun. Yang dijalankan sungguhan: seluruh kode GUI proyek (pembuatan widget,
callback tombol, binding data ke service). Yang TIDAK teruji: tampilan visual, tata letak,
perilaku asli Tk. Variabel, Treeview, Text, Notebook, dan messagebox dibuat berperilaku nyata."""
import sys
import types

PESAN = []     # (jenis, judul, isi) semua messagebox yang tampil
JAWABAN = {"askyesno": True}


class TclError(Exception):
    pass


class Var:
    def __init__(self, master=None, value=None, **_):
        self._v = value if value is not None else self._default
        self._cb = []

    _default = ""

    def get(self):
        return self._v

    def set(self, v):
        self._v = v
        for cb in list(self._cb):
            cb("", "", "write")

    def trace_add(self, mode, cb):
        self._cb.append(cb)


class StringVar(Var):
    _default = ""


class BooleanVar(Var):
    _default = False


class Widget:
    def __init__(self, master=None, *a, **k):
        self.master = master if isinstance(master, Widget) else None
        self.kw = dict(k)
        self.children = []
        self.destroyed = False
        self._after = []
        self._tv = k.get("textvariable")
        if self.master is not None:
            self.master.children.append(self)

    def __getattr__(self, nama):
        if nama.startswith("__"):
            raise AttributeError(nama)
        return lambda *a, **k: None

    def get(self, *a):
        return self._tv.get() if self._tv is not None else ""

    def configure(self, **k):
        self.kw.update(k)

    config = configure

    def cget(self, k):
        return self.kw.get(k)

    def __setitem__(self, k, v):
        self.kw[k] = v

    def __getitem__(self, k):
        return self.kw.get(k)

    def winfo_children(self):
        return list(self.children)

    def winfo_exists(self):
        return not self.destroyed

    def winfo_toplevel(self):
        return self

    def winfo_width(self):
        return 1000

    def after(self, ms, fn=None, *a):
        self._after.append(fn)
        return len(self._after)

    def current(self):
        return -1

    def destroy(self):
        for c in list(self.children):
            c.destroy()
        self.destroyed = True
        if self.master is not None and self in self.master.children:
            self.master.children.remove(self)

    def unbind_all(self, *_):
        pass


class Text(Widget):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._t = ""

    def insert(self, idx, teks, *_):
        self._t += teks

    def delete(self, *_):
        self._t = ""

    def get(self, *_):
        return self._t


class Treeview(Widget):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.rows, self._sel = {}, ()

    def insert(self, parent, idx, iid=None, values=(), tags=()):
        iid = iid or str(len(self.rows))
        self.rows[iid] = {"values": tuple(values), "tags": tags}
        return iid

    def delete(self, *iids):
        for i in iids:
            self.rows.pop(i, None)
        self._sel = tuple(i for i in self._sel if i in self.rows)

    def get_children(self, *_):
        return tuple(self.rows)

    def exists(self, iid):
        return iid in self.rows

    def selection(self):
        return self._sel

    def selection_set(self, iid):
        self._sel = (iid,)

    def item(self, iid, opsi=None):
        return self.rows[iid]["values"] if opsi == "values" else self.rows[iid]


class Notebook(Widget):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.tabs, self._pilih = [], 0

    def add(self, child, **_):
        self.tabs.append(child)

    def select(self, w=None):
        if w is None:
            return self.tabs[self._pilih] if self.tabs else None
        self._pilih = w if isinstance(w, int) else self.tabs.index(w)

    def index(self, w):
        return self.tabs.index(w) if isinstance(w, Widget) else self._pilih


class Tk(Widget):
    def __init__(self, *a, **k):
        super().__init__(None)


class Style(Widget):
    def theme_names(self):
        return ["clam"]

    def configure(self, *a, **k):
        pass

    def map(self, *a, **k):
        pass


class PhotoImage:
    def __init__(self, *a, **k):
        self.data = k.get("data")


def pasang():
    """Pasang modul tkinter palsu ke sys.modules (panggil SEBELUM mengimpor tampilan.*)."""
    tk = types.ModuleType("tkinter")
    ttk = types.ModuleType("tkinter.ttk")
    mb = types.ModuleType("tkinter.messagebox")
    fd = types.ModuleType("tkinter.filedialog")
    st = types.ModuleType("tkinter.scrolledtext")
    for n in ("Frame", "Toplevel", "Canvas", "Label", "Button", "Entry", "Checkbutton"):
        setattr(tk, n, type(n, (Widget,), {}))
    tk.Tk, tk.Text, tk.StringVar, tk.BooleanVar, tk.PhotoImage, tk.TclError = Tk, Text, StringVar, BooleanVar, PhotoImage, TclError
    tk.ttk, tk.messagebox, tk.filedialog = ttk, mb, fd
    for n in ("Frame", "Label", "Button", "Entry", "Combobox", "Spinbox", "Checkbutton", "Scrollbar"):
        setattr(ttk, n, type(n, (Widget,), {}))
    ttk.Treeview, ttk.Notebook, ttk.Style = Treeview, Notebook, Style

    def catat(jenis, nilai=None):
        def f(judul="", pesan="", **_):
            PESAN.append((jenis, judul, pesan))
            return JAWABAN.get(jenis, True) if nilai is None else nilai
        return f
    for j in ("showinfo", "showwarning", "showerror", "askyesno"):
        setattr(mb, j, catat(j))
    fd.askopenfilename = lambda **k: ""
    fd.asksaveasfilename = lambda **k: ""
    st.ScrolledText = type("ScrolledText", (Text,), {})
    sys.modules.update({"tkinter": tk, "tkinter.ttk": ttk, "tkinter.messagebox": mb,
                        "tkinter.filedialog": fd, "tkinter.scrolledtext": st})
    return tk
