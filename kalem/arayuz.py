"""Ortak görünüm: renkler, düğmeler, ipuçları."""
import tkinter as tk

PANEL, KENAR, YAZI, VURGU, UZERI, SOLUK = "#FBFBF8", "#D5D6CF", "#22302B", "#0F6B57", "#E6ECE8", "#6C7771"
SIMGE = "Segoe MDL2 Assets"


class Dugme(tk.Frame):
    """Düz düğme: isteğe bağlı simge ve yazı, seçili durumu, ipucu."""
    def __init__(self, ust, yazi="", simge=None, is_=None, ipucu=None, yazi_tipi=("Segoe UI", 10), zemin=PANEL, pay=(8, 4), olcek=1.0):
        super().__init__(ust, bg=zemin, highlightthickness=1, highlightbackground=zemin, highlightcolor="#E0A100", takefocus=True, cursor="hand2")
        self.zemin, self.is_, self.secili, self.etkin, self.parcalar = zemin, is_, False, True, []
        if simge:
            self.parcalar.append(tk.Label(self, text=simge, font=(SIMGE, 14 if yazi else 12), bg=zemin, fg=YAZI))
        if yazi:
            self.parcalar.append(tk.Label(self, text=yazi, font=yazi_tipi, bg=zemin, fg=YAZI))
        for i, p in enumerate(self.parcalar):
            p.pack(padx=int(pay[0] * olcek), pady=(int(pay[1] * olcek) if i == 0 else 0, int(pay[1] * olcek) if i == len(self.parcalar) - 1 else int(2 * olcek)))
        for p in [self] + self.parcalar:
            p.bind("<Button-1>", self._bas)
        self.bind("<Enter>", lambda e: self._boya(True))
        self.bind("<Leave>", lambda e: self._boya(False))
        self.bind("<space>", self._bas)
        self.bind("<Return>", self._bas)
        if ipucu:
            Ipucu(self, ipucu)

    def _bas(self, e=None):
        if self.etkin and self.is_:
            self.is_()
        return "break"

    def _boya(self, uzerinde=False):
        z = VURGU if self.secili else UZERI if uzerinde and self.etkin else self.zemin
        y = "white" if self.secili else YAZI if self.etkin else "#B4BBB7"
        self.configure(bg=z, highlightbackground=z)
        for p in self.parcalar:
            p.configure(bg=z, fg=y)

    def durum(self, secili=None, etkin=None):
        self.secili = self.secili if secili is None else secili
        self.etkin = self.etkin if etkin is None else etkin
        self._boya()


class Ipucu:
    def __init__(self, hedef, yazi):
        self.hedef, self.yazi, self.p, self.no = hedef, yazi, None, None
        hedef.bind("<Enter>", self._bekle, add="+")
        hedef.bind("<Leave>", self._kapat, add="+")
        hedef.bind("<Button-1>", self._kapat, add="+")
        hedef.bind("<Destroy>", self._kapat, add="+")

    def _bekle(self, e):
        self._kapat()
        self.no = self.hedef.after(600, self._ac)

    def _ac(self):
        h = self.hedef
        self.p = p = tk.Toplevel(h)
        p.wm_overrideredirect(True)
        p.wm_attributes("-topmost", True)
        tk.Label(p, text=self.yazi, bg=YAZI, fg="white", font=("Segoe UI", 9), padx=8, pady=4, wraplength=320, justify="left").pack()
        p.update_idletasks()
        x = h.winfo_rootx() - p.winfo_reqwidth() - 8
        p.wm_geometry(f"+{x if x > 0 else h.winfo_rootx() + h.winfo_width() + 8}+{h.winfo_rooty()}")

    def _kapat(self, e=None):
        if self.no:
            try:
                self.hedef.after_cancel(self.no)
            except tk.TclError:
                pass
            self.no = None
        if self.p:
            self.p.destroy()
            self.p = None


def kutu_pencere(ust):
    """Kenarlıklı, başlıksız, hep üstte duran küçük pencere. (pencere, içerik) döndürür."""
    p = tk.Toplevel(ust)
    p.wm_withdraw()
    p.wm_overrideredirect(True)
    p.wm_attributes("-topmost", True)
    p.configure(bg=KENAR)
    i = tk.Frame(p, bg=PANEL)
    i.pack(padx=1, pady=1)
    return p, i
