# Contract: Katalog der Beschädigungen und Testhilfen

Vertrag zwischen `tests/mutations.py`, `tests/log_coverage.py` und den Tests. Datenobjekte siehe [data-model.md](../data-model.md).

## `tests/mutations.py`

```text
structures(path: Path) -> Structures
    Wertet das unbeschädigte Abbild aus (Signatur, Konfigurationsblock, Partitionstabelle,
    LUN-Dateien) und liefert die Lage der Strukturen. Fehler, wenn das Original nicht
    vollständig auswertbar ist.

CATALOG: tuple[Mutation, ...]
    Feste Liste, Reihenfolge stabil, Namen eindeutig.

prepare(mutation, pristine_dir: Path, target_dir: Path) -> Path
    Kopiert den Satz (bzw. nur die DHD-Datei bei dhd_only) nach target_dir, wendet
    mutation.apply an und gibt den Pfad der DHD-Datei zurück. Schreibt nie außerhalb
    von target_dir; Fehler, wenn target_dir unter test_data/ liegt.

sweep_variants(path: Path) -> Iterator[SweepVariant]
    Alle Varianten des Durchlaufs in fester Reihenfolge (research R1).

check_expected(log, sources, expected) -> None
    AssertionError mit Name der Beschädigung, Schritt, gefundener Stufe und Ergebnis,
    wenn outcome, severity oder keyword nicht passen.
```

## `tests/log_coverage.py`

```text
assert_view_hints_in_log(log, sources) -> None
    Jeder Hinweis der Ansichten steht im Log, mit der Stufe nach Spec 017:
    - Notizen der Datenträger (DiskNote): Eintrag „Datenträger <i>: <detail>“, Stufe
      ERROR bei file_missing, sonst HINT bei warning, sonst INFO
    - Zeilen der Laufwerkstabelle mit Fehlerstufe (außer „Datei fehlt“): Slot-Eintrag ERROR
    - Partitionen mit extends_beyond_file_end: genau ein HINT „reicht über“ mit Sprungziel
    - überlappende Paare: genau ein Eintrag je Paar
    - (falls in der Umsetzung ergänzt, research B1) nicht gespeicherte Bereiche der Grafik
```

## Katalog – Mindestinhalt (FR-003, SC-001)

Mindestens ein Eintrag je Zeile; die Umsetzung legt Stellen und Erwartungen fest.

| Art | Beschädigung | Ausgangsabbild |
|---|---|---|
| truncate | Länge 0; vor der Signatur; in der Signatur; im Konfigurationsblock; genau hinter dem Konfigurationsblock; vor der Partitionstabelle | `klein`, `folgesektoren` |
| truncate | im ersten Tabellensektor; an der Grenze zum Folgesektor (±1 Byte); im Folgesektor; mitten in einer Partition | `folgesektoren`, `alle_typen` |
| set_bytes | Signatur (erstes, letztes Byte); Geräteadresse; OS-Eintrag | `klein` |
| set_bytes | Laufwerkstabelle: ID/LUN ungültig, doppelt, Startblock rückwärts, Endmarke entfernt, Endmarke zu früh | `luns_grenze`, `viele_luns` (DHD allein) |
| set_bytes | Zeiger auf die Partitionstabelle; Verkettung: Selbstverweis, Rückverweis, Track ungültig, Sektor ≥ 32, `00 00` | `folgesektoren` |
| set_bytes | Typ-Byte `00`, unbekannter Typ, zweite Systempartition, Systempartition mit anderem Start; Name mit Steuerzeichen; Start/Größe → Überlappung, hinter Dateiende, hinter allen Laufwerken, Größe 0 | `alle_typen`, `hinter_dateiende`, `luns_grenze` |
| lun_file | Datei fehlt (vorn, Mitte, hinten in der Tabelle); zu kurz; leer; zu lang; kein Vielfaches von 512; zusätzliche Datei ohne Tabelleneintrag | `luns_grenze` |

## Tests (`tests/test_mutations.py`)

| Test | Prüft |
|---|---|
| `test_originals_have_no_errors[<szenario>]` | FR-009 |
| `test_catalog_is_complete` | SC-001, Validierungsregeln des Datenmodells, `open_item` steht in `docs/OFFENE_PUNKTE.md` |
| `test_mutation[<name>]` | FR-006 bis FR-008, je Eintrag |
| `test_byte_sweep_never_fails` | FR-004, mit `faulthandler`, meldet Position und Wert |
| `test_mutations_gui.py::test_gui_sample[<name>]` | FR-009a |
