# Data Model: Veröffentlichen mit frischer Historie

Alle Typen sind unveränderliche Dataclasses (`frozen=True`) in `tools/publish/`.

## SourceFile (Datei des Ausgangscommits)

| Feld | Typ | Bedeutung |
|---|---|---|
| `path` | `str` | Pfad im Repo mit `/` |
| `mode` | `str` | `100644`, `100755` oder `120000` |
| `blob` | `str` | Hash des Blobs im Ausgangscommit |
| `data` | `bytes` | Inhalt (bei Symlinks: das Linkziel) |

- Ein Eintrag mit Modus `160000` (Submodul) ist ein Bedienfehler (research R1).

## Exclusion (Eintrag der Ausnahmeliste)

| Feld | Typ | Bedeutung |
|---|---|---|
| `path` | `str` | Datei, oder Ordner mit abschließendem `/` |
| `reason` | `str` | Begründung (englisch, steht im Code); die Ausgabe nennt den Pfad und die Begründung |

- `EXCLUSIONS` in `tools/publish/rules.py` ist die einzige Stelle (FR-003). Anfangs: `.claude/skills/projekt-sicherung/`.
- Ein Eintrag, der keine Datei des Ausgangscommits trifft, wird als veraltet gemeldet (Hinweis).

## Finding (Fund)

| Feld | Typ | Bedeutung |
|---|---|---|
| `path` | `str` | Datei im Repo |
| `where` | `Location` | `Line(n)`, `Offset(n)` (Byte im entpackten Inhalt oder in einer Binärdatei) oder `InPath` |
| `kind` | `str` | `home-pfad`, `benutzername`, `email`, `schluessel`, `suchbegriff`, `nicht-pruefbar` |
| `value` | `str` | gefundener Text, für den Vergleich mit der Erlaubnisliste |
| `shown` | `str` | Text für die Ausgabe. Bei `schluessel` und `suchbegriff` unkenntlich gemacht (research R5) |
| `packed` | `bool` | Fund im entpackten Inhalt einer `.xz`-Datei |

- Die Reihenfolge der Ausgabe: nach Pfad, dann Stelle.

## AllowEntry (Eintrag der Erlaubnisliste)

| Feld | Typ | Bedeutung |
|---|---|---|
| `value` | `str` | erlaubter Wert, ohne Unterscheidung von Groß- und Kleinschreibung |
| `files` | `tuple[str, ...]` | Dateien, in denen der Wert erlaubt ist; `("*",)` = überall |
| `reason` | `str` | Begründung |
| `personal` | `bool` | aus der Einstellungsdatei (`True`) oder aus `rules.py` (`False`) |

- Ein Fund ist freigegeben, wenn `value` gleich ist und `path` in `files` steht oder `files` gleich `("*",)` ist.
- Ein Eintrag, der in einem Lauf keinen Fund freigibt, wird als veraltet gemeldet (FR-011).
- `nicht-pruefbar` lässt sich nicht freigeben (FR-012).

## Identity (Git-Identität)

| Feld | Typ | Bedeutung |
|---|---|---|
| `name` | `str` | z. B. `ZAK256` |
| `email` | `str` | GitHub-No-Reply-Adresse (research R8) |

- Quelle: `--author`, sonst `[identity]` der Einstellungsdatei, sonst Bedienfehler (FR-015).

## Settings (Einstellungsdatei)

```toml
# ~/.config/cmd-partitionscout/publish.toml – never inside the repository
[identity]
name = "ZAK256"
email = "<Nummer>+ZAK256atGitHub@users.noreply.github.com"

[search]
terms = ["<Vorname Nachname>", "<Straße>"]   # personal search terms (FR-008 e)

[[allow]]                                     # personal allow entries (FR-011)
value = "<Wert>"
files = ["docs/…"]                            # or ["*"]
reason = "<Begründung>"
```

| Feld | Typ | Bedeutung |
|---|---|---|
| `identity` | `Identity \| None` | Git-Identität für den Commit |
| `terms` | `tuple[str, ...]` | persönliche Suchbegriffe; leer → kein Repo, außer mit `--no-search-terms` (FR-016a) |
| `allow` | `tuple[AllowEntry, ...]` | persönliche Freigaben |
| `source` | `Path \| None` | gelesene Datei, `None` wenn keine gefunden wurde |

- Unbekannte Schlüssel und falsche Typen führen zu einem Bedienfehler, der die Datei und den Schlüssel nennt.

## ScanReport (Ergebnis der Prüfung)

| Feld | Typ | Bedeutung |
|---|---|---|
| `findings` | `tuple[Finding, ...]` | nicht freigegebene Funde |
| `allowed` | `int` | Anzahl freigegebener Funde |
| `stale_allow` | `tuple[AllowEntry, ...]` | Einträge ohne Wirkung |
| `files` | `int`, `bytes_scanned` | Umfang |
| `terms_checked` | `bool` | ob persönliche Suchbegriffe geprüft wurden |

## Ablauf von `build` (Zustände)

```text
Voraussetzungen ──fehlt──▶ Exit 2, nichts angelegt
      │ok
Dateien lesen + Ausnahmen
      │
Prüfung ──Funde──▶ Exit 1, nichts angelegt
      │0 Funde
Zielordner anlegen ─▶ init ─▶ fast-import ─▶ checkout ─▶ Gegenprüfung
      │                       (Fehler/Strg+C an jeder Stelle: aufräumen, Exit 2/130)
Zusammenfassung, Exit 0
```
