# Quickstart: Veröffentlichen mit frischer Historie

Befehle laufen im Projektordner mit der Entwicklungsumgebung (`.venv`). Ablauf des Werkzeugs: [contracts/publish-command.md](contracts/publish-command.md).

## 1. Tests

```bash
python -m pytest tests/test_publish_*.py
python -m tools.check          # ruff, mypy (mit tools/publish), alle Tests
```

Erwartet: alles grün, ohne Netz, ohne VICE und ohne `~/.config/cmd-partitionscout/publish.toml` (SC-006).

## 2. Einstellungsdatei anlegen (einmalig, außerhalb des Repos)

`~/.config/cmd-partitionscout/publish.toml` nach dem Muster in [data-model.md](data-model.md#settings-einstellungsdatei): Identität mit der No-Reply-Adresse aus den E-Mail-Einstellungen von GitHub, dazu persönliche Suchbegriffe (Klarname, Wohnort, Adresse usw.).

## 3. Projekt prüfen (SC-004)

```bash
python -m tools.publish check
```

Erwartet: `0 Funde`, Exit 0, Laufzeit unter 2 Minuten (SC-001, research R4: ~30 s). Beim ersten Lauf entscheiden, ob die Adresse des VICE-Autors in `docs/VICE_HAENGER_CMD_HD.md` freigegeben bleibt oder entfernt wird (research R5); am 20.12.2026 entfernt.

Gegenprobe: in einer Testdatei einen eigenen Suchbegriff eintragen (nicht committen) → `check` meldet nichts, weil `HEAD` geprüft wird. Nach einem Test-Commit in einem Wegwerf-Klon meldet `check` den Fund als „Suchbegriff Nr. n“.

## 4. Repo erzeugen

```bash
python -m tools.publish build ../CMD-PartitionScout-public
```

Erwartet (SC-002, SC-005):

```bash
git -C ../CMD-PartitionScout-public rev-list --count HEAD     # 1
git -C ../CMD-PartitionScout-public remote                     # leer
git -C ../CMD-PartitionScout-public tag                        # leer
git -C ../CMD-PartitionScout-public log --format='%an <%ae> %ad' --date=iso   # Identität, +0000
git -C ../CMD-PartitionScout-public ls-files | grep projekt-sicherung          # leer
git status --short && git log -1 --format=%H                   # Projekt unverändert
```

## 5. Fehlbedienung (US3)

- geänderte Datei im Projekt → `build` bricht mit Exit 2 ab und nennt die Datei
- `--author "Your Name <you@example.com>"` → Exit 2
- Zielordner im Projekt oder nicht leer → Exit 2, nichts angelegt
- Strg+C während `build` → Zielordner wieder weg bzw. leer

## 6. Danach von Hand

Repo auf GitHub anlegen (leer, ohne README), Einstellungen nach `docs/OFFENE_PUNKTE.md` („Collaborators only“), dann die Befehle aus der Zusammenfassung von `build` ausführen. Das Werkzeug pusht nie.
