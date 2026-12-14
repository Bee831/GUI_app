# Menedżer Zamówień i Magazynu — Aplikacja Desktopowa (Python + Tkinter)

## Uruchomienie
Wymagany jest Python 3.10+ (moduł `tkinter` wchodzi w skład standardowej instalacji Pythona na Windows).

```bash
python main.py
```

## Struktura i relacje między klasami
- `Produkt` — przechowuje dane produktu, wylicza cenę brutto (`cena_netto` + `vat_procent`) i zarządza stanem magazynowym (`zarezerwuj`, `zwroc_do_magazynu`).
- `Klient` — reprezentuje klienta z rabatem oraz powiązaną listą zamówień (`historia_zamowien`, sumowanie wydatków).
- `PozycjaZamowienia` — łączy `Produkt` z ilością (`ilosc`) w ramach konkretnego zamówienia i liczy wartość pozycji.
- `Zamowienie` — łączy `Klient` oraz listę `PozycjaZamowienia`, pilnuje rezerwacji/zwrotu towaru przy zmianie statusu oraz wylicza rabat i kwotę końcową.
- `MagazynDanych` — zapisuje i odtwarza stan aplikacji w pliku `dane_sklepu.json` (z zachowaniem relacji między obiektami).
- `SklepDesktopApp` — okno GUI (`ttk.Notebook` z zakładkami *Zamówienia*, *Produkty i Magazyn*, *Klienci*).
