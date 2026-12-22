# Data Model: Release für Linux

## Version

| Feld | Typ | Regel |
|---|---|---|
| `text` | `str` | `[project] version` aus `pyproject.toml`; Muster `^\d+\.\d+\.\d+$` (R7, FR-001) |

Abgeleitet: Tag `v<text>`, Release-Name `v<text>`, Dateiname `CMD-PartitionScout-<text>-x86_64.AppImage`, Anzeige im „Über“-Fenster (über die Paket-Metadaten). Einzige Quelle ist `pyproject.toml`.

Gemeinsame Konstante (in `tools/publish`, von `tools/release` und den Tests genutzt): `VERSION_TAG_PATTERN = r"^v(\d+)\.(\d+)\.(\d+)$"`; im Workflow als Glob `v[0-9]+.[0-9]+.[0-9]+` (Test prüft die Entsprechung).

## ReleasePlan (Release-Befehl, R12)

| Feld | Typ | Bedeutung |
|---|---|---|
| `version` | `str` | aus `master:pyproject.toml` |
| `tag` | `str` | `v<version>` |
| `commit` | `str` | sha von `master` (= `origin/master`) |
| `subject` | `str` | erste Zeile der Commit-Nachricht, zur Anzeige |
| `identity` | `Identity` | No-Reply-Identität aus der Einstellungsdatei (bestehender Typ aus `tools/publish/settings.py`) |

Vorbedingungen (jede verletzte → `UsageError`, Exit 2, kein Tag): Arbeitsverzeichnis ist der Klon; `master` == `origin/master` nach `fetch`; Version gültig; Tag weder lokal noch auf GitHub; Identität vorhanden und gültig (`validate_identity`).

Zustände des Befehls:

```text
geprüft ──Rückfrage nein / EOF──▶ „Kein Release erstellt.“ (Exit 0, kein Tag)
   │ja / --yes
   ▼
Tag lokal angelegt ──push ok──▶ gesendet (Exit 0)
   │push gescheitert / Strg+C
   ▼
Tag lokal gelöscht (Exit 3 bzw. 130)
```

Wie bei `an_GitHub_senden`: Ablehnen der Rückfrage ist kein Fehler (Exit 0); die Rückfrage wird vor dem Anlegen des Tags gestellt, damit es nichts zurückzunehmen gibt.

## PushUpdate (bestehend, Spec 034) – neue Regel

| Fall | `local_ref` / `remote_ref` | `remote_sha` | Bedingung | Ergebnis |
|---|---|---|---|---|
| Versions-Tag neu | beide `refs/tags/vX.Y.Z` | null | Commit hinter dem Tag ⊆ `origin/master` | erlaubt |
| Tag ändern | `refs/tags/…` | nicht null | – | abgelehnt |
| Tag löschen | – | – | `local_sha` null | abgelehnt (wie bisher) |
| anderer Tag-Name | `refs/tags/foo` | – | – | abgelehnt |
| Tag auf Commit außerhalb `master` | `refs/tags/vX.Y.Z` | null | nicht Vorfahr | abgelehnt |
| `master` Fast-Forward | wie bisher | | | erlaubt |

## LicenseNotice (bestehend, Spec 032) – Erweiterung

Unverändert `name`, `version`, `license_name`, `source_url`, `text_file`. Neu: `LicenseNotice.text_folder` (Herkunft des Texts). Bisherige Einträge lesen aus `cmd_partitionscout/licenses/`, Einträge aus der Bestandsliste aus `cmd_partitionscout/bundle_licenses/` (im Paket). Umsetzung als zusätzliches Feld `text_folder: str = "licenses"`, damit `license_text()` weiter mit einem Eintrag auskommt.

Reihenfolge in `license_notices()`: wie bisher (Anwendung, Qt for Python, Qt, GPL v3), danach die Einträge der Bestandsliste in deren Reihenfolge – nur wenn `getattr(sys, "frozen", False)` und `bundle_licenses/inventory.json` vorhanden ist.

## InventoryEntry (Bestandsliste, R9)

Format und Beispiel: [contracts/inventory.md](contracts/inventory.md).

| Feld | Typ | Regel |
|---|---|---|
| `name` | `str` | eindeutig, nicht leer |
| `version` | `str` | fester Text oder mit Platzhaltern `{python}`, `{qt}` (zur Laufzeit ersetzt); darf leer sein → Anzeige „–“ |
| `license_name` | `str` | z. B. „PSF-Lizenz 2.0“, „MIT-Lizenz“ |
| `source_url` | `str` | `https://…` |
| `text_file` | `str` | Datei in `packaging/licenses/`, UTF-8; Pflicht und muss existieren, wenn `shown` wahr ist; bei `shown: false` leer (`""`) |
| `files` | `list[str]` | Glob-Muster relativ zum PyInstaller-Ordner (`_internal/…`); darf leer sein (nur Hinweis, z. B. GPL-Grundtext) |
| `shown` | `bool` | Pflicht; `true` → erscheint im Reiter „Lizenzen“; `false` → dient nur der Abdeckung, weil der Hinweis schon fest in `about_info.license_notices()` steht (Anwendung, PySide6/Shiboken, Qt) |

Kopf der Liste: `qt_version_of_third_party_text` – Qt-Version, für die `qt-third-party.txt` erzeugt wurde.

## Bestandsprüfung (R9)

Eingabe: PyInstaller-Ordner. Geprüft werden alle Dateien, die auf `.so` oder `.so.<Zahl>…` enden, und ausführbare Dateien. Ergebnis:

- `uncovered: list[str]` – Dateien ohne passendes Muster → rot
- `qt_mismatch: str | None` – Qt-Version im Paket ≠ Kopfwert → rot. Die Version im Paket stammt aus den mitgenommenen Metadaten von `PySide6_Essentials` (`_internal/pyside6_essentials-*.dist-info/METADATA`, Feld `Version`; die Spec-Datei nimmt sie mit `copy_metadata` mit); nur falls die fehlen, aus einem Dateinamen `libQt6Core.so.6.<x>.<y>`; ist beides nicht ermittelbar → rot
- `missing_platforms: list[str]` – fehlende Qt-Anbindungen: im Paket müssen die Plattform-Plugins `libqxcb.so` und `libqwayland*.so` liegen (Randfall Wayland/X11) → rot
- `unused_patterns: list[str]` – Muster ohne Treffer → nur Hinweis

Dateien, die Muster der bisherigen Einträge treffen (Anwendung, PySide6/Shiboken, Qt), stehen ebenfalls in der Liste (als Einträge ohne eigenen Text-Eintrag im Dialog, Feld `shown: false`), damit die Abdeckung vollständig ist.

## Release (GitHub)

| Bestandteil | Herkunft |
|---|---|
| Tag `vX.Y.Z` | `release_erstellen` |
| Titel `vX.Y.Z` | Workflow |
| Text | `tools.release notizen` |
| `CMD-PartitionScout-X.Y.Z-x86_64.AppImage` | Bau-Job |
| `SHA256SUMS` | Bau-Job, Format von `sha256sum` |

Zustände: kein Release → Entwurf mit allen Dateien → veröffentlicht. Ein veröffentlichtes Release wird nie geändert (R10).
