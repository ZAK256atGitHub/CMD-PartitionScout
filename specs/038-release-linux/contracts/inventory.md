# Contract: Bestandsliste `packaging/licenses/inventory.json`

```json
{
  "qt_version_of_third_party_text": "6.12.1",
  "components": [
    {
      "name": "Python",
      "version": "{python}",
      "license_name": "PSF-Lizenz 2.0",
      "source_url": "https://www.python.org",
      "text_file": "python.txt",
      "files": ["_internal/libpython3*.so*", "_internal/lib-dynload/*.so",
                "_internal/libssl*.so*", "_internal/libcrypto*.so*", "_internal/libffi*.so*"],
      "shown": true
    },
    {
      "name": "Qt (bestehender Eintrag aus Spec 032)",
      "version": "{qt}",
      "license_name": "GNU LGPL v3",
      "source_url": "https://www.qt.io",
      "text_file": "",
      "files": ["_internal/PySide6/Qt/lib/libQt6*.so*", "_internal/PySide6/Qt/plugins/**/*.so"],
      "shown": false
    },
    {
      "name": "Drittbestandteile von Qt",
      "version": "{qt}",
      "license_name": "verschiedene (siehe Text)",
      "source_url": "https://doc.qt.io/qt-6/licenses-used-in-qt.html",
      "text_file": "qt-third-party.txt",
      "files": ["_internal/PySide6/Qt/lib/libicu*.so*"],
      "shown": true
    }
  ]
}
```

Die Werte oben sind ein Beispiel; die vollständige Liste entsteht beim ersten Bau mit `bestand_pruefen`.

## Regeln

- `name` eindeutig; `shown` bei jedem Eintrag gesetzt; `text_file` muss in `packaging/licenses/` existieren, wenn `shown` wahr ist, und ist leer (`""`), wenn `shown` falsch ist.
- `version`: Platzhalter `{python}` → `platform.python_version()`, `{qt}` → `qVersion()`; sonst fester Text.
- `files`: Glob-Muster (`**` erlaubt) relativ zum PyInstaller-Ordner.
- `shown: false`: Eintrag dient nur der Abdeckung, weil der Hinweis schon fest in `about_info.license_notices()` steht (Anwendung, PySide6/Shiboken, Qt).
- Im Paket liegen Liste und Texte unter `cmd_partitionscout/bundle_licenses/`; `about_info` zeigt die Einträge mit `shown: true` nach den festen Einträgen, nur wenn `sys.frozen` gesetzt ist.

## Prüfung `bestand_pruefen ORDNER`

```text
Bestandsliste: 214 Bibliotheken geprüft, alle abgedeckt (12 Einträge).
```

bzw. rot:

```text
Bestandsliste: 2 Bibliotheken ohne Eintrag:
  _internal/libxcb-cursor.so.0
  _internal/libwayland-client.so.0
Ergänzen in packaging/licenses/inventory.json (Eintrag mit Lizenztext).
```

Zusätzlich rot:

- „Qt im Paket ist 6.12.2, qt-third-party.txt wurde für 6.12.1 erzeugt; mit python -m tools.release qt_hinweise neu erzeugen.“ Die Version im Paket kommt aus den mitgenommenen Metadaten von `PySide6_Essentials`, ersatzweise aus dem Dateinamen von `libQt6Core.so.6.<x>.<y>`; ist sie nicht ermittelbar: „Qt-Version im Paket nicht ermittelbar.“
- „Qt-Anbindung fehlt im Paket: wayland (libqwayland*.so).“ bzw. „… xcb (libqxcb.so).“ – beide Plattform-Plugins müssen vorhanden sein.

Muster ohne Treffer erscheinen nur als Hinweis.
