from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List


class DomainError(ValueError):
    """Wyjątek domenowy dla błędnych danych lub operacji biznesowych."""


@dataclass
class Produkt:
    """Reprezentuje produkt dostępny w ofercie."""

    id_produktu: str
    nazwa: str
    cena_netto: float
    vat_procent: float = 23.0
    stan_magazynowy: int = 0

    def __post_init__(self) -> None:
        self.id_produktu = self.id_produktu.strip()
        self.nazwa = self.nazwa.strip()
        if not self.id_produktu:
            raise DomainError("ID produktu nie może być puste.")
        if not self.nazwa:
            raise DomainError("Nazwa produktu nie może być pusta.")
        if self.cena_netto < 0:
            raise DomainError("Cena netto nie może być ujemna.")
        if self.vat_procent < 0 or self.vat_procent > 100:
            raise DomainError("Stawka VAT musi mieścić się w zakresie 0–100%.")
        if self.stan_magazynowy < 0:
            raise DomainError("Stan magazynowy nie może być ujemny.")

    @property
    def cena_brutto(self) -> float:
        return round(self.cena_netto * (1.0 + self.vat_procent / 100.0), 2)

    def aktualizuj(
        self,
        nazwa: str,
        cena_netto: float,
        vat_procent: float,
        stan_magazynowy: int,
    ) -> None:
        walidowany = Produkt(
            id_produktu=self.id_produktu,
            nazwa=nazwa,
            cena_netto=cena_netto,
            vat_procent=vat_procent,
            stan_magazynowy=stan_magazynowy,
        )
        self.nazwa = walidowany.nazwa
        self.cena_netto = walidowany.cena_netto
        self.vat_procent = walidowany.vat_procent
        self.stan_magazynowy = walidowany.stan_magazynowy

    def zarezerwuj(self, ilosc: int) -> None:
        if ilosc <= 0:
            raise DomainError("Ilość musi być większa od zera.")
        if ilosc > self.stan_magazynowy:
            raise DomainError(
                f"Za mało towaru '{self.nazwa}' na magazynie "
                f"(dostępne: {self.stan_magazynowy}, żądane: {ilosc})."
            )
        self.stan_magazynowy -= ilosc

    def zwroc_do_magazynu(self, ilosc: int) -> None:
        if ilosc <= 0:
            raise DomainError("Ilość zwracana musi być większa od zera.")
        self.stan_magazynowy += ilosc

    def to_dict(self) -> dict:
        return {
            "id_produktu": self.id_produktu,
            "nazwa": self.nazwa,
            "cena_netto": self.cena_netto,
            "vat_procent": self.vat_procent,
            "stan_magazynowy": self.stan_magazynowy,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Produkt:
        return cls(
            id_produktu=data["id_produktu"],
            nazwa=data["nazwa"],
            cena_netto=float(data["cena_netto"]),
            vat_procent=float(data.get("vat_procent", 23.0)),
            stan_magazynowy=int(data.get("stan_magazynowy", 0)),
        )


@dataclass
class Klient:
    """Reprezentuje klienta składającego zamówienia."""

    id_klienta: str
    imie_nazwisko: str
    email: str
    rabat_procent: float = 0.0
    historia_zamowien: List[Zamowienie] = field(default_factory=list, repr=False)

    def __post_init__(self) -> None:
        self.id_klienta = self.id_klienta.strip()
        self.imie_nazwisko = self.imie_nazwisko.strip()
        self.email = self.email.strip()
        if not self.id_klienta:
            raise DomainError("ID klienta nie może być puste.")
        if not self.imie_nazwisko:
            raise DomainError("Imię i nazwisko klienta jest wymagane.")
        if "@" not in self.email or "." not in self.email.split("@")[-1]:
            raise DomainError("Podaj poprawny adres e-mail klienta.")
        if self.rabat_procent < 0 or self.rabat_procent > 50:
            raise DomainError("Rabat klienta musi mieścić się w zakresie 0–50%.")

    def aktualizuj(self, imie_nazwisko: str, email: str, rabat_procent: float) -> None:
        walidowany = Klient(
            id_klienta=self.id_klienta,
            imie_nazwisko=imie_nazwisko,
            email=email,
            rabat_procent=rabat_procent,
        )
        self.imie_nazwisko = walidowany.imie_nazwisko
        self.email = walidowany.email
        self.rabat_procent = walidowany.rabat_procent

    def przypisz_zamowienie(self, zamowienie: Zamowienie) -> None:
        if zamowienie not in self.historia_zamowien:
            self.historia_zamowien.append(zamowienie)

    def odepnij_zamowienie(self, zamowienie: Zamowienie) -> None:
        if zamowienie in self.historia_zamowien:
            self.historia_zamowien.remove(zamowienie)

    @property
    def suma_wydana_brutto(self) -> float:
        return round(
            sum(z.wartosc_po_rabacie_brutto for z in self.historia_zamowien if z.status != "Anulowane"),
            2,
        )

    def to_dict(self) -> dict:
        return {
            "id_klienta": self.id_klienta,
            "imie_nazwisko": self.imie_nazwisko,
            "email": self.email,
            "rabat_procent": self.rabat_procent,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Klient:
        return cls(
            id_klienta=data["id_klienta"],
            imie_nazwisko=data["imie_nazwisko"],
            email=data["email"],
            rabat_procent=float(data.get("rabat_procent", 0.0)),
        )


@dataclass
class PozycjaZamowienia:
    """Łączy konkretny Produkt z ilością w ramach Zamówienia (zależność asocjacji)."""

    produkt: Produkt
    ilosc: int

    def __post_init__(self) -> None:
        if self.ilosc <= 0:
            raise DomainError("Ilość w pozycji zamówienia musi być większa od zera.")

    @property
    def wartosc_netto(self) -> float:
        return round(self.produkt.cena_netto * self.ilosc, 2)

    @property
    def wartosc_brutto(self) -> float:
        return round(self.produkt.cena_brutto * self.ilosc, 2)

    def to_dict(self) -> dict:
        return {
            "id_produktu": self.produkt.id_produktu,
            "nazwa_produktu": self.produkt.nazwa,
            "cena_netto_snapshot": self.produkt.cena_netto,
            "vat_procent_snapshot": self.produkt.vat_procent,
            "ilosc": self.ilosc,
        }


@dataclass
class Zamowienie:
    """Agreguje Klienta oraz listę PozycjaZamowienia; zarządza statusem i wyliczeniami."""

    id_zamowienia: str
    klient: Klient
    pozycje: List[PozycjaZamowienia] = field(default_factory=list)
    status: str = "Nowe"
    data_utworzenia: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M"))

    DOZWOLONE_STATUSY = ("Nowe", "Opłacone", "Wysłane", "Anulowane")

    def __post_init__(self) -> None:
        self.id_zamowienia = self.id_zamowienia.strip()
        if not self.id_zamowienia:
            raise DomainError("ID zamówienia nie może być puste.")
        if self.status not in self.DOZWOLONE_STATUSY:
            raise DomainError(f"Nieprawidłowy status zamówienia: {self.status}.")
        self.klient.przypisz_zamowienie(self)

    def dodaj_pozycje(self, produkt: Produkt, ilosc: int) -> None:
        if self.status == "Anulowane":
            raise DomainError("Nie można dodawać pozycji do anulowanego zamówienia.")
        produkt.zarezerwuj(ilosc)
        for poz in self.pozycje:
            if poz.produkt.id_produktu == produkt.id_produktu:
                poz.ilosc += ilosc
                return
        self.pozycje.append(PozycjaZamowienia(produkt=produkt, ilosc=ilosc))

    def usun_pozycje_lub_zmniejsz(self, id_produktu: str, ilosc_do_usuniecia: int | None = None) -> None:
        if self.status == "Anulowane":
            raise DomainError("Nie można modyfikować anulowanego zamówienia.")
        for idx, poz in enumerate(list(self.pozycje)):
            if poz.produkt.id_produktu == id_produktu:
                usun = poz.ilosc if ilosc_do_usuniecia is None else ilosc_do_usuniecia
                if usun <= 0 or usun > poz.ilosc:
                    raise DomainError("Nieprawidłowa ilość do usunięcia z zamówienia.")
                poz.produkt.zwroc_do_magazynu(usun)
                if usun == poz.ilosc:
                    self.pozycje.pop(idx)
                else:
                    poz.ilosc -= usun
                return
        raise DomainError("Nie znaleziono wskazanej pozycji w zamówieniu.")

    def zmien_klienta(self, nowy_klient: Klient) -> None:
        if nowy_klient is self.klient:
            return
        self.klient.odepnij_zamowienie(self)
        self.klient = nowy_klient
        nowy_klient.przypisz_zamowienie(self)

    def zmien_status(self, nowy_status: str) -> None:
        if nowy_status not in self.DOZWOLONE_STATUSY:
            raise DomainError(f"Nieznany status: {nowy_status}.")
        if self.status == "Anulowane" and nowy_status != "Anulowane":
            raise DomainError("Anulowanego zamówienia nie można ponownie aktywować.")
        if nowy_status == "Anulowane" and self.status != "Anulowane":
            for poz in self.pozycje:
                poz.produkt.zwroc_do_magazynu(poz.ilosc)
        self.status = nowy_status

    def anuluj_i_zwroc_stan(self) -> None:
        self.zmien_status("Anulowane")

    @property
    def wartosc_netto(self) -> float:
        return round(sum(p.wartosc_netto for p in self.pozycje), 2)

    @property
    def wartosc_brutto(self) -> float:
        return round(sum(p.wartosc_brutto for p in self.pozycje), 2)

    @property
    def kwota_rabatu(self) -> float:
        return round(self.wartosc_brutto * (self.klient.rabat_procent / 100.0), 2)

    @property
    def wartosc_po_rabacie_brutto(self) -> float:
        return round(self.wartosc_brutto - self.kwota_rabatu, 2)

    def to_dict(self) -> dict:
        return {
            "id_zamowienia": self.id_zamowienia,
            "id_klienta": self.klient.id_klienta,
            "status": self.status,
            "data_utworzenia": self.data_utworzenia,
            "pozycje": [p.to_dict() for p in self.pozycje],
        }

    @classmethod
    def from_dict(
        cls,
        data: dict,
        klienci_map: Dict[str, Klient],
        produkty_map: Dict[str, Produkt],
    ) -> Zamowienie:
        id_klienta = data["id_klienta"]
        if id_klienta not in klienci_map:
            raise DomainError(f"Nie znaleziono klienta o ID '{id_klienta}' dla zamówienia.")
        klient = klienci_map[id_klienta]

        pozycje: List[PozycjaZamowienia] = []
        for raw_poz in data.get("pozycje", []):
            id_prod = raw_poz["id_produktu"]
            ilosc = int(raw_poz["ilosc"])
            if id_prod in produkty_map:
                prod = produkty_map[id_prod]
            else:
                prod = Produkt(
                    id_produktu=id_prod,
                    nazwa=raw_poz.get("nazwa_produktu", f"Produkt {id_prod}"),
                    cena_netto=float(raw_poz.get("cena_netto_snapshot", 0.0)),
                    vat_procent=float(raw_poz.get("vat_procent_snapshot", 23.0)),
                    stan_magazynowy=0,
                )
            pozycje.append(PozycjaZamowienia(produkt=prod, ilosc=ilosc))

        return cls(
            id_zamowienia=data["id_zamowienia"],
            klient=klient,
            pozycje=pozycje,
            status=data.get("status", "Nowe"),
            data_utworzenia=data.get("data_utworzenia", datetime.now().strftime("%Y-%m-%d %H:%M")),
        )
