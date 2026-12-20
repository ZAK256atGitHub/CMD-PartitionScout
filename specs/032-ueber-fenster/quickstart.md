# Quickstart: „Über“-Fenster prüfen

Voraussetzung: Entwicklungsumgebung wie in der README (`pip install -e ".[dev]" -c requirements-lock.txt`).

```bash
cd <Projektordner>
source .venv/bin/activate
python -m tools.check
cmd-partitionscout
```

## Von Hand

1. „Hilfe → Über CMD PartitionScout“ wählen: Reiter „Über“ zeigt Name, Version 0.1.0 (wie in `pyproject.toml`), Beschreibung, Copyright, MIT-Lizenz und die technischen Angaben ([Contract](contracts/about-dialog.md)).
2. „Kopieren“ wählen und den Inhalt der Zwischenablage in einen Editor einfügen: fünf Zeilen wie im [Datenmodell](data-model.md).
3. Reiter „Lizenzen“: vier Einträge; der erste (CMD PartitionScout, MIT) ist gewählt. Qt for Python und Qt zeigen die LGPL v3, der letzte Eintrag die GPL v3. Jeder Text lässt sich bis zum Ende scrollen.
4. Netzwerk trennen und Schritt 3 wiederholen: Texte bleiben lesbar.
5. Ohne Netz einen Link im Reiter „Lizenzen“ anklicken: Das Fenster bleibt bedienbar, es erscheint höchstens eine Meldung des Systems (FR-011).
6. Fenster mit Escape schließen. Dann ein Testabbild öffnen (`xz -dk test_data/real/luns_grenze.dhd.xz` samt `.s01` und `.s10`), eine Partition wählen, das Fenster öffnen und schließen: Auswahl, Ansichten und Analyse-Log sind unverändert.
7. „Hilfe → Über Qt“: das englische Fenster von Qt erscheint und schließt sich wieder.

## Automatisch

- `pytest tests/test_about_info.py tests/test_about_dialog.py tests/test_main_window.py`
