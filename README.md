# Synchronizator napisów

Prosty skrypt Pythona, który szacuje przesunięcie czasowe polskich napisów na podstawie angielskich napisów wzorcowych. Polskie kwestie są tłumaczone lokalnie przez Argos Translate. Skrypt nie wysyła tekstu do zewnętrznego API.

## Funkcje

- Obsługuje SRT, ASS i SSA. Pliki wejściowe mogą mieć różne formaty.
- Wynik zachowuje format pliku `do_zsynchronizowania`.
- Domyślnie zapisuje kopię z końcówką `.synced`; opcjonalnie może nadpisać plik docelowy.
- Biblioteka Argos Translate i model `pl → en` znajdują się w folderze `Argos` obok skryptu.

## Wymagania

- Python 3.10 lub nowszy.
- Zależności Argos Translate, w tym CTranslate2. Dostępność gotowych pakietów może zależeć od systemu i wersji Pythona.

Zainstaluj zależności:

```bash
python -m pip install argostranslate
```

Instalacja pobiera bibliotekę i zależności. Model tłumaczeniowy jest już dołączony do projektu. Po instalacji zależności skrypt może korzystać z modelu lokalnie.

## Użycie z terminala

```bash
python synchronizuj.py napisy_org.srt do_zsynchronizowania.ass
```

Wynik zostanie zapisany jako `do_zsynchronizowania.synced.ass`.

Podaj własną nazwę pliku wynikowego:

```bash
python synchronizuj.py napisy_org.srt do_zsynchronizowania.ass --output wynik.ass
```

Nadpisz plik docelowy:

```bash
python synchronizuj.py napisy_org.srt do_zsynchronizowania.ass --override
```

`--override` zapisuje bezpośrednio do pliku `do_zsynchronizowania`. Nie używaj go, jeśli chcesz zachować oryginalne napisy.

## Użycie z innego skryptu Python

Umieść swój plik `.py` obok `synchronizuj.py` i zaimportuj `synchronize_files`:

```python
from synchronizuj import synchronize_files

output, offset, confidence = synchronize_files(
    "napisy_org.srt",
    "do_zsynchronizowania.ass",
)

print(f"Zapisano: {output}")
print(f"Przesunięcie: {offset:.3f} s")
print(f"Ocena dopasowania: {confidence:.3f}")
```

Opcjonalne argumenty:

```python
# Własna ścieżka wyjściowa; rozszerzenie zostanie dopasowane do pliku docelowego.
synchronize_files("org.srt", "do.ass", output="wynik.ass")

# Nadpisanie pliku docelowego.
synchronize_files("org.srt", "do.ass", override=True)
```

Funkcja zwraca krotkę: `(ścieżka_wyniku, przesunięcie_w_sekundach, ocena_dopasowania)`.

## Układ projektu

```text
synchronizator_napisow/
├── synchronizuj.py
├── uruchom.cmd             # launcher dla przygotowanego środowiska Windows
├── README.md
└── Argos/
    ├── runtime/             # pakiet Argos Translate
    ├── data/                # lokalny model pl → en
    ├── config/
    └── cache/
```

Na Linuxie uruchamiaj skrypt przez `python3 synchronizuj.py ...`. `uruchom.cmd` jest przeznaczony wyłącznie dla Windowsa i korzysta z runtime’u skonfigurowanego w tym środowisku.

## Model i licencje

Biblioteka [Argos Translate](https://github.com/argosopentech/argos-translate) jest projektem open source. Dołączony model polski → angielski to `translate-pl_en` (wersja 1.9), oparty na OPUS-MT. Opis modelu wskazuje autorów Jörga Tiedemanna i Santhosha Thottingala oraz licencję CC-BY 4.0 dla oryginalnego modelu OPUS. Zobacz dołączony plik `Argos/data/argos-translate/packages/translate-pl_en-1_9/README.md` i zachowaj informacje licencyjne przy dalszym rozpowszechnianiu modelu.

