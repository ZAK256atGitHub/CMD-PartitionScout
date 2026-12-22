# Vertrag: tar.gz-Archiv und Skript zum Einbinden

## Dateiname

`CMD-PartitionScout-<Version>[-probe]-<Arch>.tar.gz`, `<Arch>` ∈ {`x86_64`, `aarch64`} (`tools/release/notes.py`, `archive_name`). Probebauten tragen `-probe` wie das AppImage.

## Inhalt

```text
CMD-PartitionScout-<Version>[-probe]-<Arch>/           # genau ein oberster Ordner, Name = Dateiname ohne .tar.gz
├── cmd-partitionscout                                  # Startprogramm (PyInstaller), 0755
├── _internal/                                          # unverändert aus dist/pyinstaller/cmd-partitionscout/
├── install-menu-entry.sh                               # 0755, aus packaging/linux/
├── README.txt                                          # deutsch und englisch: Start, Einbinden, Entfernen, Mindestanforderung
└── share/
    ├── applications/cmd-partitionscout.desktop         # Vorlage, wie packaging/linux/cmd-partitionscout.desktop
    └── icons/hicolor/
        ├── <N>x<N>/apps/cmd-partitionscout.png         # N ∈ ICON_SIZES (16 … 512), wie im AppDir
        └── scalable/apps/cmd-partitionscout.svg
```

Zusicherungen (Test `tests/test_release_tool.py`):

- Alle Mitglieder liegen unter dem obersten Ordner; keine absoluten Pfade, kein `..`.
- Startprogramm und Skript haben Modus 0755; Symlinks aus dem PyInstaller-Ordner bleiben Symlinks mit relativem Ziel innerhalb des Ordners.
- Eigentümer `uid=gid=0`, `uname`/`gname` leer.
- Entpackt mit `tar -xzf` ergibt der Ordner ohne `install-menu-entry.sh`, `README.txt` und `share/` genau den PyInstaller-Ordner.

## Skript `install-menu-entry.sh`

| Aufruf | Wirkung | Exit |
|---|---|---|
| `./install-menu-entry.sh` | legt `$D/applications/cmd-partitionscout.desktop` und `$D/icons/hicolor/*/apps/cmd-partitionscout.{png,svg}` an bzw. überschreibt sie; `D=${XDG_DATA_HOME:-$HOME/.local/share}`. `Exec="<Ordner>/cmd-partitionscout"`, `TryExec=` gleich, Pfad maskiert nach Desktop-Entry-Spezifikation; übrige Schlüssel aus der Vorlage | 0; 1 wenn Vorlage/Startprogramm fehlen oder ein Schreiben scheitert |
| `./install-menu-entry.sh --remove` | löscht genau diese Dateien, sofern vorhanden; Ordner bleiben | 0; 1 bei Fehler beim Löschen |
| `./install-menu-entry.sh --help` | kurze Hilfe | 0 |
| andere Argumente | Meldung und Hilfe auf stderr | 2 |

- `<Ordner>` ist der Ordner des Skripts, aufgelöst mit `pwd -P`; das Skript darf von überall aufgerufen werden.
- Nach Anlegen bzw. Entfernen: `update-desktop-database "$D/applications"` und `gtk-update-icon-cache -q -t "$D/icons/hicolor"`, nur wenn vorhanden; Fehler dieser Werkzeuge werden ignoriert.
- Sprache: deutsch, wenn der erste nicht leere Wert von `LC_ALL`, `LC_MESSAGES`, `LANG` mit `de` beginnt; sonst englisch.
- Meldung bei Erfolg nennt den angelegten Desktop-Eintrag und, wie man ihn entfernt.
- Keine Administratorrechte; schreibt nie außerhalb von `$D`.
