from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Tuple

from models import DomainError, Klient, Produkt, Zamowienie


class MagazynDanych:
    """Odpowiada za trwały zapis i odczyt stanu aplikacji w pliku JSON."""

    def __init__(self, sciezka_pliku: str | Path = "dane_sklepu.json") -> None:
        self.sciezka_pliku = Path(sciezka_pliku)

    def zapisz(
        self,
        klienci: List[Klient],
        produkty: List[Produkt],
        zamowienia: List[Zamowienie],
    ) -> None:
        payload = {
            "klienci": [k.to_dict() for k in klienci],
            "produkty": [p.to_dict() for p in produkty],
            "zamowienia": [z.to_dict() for z in zamowienia],
        }
        self.sciezka_pliku.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def wczytaj(self) -> Tuple[List[Klient], List[Produkt], List[Zamowienie]]:
        if not self.sciezka_pliku.exists():
            return self._dane_startowe()

        try:
            raw = json.loads(self.sciezka_pliku.read_text(encoding="utf-8"))
        except Exception as exc:
            raise DomainError(f"Błąd odczytu pliku danych '{self.sciezka_pliku}': {exc}") from exc

        klienci = [Klient.from_dict(item) for item in raw.get("klienci", [])]
        produkty = [Produkt.from_dict(item) for item in raw.get("produkty", [])]

        klienci_map: Dict[str, Klient] = {k.id_klienta: k for k in klienci}
        produkty_map: Dict[str, Produkt] = {p.id_produktu: p for p in produkty}

        zamowienia = [
            Zamowienie.from_dict(item, klienci_map, produkty_map)
            for item in raw.get("zamowienia", [])
        ]
        return klienci, produkty, zamowienia

    @staticmethod
    def _dane_startowe() -> Tuple[List[Klient], List[Produkt], List[Zamowienie]]:
        k1 = Klient("K01", "Jan Kowalski", "jan.kowalski@example.com", rabat_procent=5.0)
        k2 = Klient("K02", "Anna Nowak", "anna.nowak@example.com", rabat_procent=10.0)

        p1 = Produkt("P01", "Mysz bezprzewodowa", 79.00, 23.0, stan_magazynowy=15)
        p2 = Produkt("P02", "Klawiatura mechaniczna", 249.00, 23.0, stan_magazynowy=8)
        p3 = Produkt("P03", "Kabel USB-C 2m", 29.00, 23.0, stan_magazynowy=30)

        z1 = Zamowienie("Z01", k1, status="Opłacone")
        z1.dodaj_pozycje(p1, 1)
        z1.dodaj_pozycje(p3, 2)

        return [k1, k2], [p1, p2, p3], [z1]
