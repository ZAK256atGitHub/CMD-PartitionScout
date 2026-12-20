# Contract: `python -m tools.publish`

Aufruf aus dem Projektordner. Alle Ausgaben deutsch, Funde und Fehler auf stderr, Zusammenfassung auf stdout.

## `check` – nur prüfen (FR-013)

```text
python -m tools.publish check [--config DATEI]
```

- Prüft die Dateien von `HEAD` abzüglich der Ausnahmeliste, genau wie `build`. Legt nichts an.
- Ist der Arbeitsbaum nicht sauber oder der Branch nicht `master`: Hinweis „geprüft wird der Stand von HEAD, nicht der Arbeitsbaum“, kein Abbruch.
- Fehlen persönliche Suchbegriffe: deutlicher Hinweis, die Prüfung läuft trotzdem (FR-016a).
- Exit: `0` ohne Fund, `1` mit Funden, `2` bei Bedienfehlern.

## `build` – neues Repo erzeugen

```text
python -m tools.publish build ZIELORDNER [--author "NAME <E-MAIL>"] [--message TEXT] [--config DATEI]
```

| Argument | Vorgabe | Bedeutung |
|---|---|---|
| `ZIELORDNER` | – (Pflicht) | außerhalb des Projekts, nicht vorhanden oder leer (FR-017) |
| `--author` | `[identity]` der Einstellungsdatei | Git-Identität, nur GitHub-No-Reply (FR-015, FR-016) |
| `--message` | `Initial public release` | Commit-Nachricht, englisch (FR-006) |
| `--config` | `$CMD_PS_PUBLISH_CONFIG`, sonst `~/.config/cmd-partitionscout/publish.toml` | Einstellungsdatei (research R7) |
| `--no-search-terms` | aus | ausdrücklich ohne persönliche Suchbegriffe erzeugen; die Zusammenfassung vermerkt es (FR-016a) |

Reihenfolge der Prüfungen vor dem Anlegen (jeweils Exit `2`, nichts angelegt):

1. Projekt ist ein Git-Repo, `git` ist aufrufbar
2. Branch ist `master` (FR-014)
3. Arbeitsbaum sauber, sonst Liste der Dateien (FR-014)
4. Einstellungsdatei lesbar; persönliche Suchbegriffe vorhanden oder `--no-search-terms` angegeben (FR-016a)
5. Identität vorhanden und gültig (FR-015, FR-016)
6. Zielordner geeignet (FR-017)
7. kein Submodul im Ausgangscommit (research R1)

Danach die Prüfung. Bei Funden: Liste aller Funde, Exit `1`, nichts angelegt.

### Ausgabe bei Funden (Beispiel)

```text
Prüfung auf private Daten: 2 Funde in 653 Dateien (1 freigegeben)
  docs/beispiel.md:12            email         <gefundene Adresse>
  test_data/real/x.dhd.xz @0x1F3A0 (entpackt)  suchbegriff   Suchbegriff Nr. 1
Kein Repo erzeugt. Funde beheben oder in der Erlaubnisliste freigeben.
```

### Ausgabe bei Erfolg (Beispiel)

```text
Neues Repo erzeugt: /pfad/CMD-PartitionScout-public
  Dateien:        653 (12,3 MiB)
  Ausgelassen:    1 Datei
    .claude/skills/projekt-sicherung/SKILL.md – eigenes Werkzeug, sichert Claude-Gesprächsverläufe
  Commit:         <hash> „Initial public release“
  Identität:      ZAK256 <…@users.noreply.github.com>
  Zeit:           2026-12-20 14:03:11 +0000
  Ausgangsstand:  <hash> (master, wird nicht veröffentlicht)
  Prüfung:        0 Funde, 1 freigegeben, persönliche Suchbegriffe: 2
Nächste Schritte von Hand (macht das Werkzeug nicht):
  cd /pfad/CMD-PartitionScout-public
  git remote add origin https://github.com/ZAK256atGitHub/CMD-PartitionScout.git
  git push -u origin master
```

Hinweise auf veraltete Einträge der Ausnahmeliste oder der Erlaubnisliste erscheinen als eigene Zeilen „Hinweis: …“ vor der Zusammenfassung (FR-011, FR-019).

## Garantien

- Kein Netzzugriff, kein Push, kein Remote (FR-004).
- Im Projekt nur lesende git-Befehle, `status` mit `--no-optional-locks` (FR-005, research R2).
- Neues Repo: genau ein Commit auf `master`, keine Tags, keine weiteren Branches (FR-001). Pfade, Modi und Blob-Hashes gleich dem Ausgangscommit ohne Ausnahmen; das prüft das Werkzeug nach dem Commit selbst (SC-002).
- Commit-Zeit in UTC (research R3).
- Bei Fehler oder Strg+C bleibt kein Commit im Zielordner zurück (FR-018).
