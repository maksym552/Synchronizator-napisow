# Synchronizator napisów

Folder `Argos` zawiera bibliotekę Argos Translate oraz model polski → angielski. Skrypt odnajduje je lokalnie, niezależnie od systemu operacyjnego. Na Linuxie zainstaluj zależności: `python3 -m pip install argostranslate`.

Każdy z dwóch plików wejściowych może być w innym formacie. Obsługiwane formaty: SRT, ASS i SSA. Wynik zachowuje format `do_zsynchronizowania`.

## Uruchomienie z terminala

Windows:

```powershell
.\uruchom.cmd napisy_org.srt do_zsynchronizowania.srt
```

Linux:

```bash
python3 synchronizuj.py napisy_org.srt do_zsynchronizowania.srt
```

Domyślnie wynik zapisuje się obok pliku docelowego jako `.synced`. Dodaj `--override`, aby nadpisać plik docelowy.

## Użycie z innego skryptu Python

Umieść drugi plik `.py` obok `synchronizuj.py`:

```python
from synchronizuj import synchronize_files

output, offset, confidence = synchronize_files("org.srt", "do.ass")
print(f"Wynik: {output}; przesunięcie: {offset:.3f} s")
```

Możesz opcjonalnie podać `output="wynik.ass"` albo `override=True`. Funkcja zwraca ścieżkę wyniku, przesunięcie w sekundach i ocenę dopasowania.
