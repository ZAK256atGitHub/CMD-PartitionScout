# Vertrag: Windows-ZIP

```text
CMD-PartitionScout-<Version>[-probe]-windows-<arch>/   # genau ein oberster Ordner, Name = Dateiname ohne .zip
├── cmd-partitionscout.exe                              # Symbol eingebettet, ohne Konsolenfenster
├── README.txt                                          # deutsch und englisch
└── _internal/                                          # Python, Qt-DLLs einzeln, Lizenztexte
```

Zusicherungen (`tests/test_release_tool.py`):

- Alle Einträge unter dem obersten Ordner, Pfade mit `/`, kein `..`, kein Pfad länger als 160 Zeichen.
- Entpackt ergibt der Ordner ohne `README.txt` genau den PyInstaller-Ordner.
- `README.txt` nennt: erst entpacken, Start, Warnung, Prüfsumme, Mindestversion, Entfernen durch Löschen des Ordners.
- `app-icon.ico` enthält 16, 20, 24, 32, 40, 48, 64 und 256 Pixel und passt zu den SVG-Dateien.

## Dateisperre unter Windows

Für `WindowsFileLockBackend.acquire(path)` gilt, geprüft auf echtem Windows:

| Lage | Ergebnis |
|---|---|
| Datei frei, auch schreibgeschützt oder leer | `SUCCESS` |
| gesperrt durch zweite Instanz | `ALREADY_LOCKED` |
| von anderem Prozess zum Schreiben geöffnet | `ALREADY_LOCKED` |
| Datei fehlt | `NOT_FOUND` |
| Ordner oder kein Leserecht | `ACCESS_DENIED` |

Während der Sperre: Lesen der ganzen Datei gelingt im eigenen und in anderen Prozessen, auch über `mmap`; Öffnen zum Schreiben und Löschen scheitern in anderen Prozessen. Nach `release()` ist beides wieder möglich.
