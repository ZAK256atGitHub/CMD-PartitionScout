# Research: „Über“-Fenster

## R1 Version der Anwendung

- **Decision**: `importlib.metadata.version("cmd-partitionscout")`. Bei `PackageNotFoundError` liefert `about_info.application_version()` den Text „unbekannt“ (Spec, Edge Case).
- **Rationale**: Die Version steht nur in `pyproject.toml` (`version = "0.1.0"`) und wird bei jeder Installation, auch der editierbaren, in die Metadaten übernommen (FR-003: keine zweite Stelle). Die Anwendung wird laut README immer mit `pip install -e .` installiert.
- **Alternatives**: `__version__` in `__init__.py` (zweite Stelle, die auseinanderlaufen kann); `pyproject.toml` zur Laufzeit lesen (liegt in einem Paket nicht mit bei).

## R2 Lizenztexte

- **Befund**: Die Wheels von PySide6 6.12.1 und shiboken6 enthalten keine Lizenztexte, nur `License-Expression: LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only` in den Metadaten und SBOM-Dateien.
- **Decision**: Die Anwendung liefert drei Texte als Paketdaten unter `src/cmd_partitionscout/licenses/` mit: `MIT.txt` (Kopie von `LICENSE`), `LGPL-3.0.txt` und `GPL-3.0.txt`. Die beiden GNU-Texte sind die unveränderten Fassungen der FSF vom 29.06.2007, übernommen aus `/usr/share/common-licenses/LGPL-3` (SHA-256 `e3a994d8…f5c23118`) und `GPL-3` (SHA-256 `3972dc97…c6936986`); dieselben Texte stehen unter gnu.org. Gelesen wird mit `importlib.resources.files("cmd_partitionscout") / "licenses" / name`.
- **Rationale**: Qt for Python wird unter der LGPL v3 genutzt (Spec, Assumptions). Die LGPL v3 verlangt, dass ihr Text und der Text der GPL v3 mitgegeben werden (LGPL v3, Abschnitt 4 b). Paketdaten sind ohne Netz verfügbar (FR-005) und landen später automatisch in den Release-Paketen.
- **Abgleich**: Ein Test prüft, dass `MIT.txt` byte-gleich mit `LICENSE` im Wurzelordner ist, damit eine Änderung an `LICENSE` nicht vergessen wird. Ein zweiter Test prüft die SHA-256 der beiden GNU-Texte.
- **Alternatives**: `LICENSE` zur Laufzeit aus dem Wurzelordner lesen (fehlt in installierten Paketen); Texte nur verlinken (verstößt gegen FR-005 und die LGPL).

## R3 Ausgelieferte Fremdsoftware

- **Decision**: Die Liste der Lizenzhinweise enthält, in dieser Reihenfolge: CMD PartitionScout (MIT), Qt for Python – PySide6 und Shiboken (LGPL v3), Qt (LGPL v3), dazu die GPL v3 als eigener Eintrag „GNU General Public License (Grundlage der LGPL v3)“ mit Version „3“. Versionen: PySide6 `PySide6.__version__`, Shiboken `shiboken6.__version__`, Qt `PySide6.QtCore.qVersion()`. Bezugsquellen: https://www.qt.io/qt-for-python, https://www.qt.io, Quelltext unter https://code.qt.io.
- **Rationale**: Laut `pyproject.toml` ist PySide6 die einzige Laufzeit-Abhängigkeit. Python selbst kommt erst mit den Release-Paketen dazu (Spec, Out of Scope).

## R4 Technische Angaben und Kopieren

- **Decision**: `platform.python_version()`, `PySide6.QtCore.qVersion()`, `PySide6.__version__`, Betriebssystem als `platform.system()` + `platform.release()` (unter macOS ergänzt durch `platform.mac_ver()[0]`, unter Windows durch `platform.version()`). Der Kopiertext hat je Angabe eine Zeile `Bezeichnung: Wert`, beginnend mit `CMD PartitionScout <Version>`; die Schaltfläche legt ihn mit `QGuiApplication.clipboard().setText()` ab.
- **Rationale**: Reicht für Fehlermeldungen; `platform.platform()` ist unter Linux lang und unübersichtlich.

## R5 Dialog, Menü und „Über Qt“

- **Decision**: `AboutDialog(QDialog)` mit `QTabWidget` („Über“, „Lizenzen“), unten eine `QDialogButtonBox` mit „Schließen“. Geöffnet mit `exec()` (modal, FR-006); Escape schließt einen `QDialog` von selbst. Reiter „Lizenzen“: `QListWidget` oben, `QPlainTextEdit` (nur lesen, Festbreitenschrift, ohne Umbruch) darunter, in einem senkrechten Splitter; der erste Eintrag ist gewählt. Bezugsquellen stehen als Links in einem `QLabel` mit `setOpenExternalLinks(True)`; Qt öffnet sie über `QDesktopServices` und blockiert nicht, wenn kein Browser da ist (FR-011).
- **Menü**: `help_menu = menuBar().addMenu("Hilfe")`, `about_action` mit `MenuRole.AboutRole`, `about_qt_action` mit `MenuRole.AboutQtRole` und `QMessageBox.aboutQt(self, "Über Qt")`. Unter macOS verschiebt Qt Aktionen mit diesen Rollen ins Anwendungsmenü (Spec, Edge Case). Kein Tastenkürzel (FR-010).
- **Größe**: Startgröße 760 × 520, höchstens so groß wie der verfügbare Bildschirm; Lizenztexte scrollen im Textfeld (Spec US2, Szenario 3).
- **Alternatives**: `QMessageBox.about` (kein Platz für Reiter und Lizenzliste); eigenes Fenster für Lizenzen (in der Klärung abgelehnt).

## R6 Analyse-Log

- **Decision**: Nicht betroffen. Das Fenster liest keine Projektdatei und ruft `analyse_disk_set` nicht auf; es gibt keinen neuen Schritt, keinen Hinweis und keinen Fachbegriff (FR-008). Der Abdeckungstest in `tests/test_analysis_log.py` bleibt unverändert.

## Nachtrag nach der Umsetzung (18.12.2026)

- **Anordnung im Reiter „Lizenzen“**: Beim Ansehen des Dialogs (T014) waren mit der Liste links die langen Namen abgeschnitten, und die GNU-Texte (vorformatiert, etwa 77 Zeichen je Zeile) ließen sich nur waagerecht scrollen; Umbrechen zerriss die Formatierung. Deshalb steht die Liste jetzt oben und der Text darunter in voller Breite, wie in der Klärung („rechts bzw. darunter“) offen gelassen.
- **Startgröße**: 760 × 520 statt 640 × 480, damit eine Zeile der GNU-Texte ohne Scrollen hineinpasst; weiterhin höchstens so groß wie der verfügbare Bildschirm.
- **Name des GPL-Eintrags**: „GNU General Public License (Grundlage der LGPL v3)“ ohne „v3“ im Namen, weil die Liste „Name Version“ zeigt und die Version „3“ sonst doppelt erscheint.
- **Bezugsquelle der Anwendung**: Solange das Repo nicht veröffentlicht ist, verweist der Eintrag der Anwendung auf den Text der MIT-Lizenz (https://opensource.org/license/mit). Beim Veröffentlichen (offene Punkte, Punkt 15) auf die Adresse des Repos umstellen.

