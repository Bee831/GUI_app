from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import List, Optional

from models import DomainError, Klient, Produkt, Zamowienie
from storage import MagazynDanych


class SklepDesktopApp(tk.Tk):
    """Główne okno aplikacji desktopowej (Tkinter) do obsługi klientów, produktów i zamówień."""

    def __init__(self, magazyn: Optional[MagazynDanych] = None) -> None:
        super().__init__()
        self.title("Menedżer Zamówień i Magazynu — Aplikacja Desktopowa")
        self.geometry("1040x680")
        self.minsize(880, 560)

        self.magazyn = magazyn or MagazynDanych("dane_sklepu.json")
        self.klienci: List[Klient] = []
        self.produkty: List[Produkt] = []
        self.zamowienia: List[Zamowienie] = []

        # Koszyk bieżącego nowego zamówienia: lista krotek (Produkt, ilosc)
        self.koszyk: List[tuple[Produkt, int]] = []

        self._wczytaj_stan()
        self._zbuduj_interfejs()
        self._odswiez_wszystko()

    def _wczytaj_stan(self) -> None:
        try:
            self.klienci, self.produkty, self.zamowienia = self.magazyn.wczytaj()
        except DomainError as err:
            messagebox.showerror("Błąd danych", str(err))
            self.klienci, self.produkty, self.zamowienia = [], [], []

    def _zapisz_stan(self, pokaz_komunikat: bool = False) -> None:
        try:
            self.magazyn.zapisz(self.klienci, self.produkty, self.zamowienia)
            if pokaz_komunikat:
                messagebox.showinfo("Zapisano", "Dane zostały zapisane do pliku JSON.")
        except OSError as err:
            messagebox.showerror("Błąd zapisu", f"Nie udało się zapisać danych:\n{err}")

    def _zbuduj_interfejs(self) -> None:
        top_bar = ttk.Frame(self, padding=(12, 8))
        top_bar.pack(fill=tk.X)

        self.lbl_podsumowanie = ttk.Label(
            top_bar,
            text="",
            font=("Segoe UI", 10, "bold"),
        )
        self.lbl_podsumowanie.pack(side=tk.LEFT)

        ttk.Button(
            top_bar,
            text="Zapisz teraz",
            command=lambda: self._zapisz_stan(pokaz_komunikat=True),
        ).pack(side=tk.RIGHT)

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 12))

        self.tab_zamowienia = ttk.Frame(self.notebook, padding=12)
        self.tab_produkty = ttk.Frame(self.notebook, padding=12)
        self.tab_klienci = ttk.Frame(self.notebook, padding=12)

        self.notebook.add(self.tab_zamowienia, text="Zamówienia")
        self.notebook.add(self.tab_produkty, text="Produkty i Magazyn")
        self.notebook.add(self.tab_klienci, text="Klienci")

        self._buduj_zakladke_zamowienia()
        self._buduj_zakladke_produkty()
        self._buduj_zakladke_klienci()

    # ------------------------------------------------------------------
    # ZAKŁADKA 1: ZAMÓWIENIA
    # ------------------------------------------------------------------
    def _buduj_zakladke_zamowienia(self) -> None:
        left_panel = ttk.LabelFrame(self.tab_zamowienia, text="Nowe zamówienie", padding=10)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        right_panel = ttk.LabelFrame(self.tab_zamowienia, text="Lista złożonych zamówień", padding=10)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(8, 0))

        # Wybór klienta
        row_klient = ttk.Frame(left_panel)
        row_klient.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(row_klient, text="Klient:", width=12).pack(side=tk.LEFT)
        self.cmb_klient = ttk.Combobox(row_klient, state="readonly")
        self.cmb_klient.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Wybór produktu i ilości do koszyka
        row_prod = ttk.Frame(left_panel)
        row_prod.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(row_prod, text="Produkt:", width=12).pack(side=tk.LEFT)
        self.cmb_produkt = ttk.Combobox(row_prod, state="readonly")
        self.cmb_produkt.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))

        ttk.Label(row_prod, text="Ilość:").pack(side=tk.LEFT)
        self.spn_ilosc = ttk.Spinbox(row_prod, from_=1, to=999, width=6)
        self.spn_ilosc.set("1")
        self.spn_ilosc.pack(side=tk.LEFT, padx=(4, 6))

        ttk.Button(row_prod, text="Dodaj do koszyka", command=self._dodaj_do_koszyka).pack(side=tk.LEFT)

        # Lista pozycji w koszyku
        ttk.Label(left_panel, text="Pozycje w bieżącym zamówieniu:").pack(anchor=tk.W, pady=(4, 4))
        self.lst_koszyk = tk.Listbox(left_panel, height=8)
        self.lst_koszyk.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        koszyk_btns = ttk.Frame(left_panel)
        koszyk_btns.pack(fill=tk.X, pady=(0, 8))
        ttk.Button(koszyk_btns, text="Usuń pozycję", command=self._usun_pozycje_z_koszyka).pack(side=tk.LEFT)
        ttk.Button(koszyk_btns, text="Wyczyść koszyk", command=self._wyczysc_koszyk).pack(side=tk.LEFT, padx=6)
        ttk.Button(koszyk_btns, text="Złóż zamówienie", command=self._zloz_zamowienie).pack(side=tk.RIGHT)

        # Tabela zamówień po prawej stronie
        cols_z = ("id", "klient", "data", "status", "kwota")
        self.tree_zamowienia = ttk.Treeview(right_panel, columns=cols_z, show="headings", height=12)
        self.tree_zamowienia.heading("id", text="ID")
        self.tree_zamowienia.heading("klient", text="Klient")
        self.tree_zamowienia.heading("data", text="Data")
        self.tree_zamowienia.heading("status", text="Status")
        self.tree_zamowienia.heading("kwota", text="Do zapłaty")

        self.tree_zamowienia.column("id", width=65, anchor=tk.CENTER)
        self.tree_zamowienia.column("klient", width=150)
        self.tree_zamowienia.column("data", width=115, anchor=tk.CENTER)
        self.tree_zamowienia.column("status", width=90, anchor=tk.CENTER)
        self.tree_zamowienia.column("kwota", width=95, anchor=tk.E)
        self.tree_zamowienia.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
        self.tree_zamowienia.bind("<<TreeviewSelect>>", self._pokaz_szczegoly_zamowienia)

        # Zmiana statusu i usuwanie wybranego zamówienia
        status_bar = ttk.Frame(right_panel)
        status_bar.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(status_bar, text="Nowy status:").pack(side=tk.LEFT)
        self.cmb_status = ttk.Combobox(
            status_bar,
            values=list(Zamowienie.DOZWOLONE_STATUSY),
            state="readonly",
            width=14,
        )
        self.cmb_status.set("Opłacone")
        self.cmb_status.pack(side=tk.LEFT, padx=6)
        ttk.Button(status_bar, text="Zmień status", command=self._zmien_status_zamowienia).pack(side=tk.LEFT)
        ttk.Button(status_bar, text="Usuń zamówienie", command=self._usun_zamowienie).pack(side=tk.RIGHT)

        self.txt_szczegoly_zam = tk.Text(right_panel, height=7, state=tk.DISABLED, wrap=tk.WORD)
        self.txt_szczegoly_zam.pack(fill=tk.X)

    # ------------------------------------------------------------------
    # ZAKŁADKA 2: PRODUKTY I MAGAZYN
    # ------------------------------------------------------------------
    def _buduj_zakladke_produkty(self) -> None:
        form = ttk.LabelFrame(self.tab_produkty, text="Dodaj lub edytuj produkt", padding=10)
        form.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(form, text="ID:").grid(row=0, column=0, sticky=tk.W, padx=(0, 4))
        self.ent_prod_id = ttk.Entry(form, width=10)
        self.ent_prod_id.grid(row=0, column=1, padx=(0, 8))

        ttk.Label(form, text="Nazwa:").grid(row=0, column=2, sticky=tk.W, padx=(0, 4))
        self.ent_prod_nazwa = ttk.Entry(form, width=22)
        self.ent_prod_nazwa.grid(row=0, column=3, padx=(0, 8))

        ttk.Label(form, text="Netto (zł):").grid(row=0, column=4, sticky=tk.W, padx=(0, 4))
        self.ent_prod_cena = ttk.Entry(form, width=9)
        self.ent_prod_cena.grid(row=0, column=5, padx=(0, 8))

        ttk.Label(form, text="VAT (%):").grid(row=0, column=6, sticky=tk.W, padx=(0, 4))
        self.ent_prod_vat = ttk.Entry(form, width=6)
        self.ent_prod_vat.insert(0, "23")
        self.ent_prod_vat.grid(row=0, column=7, padx=(0, 8))

        ttk.Label(form, text="Stan:").grid(row=0, column=8, sticky=tk.W, padx=(0, 4))
        self.ent_prod_stan = ttk.Entry(form, width=7)
        self.ent_prod_stan.grid(row=0, column=9, padx=(0, 8))

        ttk.Button(form, text="Zapisz produkt", command=self._dodaj_lub_aktualizuj_produkt).grid(
            row=0, column=10
        )

        actions_p = ttk.Frame(self.tab_produkty)
        actions_p.pack(fill=tk.X, pady=(0, 8))
        ttk.Button(actions_p, text="Wczytaj zaznaczony do edycji", command=self._wczytaj_produkt_do_edycji).pack(
            side=tk.LEFT
        )
        ttk.Button(actions_p, text="Wyczyść pola", command=self._wyczysc_formularz_produktu).pack(
            side=tk.LEFT, padx=6
        )
        ttk.Button(actions_p, text="Usuń zaznaczony produkt", command=self._usun_produkt).pack(
            side=tk.RIGHT
        )

        cols_p = ("id", "nazwa", "netto", "vat", "brutto", "stan")
        self.tree_produkty = ttk.Treeview(self.tab_produkty, columns=cols_p, show="headings", height=16)
        self.tree_produkty.heading("id", text="ID")
        self.tree_produkty.heading("nazwa", text="Nazwa produktu")
        self.tree_produkty.heading("netto", text="Netto (zł)")
        self.tree_produkty.heading("vat", text="VAT (%)")
        self.tree_produkty.heading("brutto", text="Brutto (zł)")
        self.tree_produkty.heading("stan", text="Stan mag.")

        for col, w, anc in [
            ("id", 70, tk.CENTER),
            ("nazwa", 280, tk.W),
            ("netto", 110, tk.E),
            ("vat", 80, tk.CENTER),
            ("brutto", 110, tk.E),
            ("stan", 95, tk.CENTER),
        ]:
            self.tree_produkty.column(col, width=w, anchor=anc)

        self.tree_produkty.pack(fill=tk.BOTH, expand=True)
        self.tree_produkty.bind("<<TreeviewSelect>>", self._wczytaj_produkt_do_edycji)

    # ------------------------------------------------------------------
    # ZAKŁADKA 3: KLIENCI
    # ------------------------------------------------------------------
    def _buduj_zakladke_klienci(self) -> None:
        form = ttk.LabelFrame(self.tab_klienci, text="Dodaj lub edytuj klienta", padding=10)
        form.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(form, text="ID:").grid(row=0, column=0, sticky=tk.W, padx=(0, 4))
        self.ent_kl_id = ttk.Entry(form, width=10)
        self.ent_kl_id.grid(row=0, column=1, padx=(0, 8))

        ttk.Label(form, text="Imię i nazwisko:").grid(row=0, column=2, sticky=tk.W, padx=(0, 4))
        self.ent_kl_nazwa = ttk.Entry(form, width=22)
        self.ent_kl_nazwa.grid(row=0, column=3, padx=(0, 8))

        ttk.Label(form, text="E-mail:").grid(row=0, column=4, sticky=tk.W, padx=(0, 4))
        self.ent_kl_email = ttk.Entry(form, width=22)
        self.ent_kl_email.grid(row=0, column=5, padx=(0, 8))

        ttk.Label(form, text="Rabat (%):").grid(row=0, column=6, sticky=tk.W, padx=(0, 4))
        self.ent_kl_rabat = ttk.Entry(form, width=7)
        self.ent_kl_rabat.insert(0, "0")
        self.ent_kl_rabat.grid(row=0, column=7, padx=(0, 8))

        ttk.Button(form, text="Zapisz klienta", command=self._dodaj_lub_aktualizuj_klienta).grid(
            row=0, column=8
        )

        actions_k = ttk.Frame(self.tab_klienci)
        actions_k.pack(fill=tk.X, pady=(0, 8))
        ttk.Button(actions_k, text="Wczytaj zaznaczonego do edycji", command=self._wczytaj_klienta_do_edycji).pack(
            side=tk.LEFT
        )
        ttk.Button(actions_k, text="Wyczyść pola", command=self._wyczysc_formularz_klienta).pack(
            side=tk.LEFT, padx=6
        )
        ttk.Button(actions_k, text="Usuń zaznaczonego klienta", command=self._usun_klienta).pack(
            side=tk.RIGHT
        )

        cols_k = ("id", "nazwa", "email", "rabat", "liczba_zam", "wydano")
        self.tree_klienci = ttk.Treeview(self.tab_klienci, columns=cols_k, show="headings", height=16)
        self.tree_klienci.heading("id", text="ID")
        self.tree_klienci.heading("nazwa", text="Imię i nazwisko")
        self.tree_klienci.heading("email", text="E-mail")
        self.tree_klienci.heading("rabat", text="Rabat")
        self.tree_klienci.heading("liczba_zam", text="Zamówienia")
        self.tree_klienci.heading("wydano", text="Suma (brutto)")

        for col, w, anc in [
            ("id", 70, tk.CENTER),
            ("nazwa", 220, tk.W),
            ("email", 230, tk.W),
            ("rabat", 80, tk.CENTER),
            ("liczba_zam", 100, tk.CENTER),
            ("wydano", 120, tk.E),
        ]:
            self.tree_klienci.column(col, width=w, anchor=anc)

        self.tree_klienci.pack(fill=tk.BOTH, expand=True)
        self.tree_klienci.bind("<<TreeviewSelect>>", self._wczytaj_klienta_do_edycji)

    # ------------------------------------------------------------------
    # LOGIKA ZDARZEŃ UI — ZAMÓWIENIA I KOSZYK
    # ------------------------------------------------------------------
    def _dodaj_do_koszyka(self) -> None:
        if not self.produkty:
            messagebox.showwarning("Brak produktów", "Najpierw dodaj produkt w zakładce Produkty.")
            return
        idx = self.cmb_produkt.current()
        if idx < 0 or idx >= len(self.produkty):
            messagebox.showwarning("Wybór produktu", "Wybierz produkt z listy.")
            return

        try:
            ilosc = int(self.spn_ilosc.get())
            if ilosc <= 0:
                raise DomainError("Ilość musi być większa od zera.")
        except (ValueError, DomainError) as err:
            messagebox.showerror("Błędna ilość", str(err))
            return

        produkt = self.produkty[idx]
        w_koszyku = sum(q for p, q in self.koszyk if p.id_produktu == produkt.id_produktu)
        if w_koszyku + ilosc > produkt.stan_magazynowy:
            messagebox.showwarning(
                "Brak stanu",
                f"Dostępne na magazynie: {produkt.stan_magazynowy} szt. (w koszyku już: {w_koszyku}).",
            )
            return

        self.koszyk.append((produkt, ilosc))
        self._odswiez_koszyk()

    def _usun_pozycje_z_koszyka(self) -> None:
        sel = self.lst_koszyk.curselection()
        if not sel:
            messagebox.showwarning("Wybierz pozycję", "Zaznacz pozycję w koszyku, którą chcesz usunąć.")
            return
        self.koszyk.pop(sel[0])
        self._odswiez_koszyk()

    def _wyczysc_koszyk(self) -> None:
        self.koszyk.clear()
        self._odswiez_koszyk()

    def _zloz_zamowienie(self) -> None:
        if not self.klienci:
            messagebox.showwarning("Brak klientów", "Najpierw dodaj klienta w zakładce Klienci.")
            return
        idx_kl = self.cmb_klient.current()
        if idx_kl < 0 or idx_kl >= len(self.klienci):
            messagebox.showwarning("Wybór klienta", "Wybierz klienta składającego zamówienie.")
            return
        if not self.koszyk:
            messagebox.showwarning("Pusty koszyk", "Dodaj co najmniej jeden produkt do zamówienia.")
            return

        klient = self.klienci[idx_kl]
        numer = len(self.zamowienia) + 1
        id_zam = f"Z{numer:02d}"
        while any(z.id_zamowienia == id_zam for z in self.zamowienia):
            numer += 1
            id_zam = f"Z{numer:02d}"

        try:
            zam = Zamowienie(id_zamowienia=id_zam, klient=klient, status="Nowe")
            for prod, ilosc in self.koszyk:
                zam.dodaj_pozycje(prod, ilosc)
        except DomainError as err:
            messagebox.showerror("Nie można złożyć zamówienia", str(err))
            return

        self.zamowienia.append(zam)
        self.koszyk.clear()
        self._zapisz_stan()
        self._odswiez_wszystko()
        messagebox.showinfo(
            "Zamówienie złożone",
            f"Utworzono zamówienie {zam.id_zamowienia} dla {klient.imie_nazwisko}\n"
            f"Kwota do zapłaty: {zam.wartosc_po_rabacie_brutto:.2f} zł",
        )

    def _zmien_status_zamowienia(self) -> None:
        sel = self.tree_zamowienia.selection()
        if not sel:
            messagebox.showwarning("Wybierz zamówienie", "Zaznacz zamówienie na liście.")
            return
        id_zam = self.tree_zamowienia.item(sel[0], "values")[0]
        nowy_status = self.cmb_status.get()
        zam = next((z for z in self.zamowienia if z.id_zamowienia == id_zam), None)
        if zam is None:
            return

        try:
            zam.zmien_status(nowy_status)
        except DomainError as err:
            messagebox.showerror("Błąd zmiany statusu", str(err))
            return

        self._zapisz_stan()
        self._odswiez_wszystko()
        self._pokaz_szczegoly_zamowienia()

    def _usun_zamowienie(self) -> None:
        sel = self.tree_zamowienia.selection()
        if not sel:
            messagebox.showwarning("Wybierz zamówienie", "Zaznacz zamówienie na liście, które chcesz usunąć.")
            return
        id_zam = self.tree_zamowienia.item(sel[0], "values")[0]
        zam = next((z for z in self.zamowienia if z.id_zamowienia == id_zam), None)
        if zam is None:
            return

        potwierdz = messagebox.askyesno(
            "Potwierdź usunięcie",
            f"Usunąć zamówienie {zam.id_zamowienia} klienta {zam.klient.imie_nazwisko}?\n"
            "Jeśli zamówienie nie było anulowane, zarezerwowany towar wróci na magazyn.",
        )
        if not potwierdz:
            return

        if zam.status != "Anulowane":
            for poz in zam.pozycje:
                poz.produkt.zwroc_do_magazynu(poz.ilosc)

        zam.klient.odepnij_zamowienie(zam)
        self.zamowienia.remove(zam)
        self._zapisz_stan()
        self._odswiez_wszystko()
        self._pokaz_szczegoly_zamowienia()

    # ------------------------------------------------------------------
    # LOGIKA ZDARZEŃ UI — PRODUKTY
    # ------------------------------------------------------------------
    def _wczytaj_produkt_do_edycji(self, _event: object = None) -> None:
        sel = self.tree_produkty.selection()
        if not sel:
            return
        prod_id = str(self.tree_produkty.item(sel[0], "values")[0])
        prod = next((p for p in self.produkty if p.id_produktu == prod_id), None)
        if prod is None:
            return

        self.ent_prod_id.delete(0, tk.END)
        self.ent_prod_id.insert(0, prod.id_produktu)

        self.ent_prod_nazwa.delete(0, tk.END)
        self.ent_prod_nazwa.insert(0, prod.nazwa)

        self.ent_prod_cena.delete(0, tk.END)
        self.ent_prod_cena.insert(0, f"{prod.cena_netto:.2f}")

        self.ent_prod_vat.delete(0, tk.END)
        self.ent_prod_vat.insert(0, f"{prod.vat_procent:.0f}")

        self.ent_prod_stan.delete(0, tk.END)
        self.ent_prod_stan.insert(0, str(prod.stan_magazynowy))

    def _wyczysc_formularz_produktu(self) -> None:
        for ent in (self.ent_prod_id, self.ent_prod_nazwa, self.ent_prod_cena, self.ent_prod_stan):
            ent.delete(0, tk.END)
        self.ent_prod_vat.delete(0, tk.END)
        self.ent_prod_vat.insert(0, "23")

    def _dodaj_lub_aktualizuj_produkt(self) -> None:
        try:
            cena = float(self.ent_prod_cena.get().replace(",", "."))
            vat = float(self.ent_prod_vat.get().replace(",", "."))
            stan = int(self.ent_prod_stan.get())
            prod_id = self.ent_prod_id.get().strip()
            istniejacy = next((p for p in self.produkty if p.id_produktu == prod_id), None)

            if istniejacy is not None:
                istniejacy.aktualizuj(
                    nazwa=self.ent_prod_nazwa.get(),
                    cena_netto=cena,
                    vat_procent=vat,
                    stan_magazynowy=stan,
                )
            else:
                nowy = Produkt(
                    id_produktu=prod_id,
                    nazwa=self.ent_prod_nazwa.get(),
                    cena_netto=cena,
                    vat_procent=vat,
                    stan_magazynowy=stan,
                )
                self.produkty.append(nowy)
        except ValueError:
            messagebox.showerror("Błędne dane", "Cena i VAT muszą być liczbami, a stan liczbą całkowitą.")
            return
        except DomainError as err:
            messagebox.showerror("Błąd walidacji produktu", str(err))
            return

        self._wyczysc_formularz_produktu()
        self._zapisz_stan()
        self._odswiez_wszystko()

    def _usun_produkt(self) -> None:
        sel = self.tree_produkty.selection()
        prod_id = (
            str(self.tree_produkty.item(sel[0], "values")[0])
            if sel
            else self.ent_prod_id.get().strip()
        )
        if not prod_id:
            messagebox.showwarning("Wybierz produkt", "Zaznacz produkt w tabeli lub wpisz jego ID.")
            return

        prod = next((p for p in self.produkty if p.id_produktu == prod_id), None)
        if prod is None:
            messagebox.showerror("Nie znaleziono", f"Produkt o ID '{prod_id}' nie istnieje.")
            return

        uzyty_w_zamowieniu = any(
            poz.produkt.id_produktu == prod_id
            for zam in self.zamowienia
            for poz in zam.pozycje
        )
        if uzyty_w_zamowieniu:
            messagebox.showwarning(
                "Produkt w zamówieniach",
                f"Nie można usunąć produktu '{prod.nazwa}' ({prod_id}), ponieważ występuje w istniejących zamówieniach.",
            )
            return

        potwierdz = messagebox.askyesno(
            "Potwierdź usunięcie",
            f"Czy na pewno chcesz usunąć produkt '{prod.nazwa}' ({prod_id})?",
        )
        if not potwierdz:
            return

        self.produkty.remove(prod)
        self.koszyk = [(p, q) for p, q in self.koszyk if p.id_produktu != prod_id]
        self._wyczysc_formularz_produktu()
        self._zapisz_stan()
        self._odswiez_wszystko()

    # ------------------------------------------------------------------
    # LOGIKA ZDARZEŃ UI — KLIENCI
    # ------------------------------------------------------------------
    def _wczytaj_klienta_do_edycji(self, _event: object = None) -> None:
        sel = self.tree_klienci.selection()
        if not sel:
            return
        kl_id = str(self.tree_klienci.item(sel[0], "values")[0])
        klient = next((k for k in self.klienci if k.id_klienta == kl_id), None)
        if klient is None:
            return

        self.ent_kl_id.delete(0, tk.END)
        self.ent_kl_id.insert(0, klient.id_klienta)

        self.ent_kl_nazwa.delete(0, tk.END)
        self.ent_kl_nazwa.insert(0, klient.imie_nazwisko)

        self.ent_kl_email.delete(0, tk.END)
        self.ent_kl_email.insert(0, klient.email)

        self.ent_kl_rabat.delete(0, tk.END)
        self.ent_kl_rabat.insert(0, f"{klient.rabat_procent:.0f}")

    def _wyczysc_formularz_klienta(self) -> None:
        for ent in (self.ent_kl_id, self.ent_kl_nazwa, self.ent_kl_email):
            ent.delete(0, tk.END)
        self.ent_kl_rabat.delete(0, tk.END)
        self.ent_kl_rabat.insert(0, "0")

    def _dodaj_lub_aktualizuj_klienta(self) -> None:
        kl_id = self.ent_kl_id.get().strip()
        istniejacy = next((k for k in self.klienci if k.id_klienta == kl_id), None)

        try:
            rabat = float(self.ent_kl_rabat.get().replace(",", "."))
            if istniejacy is not None:
                istniejacy.aktualizuj(
                    imie_nazwisko=self.ent_kl_nazwa.get(),
                    email=self.ent_kl_email.get(),
                    rabat_procent=rabat,
                )
            else:
                klient = Klient(
                    id_klienta=kl_id,
                    imie_nazwisko=self.ent_kl_nazwa.get(),
                    email=self.ent_kl_email.get(),
                    rabat_procent=rabat,
                )
                self.klienci.append(klient)
        except ValueError:
            messagebox.showerror("Błędny rabat", "Rabat musi być liczbą.")
            return
        except DomainError as err:
            messagebox.showerror("Błąd walidacji klienta", str(err))
            return

        self._wyczysc_formularz_klienta()
        self._zapisz_stan()
        self._odswiez_wszystko()

    def _usun_klienta(self) -> None:
        sel = self.tree_klienci.selection()
        kl_id = (
            str(self.tree_klienci.item(sel[0], "values")[0])
            if sel
            else self.ent_kl_id.get().strip()
        )
        if not kl_id:
            messagebox.showwarning("Wybierz klienta", "Zaznacz klienta w tabeli lub wpisz jego ID.")
            return

        klient = next((k for k in self.klienci if k.id_klienta == kl_id), None)
        if klient is None:
            messagebox.showerror("Nie znaleziono", f"Klient o ID '{kl_id}' nie istnieje.")
            return

        if any(z.klient.id_klienta == kl_id for z in self.zamowienia):
            messagebox.showwarning(
                "Klient ma zamówienia",
                f"Nie można usunąć klienta '{klient.imie_nazwisko}' ({kl_id}), ponieważ posiada przypisane zamówienia.",
            )
            return

        potwierdz = messagebox.askyesno(
            "Potwierdź usunięcie",
            f"Czy na pewno chcesz usunąć klienta '{klient.imie_nazwisko}' ({kl_id})?",
        )
        if not potwierdz:
            return

        self.klienci.remove(klient)
        self._wyczysc_formularz_klienta()
        self._zapisz_stan()
        self._odswiez_wszystko()

    # ------------------------------------------------------------------
    # ODŚWIEŻANIE WIDOKÓW
    # ------------------------------------------------------------------
    def _pokaz_szczegoly_zamowienia(self, _event: object = None) -> None:
        sel = self.tree_zamowienia.selection()
        self.txt_szczegoly_zam.configure(state=tk.NORMAL)
        self.txt_szczegoly_zam.delete("1.0", tk.END)

        if not sel:
            self.txt_szczegoly_zam.configure(state=tk.DISABLED)
            return

        id_zam = self.tree_zamowienia.item(sel[0], "values")[0]
        zam = next((z for z in self.zamowienia if z.id_zamowienia == id_zam), None)
        if zam is None:
            self.txt_szczegoly_zam.configure(state=tk.DISABLED)
            return

        linie = [
            f"Zamówienie {zam.id_zamowienia} | Status: {zam.status} | Data: {zam.data_utworzenia}",
            f"Klient: {zam.klient.imie_nazwisko} ({zam.klient.email}) | Rabat: {zam.klient.rabat_procent:.0f}%",
            "Pozycje:",
        ]
        for poz in zam.pozycje:
            linie.append(
                f"  - {poz.produkt.nazwa} x{poz.ilosc} = {poz.wartosc_brutto:.2f} zł brutto"
            )
        linie.append(f"Razem brutto: {zam.wartosc_brutto:.2f} zł | Rabat: -{zam.kwota_rabatu:.2f} zł")
        linie.append(f"Do zapłaty: {zam.wartosc_po_rabacie_brutto:.2f} zł")

        self.txt_szczegoly_zam.insert("1.0", "\n".join(linie))
        self.txt_szczegoly_zam.configure(state=tk.DISABLED)

    def _odswiez_koszyk(self) -> None:
        self.lst_koszyk.delete(0, tk.END)
        for prod, ilosc in self.koszyk:
            self.lst_koszyk.insert(
                tk.END,
                f"{prod.nazwa} x{ilosc} ({round(prod.cena_brutto * ilosc, 2):.2f} zł brutto)",
            )

    def _odswiez_wszystko(self) -> None:
        przychod = sum(
            z.wartosc_po_rabacie_brutto for z in self.zamowienia if z.status != "Anulowane"
        )
        self.lbl_podsumowanie.config(
            text=(
                f"Klienci: {len(self.klienci)}  |  "
                f"Produkty: {len(self.produkty)}  |  "
                f"Zamówienia: {len(self.zamowienia)}  |  "
                f"Łączna wartość aktywnych zamówień: {przychod:.2f} zł"
            )
        )

        self.cmb_klient["values"] = [
            f"{k.id_klienta} — {k.imie_nazwisko} (rabat {k.rabat_procent:.0f}%)"
            for k in self.klienci
        ]
        if self.klienci and self.cmb_klient.current() < 0:
            self.cmb_klient.current(0)
        elif not self.klienci:
            self.cmb_klient.set("")

        self.cmb_produkt["values"] = [
            f"{p.id_produktu} — {p.nazwa} ({p.cena_brutto:.2f} zł brutto, stan: {p.stan_magazynowy})"
            for p in self.produkty
        ]
        if self.produkty and self.cmb_produkt.current() < 0:
            self.cmb_produkt.current(0)
        elif not self.produkty:
            self.cmb_produkt.set("")

        for tree in (self.tree_zamowienia, self.tree_produkty, self.tree_klienci):
            for item in tree.get_children():
                tree.delete(item)

        for z in self.zamowienia:
            self.tree_zamowienia.insert(
                "",
                tk.END,
                values=(
                    z.id_zamowienia,
                    z.klient.imie_nazwisko,
                    z.data_utworzenia,
                    z.status,
                    f"{z.wartosc_po_rabacie_brutto:.2f} zł",
                ),
            )

        for p in self.produkty:
            self.tree_produkty.insert(
                "",
                tk.END,
                values=(
                    p.id_produktu,
                    p.nazwa,
                    f"{p.cena_netto:.2f}",
                    f"{p.vat_procent:.0f}%",
                    f"{p.cena_brutto:.2f}",
                    p.stan_magazynowy,
                ),
            )

        for k in self.klienci:
            aktywne = [z for z in k.historia_zamowien if z.status != "Anulowane"]
            self.tree_klienci.insert(
                "",
                tk.END,
                values=(
                    k.id_klienta,
                    k.imie_nazwisko,
                    k.email,
                    f"{k.rabat_procent:.0f}%",
                    len(aktywne),
                    f"{k.suma_wydana_brutto:.2f} zł",
                ),
            )

        self._odswiez_koszyk()
