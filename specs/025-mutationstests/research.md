# Research: Mutationstests auf Basis echter Abbilder

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Datum**: 2026-12-16

Grundlage sind Vorversuche im Scratchpad mit den entpackten Abbildern `folgesektoren`, `klein` und `luns_grenze` und der Nachbildung `analyse()` aus `tests/test_analysis_log.py`.

## R1 – Laufzeit einer Auswertung und Aufbau des systematischen Durchlaufs

**Messung**: `analyse()` braucht für `folgesektoren` (32 MiB) und `klein` (2 MiB) gleichermaßen ca. 0,9–1,0 ms. Die Auswertung liest nur wenige Sektoren, die Dateigröße spielt kaum eine Rolle. Ein Vorversuch mit jedem Byte von Konfigurationsblock (`X·512 + $400 … $600`) und den ersten zwei Tabellensektoren (`$40000 … $40200` bei X = 384) von `folgesektoren` lief mit 1.364 Varianten in 1,6 s, ohne Ausnahme und ohne Auswertung über 0,1 s.

**Decision**: Der Durchlauf arbeitet auf **einer** Kopie im Testordner und verändert jedes Byte an Ort und Stelle (`r+b`, `seek`, `write`, nach der Auswertung zurückschreiben). Ersatzwerte je Byte: aus der festen Liste `orig ^ $FF`, `$00`, `$FF`, `orig ^ $01`, `orig ^ $80` die ersten drei, die vom Original abweichen. So bekommt jedes Byte genau drei Varianten, auch Bytes mit Wert `$00` (im Vorversuch bekamen sie nur eine). Das ergibt 1.024 × 3 = 3.072 Auswertungen, geschätzt 3,5 s.

**Rationale**: Kopieren je Variante (32 MiB) würde den Durchlauf um Größenordnungen verlangsamen. Mit drei festen Werten bleibt der Lauf deterministisch (FR-005), und die Fehlermeldung kann Byteposition und Wert nennen.

**Alternatives considered**: Zufällige Werte mit festem Startwert (schwerer nachzuvollziehen, kein Gewinn); alle 256 Werte je Byte (ca. 260.000 Auswertungen, viel zu langsam); `klein` statt `folgesektoren` (hat keinen Folgesektor, die Verkettung bliebe ungeprüft, Spec-Klärung 2).

## R2 – Schutz vor Endlosschleifen

**Befund**: Die einzige Schleife mit Datenabhängigkeit ist die Verkettung der Tabellensektoren in `read_partition_table`. Sie merkt sich besuchte Sektoren (`visited_sector_offsets`) und bricht bei einem Zyklus mit `invalid_chain` ab; ungültige Verweise lösen `_InvalidChainLink` aus. Die Signatursuche läuft über höchstens `Dateigröße / 64 KiB` Stellen. Die Laufwerkstabelle hat feste 56 Plätze. Vorversuche mit Selbstverweis, Rückverweis und Verweis außerhalb endeten in ca. 1 ms mit `invalid_chain`.

**Decision**: Kein externes Zeitlimit-Plugin. Die Mutationstests messen je Auswertung die Zeit und verlangen höchstens 0,5 s (großzügig gegenüber ca. 1 ms, auch auf langsameren Rechnern). Zusätzlich setzt der Durchlauf `faulthandler.dump_traceback_later(60, exit=True)`, damit eine echte Endlosschleife den Testlauf mit Stacktrace beendet statt ihn hängen zu lassen; danach `cancel_dump_traceback_later()`.

**Rationale**: `faulthandler` ist Standardbibliothek und funktioniert unter Linux, macOS und Windows, anders als `signal.alarm`. `pytest-timeout` wäre eine neue Abhängigkeit (FR-013).

**Alternatives considered**: `signal.alarm` (nicht unter Windows); Auswertung in eigenem Prozess mit Zeitlimit (viel langsamer); `pytest-timeout` (neue Abhängigkeit).

## R3 – Stufe von Schritt und Eintrag im Analyse-Log

**Befund**: Wenn die Partitionstabelle hinter dem Dateiende liegen würde (`invalid_location`, z. B. Datei abgeschnitten bei `X·512 + $600` oder bei `$40000`), steht der Fehler nicht als Eintrag, sondern als eigene Stufe des Schritts (`LogStep.own_severity`); das Ergebnis meldet „0 Hinweise und 1 Fehler“. Ebenso bei fehlender Signatur. `LogStep.severity` fasst beides zusammen.

**Decision**: Ein Katalogeintrag prüft die Stufe über `LogStep.severity` des betroffenen Schritts und das Stichwort in `LogStep.result` **oder** in einem Eintrag des Schritts. Wo die Stufe aus einem Eintrag kommt, muss der Eintrag mit Stichwort die erwartete Stufe haben.

**Rationale**: So passt die Prüfung zu beiden Arten, wie das Log Befunde ausdrückt, ohne dass Tests von der genauen Stelle abhängen (Spec-Klärung 4).

## R4 – Befunde aus den Vorversuchen (Kandidaten nach FR-010)

Keine Ausnahme, keine Endlosschleife. Auffällig, in der Umsetzung genauer zu prüfen und nach FR-010 zu behandeln:

- **B1 – Datei eines Laufwerks kürzer als ihr Bereich**: Wird `luns_grenze.s01` auf 100 Blöcke oder 0 Byte gekürzt, hat Datenträger 1 im Log keinen eigenen Hinweis; nur Partitionen, die über das Ende reichen, bekommen den Hinweis „reicht über …“. Wird die DHD-Datei auf die Hälfte gekürzt (`dhd_short`), gibt es **gar keinen** Hinweis, obwohl Partition 1 (Block 528–8720) hinter dem neuen Dateiende (Block 4096) endet: `available_end_blocks` nimmt das Ende des am weitesten hinten liegenden Laufwerks, nicht das Ende der Datei, auf der die Partition liegt. Die Grafik zeigt solche Bereiche vermutlich als „nicht gespeichert“ (Spec 013). Zu prüfen: Steht jeder „nicht gespeicherte“ Bereich der Grafik auch im Log (Abdeckungsregel)? Wahrscheinlich eine Lücke im Log (klein, beheben) und eine Lücke in der Warnung „reicht über das Dateiende“ je Laufwerk (größer, ggf. offener Punkt).
- **B2 – fehlende LUN-Datei, ungleiche Wirkung**: Fehlt `luns_grenze.s01` (in der Tabelle zuletzt, Block 14336–18432), melden die Partitionen 3 und 4 „reicht über …“. Fehlt `luns_grenze.s10` (in der Mitte, Block 8192–14336), meldet keine Partition etwas, obwohl Partition 2 und 3 auf ihr liegen. Ursache wie B1: `available_end_blocks` ist das Ende des hintersten vorhandenen Laufwerks. Fachlich wäre „liegt auf einem fehlenden Laufwerk“ der passende Hinweis. Vermutlich offener Punkt (neue Art von Hinweis), die Tests halten den heutigen Stand fest.
- **B3 – LUN-Datei länger als ihr Bereich**: erzeugt einen Info-Eintrag („… 10 Blöcke weniger …, für HD-DOS nicht erreichbar“). Plausibel, keine Änderung.
- **B4 – Verkettung endet zu früh (`00 00` im zweiten Sektor)**: `invalid_chain`, Fehler im Log, keine Partitionen. HD-DOS beendet die Kette nur mit `00 FF`; plausibel, keine Änderung.
- **B5 – Abschneiden mitten im Konfigurationsblock**: keine Signatur mehr erreichbar → wie „keine Signatur“, Fehler im Schritt „CMD-HD-Signatur suchen“. Plausibel.

Diese Liste ist Ausgangspunkt, nicht abschließend. Weitere Befunde aus dem Katalog kommen als Nachtrag hinzu (FR-012).

## R5 – Kopieren der Ausgangsabbilder

**Decision**: Die Mutationstests entpacken jedes verwendete Szenario **einmal je Testlauf** in einen sitzungsweiten, schreibgeschützt behandelten Ordner (`tmp_path_factory`, wie `_shared_real_images` in `tests/conftest.py`). Jede Beschädigung kopiert daraus nur die Dateien des Satzes in ihren eigenen `tmp_path` und verändert die Kopie. Für `viele_luns` werden nur Beschädigungen der DHD-Datei allein verwendet (4 MiB, wie `real_dhd_alone`). LUN-Beschädigungen nutzen `luns_grenze` (9 MiB). Abbilder mit 32 MiB (`folgesektoren`, `alle_typen`) werden nur für wenige Einträge und den Durchlauf genutzt.

**Rationale**: Das bestehende Fixture `real_image` entpackt nicht geteilte Szenarien in jedem Test neu (32 MiB xz ≈ 0,2 s). Bei ca. 50 Einträgen wären das ca. 10 s; mit einmaligem Entpacken bleibt es bei ca. 1 s plus ca. 15 ms je Kopie. Keine Symlinks (unter Windows nicht zuverlässig).

**Alternatives considered**: Symlinks für unveränderte LUN-Dateien (Windows); Beschädigungen nur auf `klein` (deckt Folgesektoren und mehrere Laufwerke nicht ab).

## R6 – Abdeckungsregel wiederverwenden

**Befund**: Der Abdeckungstest `test_every_hint_of_the_views_is_in_the_log` prüft die Regel nur für ein synthetisches Abbild, die Prüfungen stehen direkt im Test.

**Decision**: Die Prüfungen werden in eine Hilfsfunktion `assert_view_hints_in_log(log, sources)` in einem neuen Testhilfsmodul `tests/log_coverage.py` verschoben. Der bestehende Test ruft sie auf (und behält seine zusätzlichen `assert any(...)` für die erwarteten Arten), die Mutationstests rufen sie für jede Beschädigung auf. Ergänzt wird die Regel um „nicht gespeicherte“ Bereiche der Grafik, falls B1 das bestätigt.

## R7 – Stichproben im Hauptfenster

**Decision**: Ein Test öffnet sechs Beschädigungen, je Art eine (abgeschnitten, Byte in Laufwerkstabelle, Byte in Partitionseintrag, Zyklus in der Verkettung, fehlende LUN-Datei, zu kurze LUN-Datei), über `_lun_window` aus `tests/test_main_window.py` im Hauptfenster, schaltet auf die Reiter „DevBlock“ und „Analyse“, verarbeitet die Ereignisse und schließt die Datei wieder. Er prüft nur, dass dabei keine Ausnahme auftritt (auch nicht in Qt-Slots: `sys.excepthook` wird während des Tests auf eine Liste umgebogen und am Ende geprüft).

**Rationale**: Ausnahmen in Qt-Slots landen sonst nur auf stderr, und der Test bliebe grün.

## R8 – Analyse-Log

**Decision**: Betroffen. Behebungen nach FR-010 ändern `analysis_log.py` (Einträge, ggf. `GLOSSARY`) und, falls die Auswertung selbst geändert wird (B1), `disk_set.py` oder `partition_table.py`. Dann müssen `MainWindow._show_disk_set`, `tools/vice_testdata/evaluate.py` und `analyse()` in `tests/test_analysis_log.py` gleich bleiben bzw. mitgezogen werden (CLAUDE.md). Die Mutationstests selbst nutzen `analyse()` und ändern die Reihenfolge nicht.

## Nachtrag N1 – Ergebnisse des Katalogs (T016, T021)

Stand nach US1/US2: 55 Beschädigungen über 6 Szenarien, 3.072 Varianten im Durchlauf, 7 Stichproben im Hauptfenster.

- **Abstürze, Hänger**: keine. Jede Auswertung dauert höchstens ca. 3 ms (Grenze 0,5 s). Der Durchlauf über `folgesektoren` braucht ca. 3,5 s. Nichts für T022.
- **Abdeckungsregel** (bisheriger Umfang): bei allen 55 Beschädigungen erfüllt.
- **Log-Befunde**:
  - **B1a – nicht gespeicherte Bereiche fehlen im Log** (klein, beheben, T023): Ist die Datei eines Datenträgers kürzer als der angezeigte Bereich, zeigt die Grafik den Rest als „nicht gespeichert“ (eigener Block hinter der letzten Partition bzw. schraffierte Partitionsteile). Der Log-Eintrag des Datenträgers nennt nur Bereich und Anzeigelänge. Betroffen u. a. `luns_grenze-dhd-halbiert` (gar kein Hinweis), `luns_grenze-s01-zu-kurz`, `luns_grenze-s01-leer`, `alle_typen-mitten-in-partition`, `klein-endmarke-fehlt`, aber auch das unbeschädigte `hinter_dateiende` (Laufwerkstabelle bis Block 16384, Datei 2048 Blöcke). Weil das bei gekürzten Abbildern normal ist (Spec 013), bekommt der Datenträger-Eintrag einen Satz auf Stufe Info, keinen Hinweis (tasks.md T023, analyze U2).
  - **B1b – Partition reicht über das Ende ihrer Datei** (größer, offener Punkt, T024): Die Warnung „reicht über das Ende der vorhandenen Dateien“ vergleicht nur mit dem Ende der am weitesten hinten liegenden Datei (`available_end_blocks`). Partition 1 von `luns_grenze-dhd-halbiert` endet bei Block 8720 hinter der gekürzten DHD-Datei (4096 Blöcke) und bekommt keinen Hinweis. Eine Prüfung je Datenträger ändert die Auswertung in `partition_table.py`/`disk_set.py` und die Hinweise der Partitionstabelle.
  - **B2 – Partitionen auf fehlenden Datenträgern** (größer, offener Punkt, T024): Fehlt `luns_grenze.s10` (in der Tabelle in der Mitte), meldet nur der Datenträger „Datei fehlt“ (Fehler); die Partitionen 1–3 darauf bekommen keinen eigenen Hinweis. Fehlt die hintere Datei `.s01`, melden die Partitionen 3 und 4 „reicht über …“. Ein eigener Hinweis „liegt auf einem fehlenden Datenträger“ wäre eine neue Art von Hinweis.
  - **B6 – unplausible Werte im Konfigurationsblock** (größer, offener Punkt): Geräteadresse `$FF` (`klein-geraeteadresse`) wird ohne Hinweis angezeigt. Eine Plausibilitätsprüfung der Felder ist eine neue Regel für Log und DevBlock-Ansicht.
  - **B7 – Partitionen mit 0 Blöcken** (größer, offener Punkt): `alle_typen-groesse-null` wird als Partition mit 0 Blöcken übernommen, ohne Hinweis. Ob HD-DOS solche Einträge anlegen kann und wie sie anzuzeigen sind, ist ungeklärt.
- **Bewusst so belassen** (plausibel, im Log beschrieben): Tabellenzeiger einen Sektor weiter und `00 FF` im ersten Tabellensektor lesen weniger Partitionen ohne Hinweis, weil HD-DOS genauso liest; unbekannter Typ wird als „Typ Unbekannt“ (Info) übernommen; eine LUN-Datei, die länger ist als ihr Bereich, ergibt einen Info-Eintrag; der angebrochene letzte Block zählt mit, deshalb reicht eine Partition, die ein Byte hinter dem Dateiende endet, nicht „über das Ende“ (Hinweis „kein Vielfaches von 512“ steht im Log).

## Nachtrag N2 – Behandlung der Befunde (T022–T028, FR-012)

| Befund | Beschädigung(en) | Behandlung |
|---|---|---|
| Abstürze, Hänger | keine (Katalog, Durchlauf, Stichprobe) | nichts zu beheben (T022) |
| B1a nicht gespeicherte Bereiche fehlen im Log | `luns_grenze-dhd-halbiert`, `luns_grenze-s01-zu-kurz`, `luns_grenze-s01-leer`, `alle_typen-mitten-in-partition`, `klein-endmarke-fehlt`, `folgesektoren-hinter-tabelle`; Original `hinter_dateiende` | **behoben** in `src/cmd_partitionscout/analysis_log.py` (`_unstored_reason`): Der Eintrag des Datenträgers im Schritt „Datenträger anordnen“ nennt den Bereich, Stufe Info, entschieden mit denselben Abschnitten wie die Grafik (`build_disk_segments`); Glossarbegriff „nicht gespeichert“; Abdeckungsregel in `tests/log_coverage.py` prüft beide Richtungen; Tests in `tests/test_analysis_log.py`. Die erwarteten Hinweise der echten Abbilder bleiben unverändert (keine neue Stufe Hinweis) |
| B1b Partition reicht über das Ende ihrer Datei | `luns_grenze-dhd-halbiert` | offener Punkt „Partition reicht über das Ende ihrer Datei“ |
| B2 Partitionen auf fehlenden Datenträgern | `luns_grenze-s10-fehlt` | offener Punkt „Partitionen auf fehlenden Datenträgern“ |
| B6 unplausible Werte im Konfigurationsblock | `klein-geraeteadresse` | offener Punkt „Felder des Konfigurationsblocks auf Plausibilität prüfen“ |
| B7 Partitionen mit 0 Blöcken | `alle_typen-groesse-null` | offener Punkt „Partitionen mit 0 Blöcken“ |

Reihenfolge der Auswertung und Signatur von `build_open_log` sind unverändert; `MainWindow._show_disk_set`, `tools/vice_testdata/evaluate.py` und `analyse()` brauchen keine Anpassung (T026). Die Katalogeinträge mit `open_item` halten den heutigen Stand fest; `test_catalog_is_complete` prüft, dass jeder genannte Punkt offen in `docs/OFFENE_PUNKTE.md` steht.
