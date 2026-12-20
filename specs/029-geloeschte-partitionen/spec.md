# Feature Specification: Reste gelöschter Partitionen sichtbar machen

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-17

**Status**: Implemented

**Input**: User description: "Reste gelöschter Partitionen in der Anwendung sichtbar machen. Beim Löschen mit HD-Tools wird nur das Typ-Byte eines Eintrags der Partitionstabelle auf 00 gesetzt; Name, Startblock und Größe bleiben als Rest stehen (HD-Tools rückt die folgenden Partitionen nach vorne, der Start des Rests kann danach auf eine andere Partition zeigen). Heute verwirft der Parser solche Reste und das Analyse-Log zählt sie nur bei den leeren Einträgen mit. Ziel: Reste als „gelöscht“ erkennbar machen, z. B. in der Partitionstabelle (eigene, deutlich abgesetzte Zeilen oder ein Filter) und als eigene Einträge im Analyse-Log, ohne dass sie als Überlappung gemeldet oder in der Grafik wie echte Partitionen dargestellt werden. Testdaten aus dem VICE-Generator vorhanden: Szenarien `geloescht` (Reste 3 und 5) und `folgesektoren` (Reste in Folgesektoren der Tabelle, Nummern ≥ 8). Analyse-Log ist betroffen (partition_table.py, entry_decision, GLOSSARY, Abdeckungstest, Nachbildungen in tools/vice_testdata/evaluate.py und tests/test_analysis_log.py). Optional mitklären: Einträge mit Größe 0 (Spec 025, Katalogeintrag alle_typen-groesse-null) werden heute ohne Hinweis als Partition übernommen."

Hintergrund: Spec 007/008 (Partitionstabelle und Tabellenansicht), Spec 010 (Grafik), Spec 017 (Analyse-Log), Spec 021 (Erkenntnis zum Löschen mit HD-Tools: nur das Typ-Byte wird `00`), Spec 022 (Szenario `geloescht`), Spec 023 (Szenario `folgesektoren`), Spec 024 (Szenario `luns_loeschen`), Spec 025 (Befund N1 B7, Katalogeintrag `alle_typen-groesse-null`) und die offenen Punkte „Reste gelöschter Partitionen in der Anwendung sichtbar machen“ und „Partitionen mit 0 Blöcken“ in `docs/OFFENE_PUNKTE.md`.

## Clarifications

### Session 2026-12-17

- Q: Wo sollen Reste gelöschter Partitionen erscheinen? → A: In der Partitionstabelle als eigene, deutlich abgesetzte Zeilen mit dem Typ „gelöscht“ und zusätzlich je als eigener Eintrag im Analyse-Log mit Sprung zur Zeile.
- Q: Sollen Reste in der Grafik auftauchen? → A: Nur bei Auswahl. Wählt man einen Rest in der Tabelle aus, deutet die Grafik seinen früheren Bereich mit einer gestrichelten Umrandung an. Ohne Auswahl zeigt die Grafik keine Reste.
- Q: Einträge mit Größe 0 mit in dieses Feature nehmen? → A: Ja. Sie werden weiter übernommen und angezeigt, bekommen aber einen Hinweis „hat 0 Blöcke“ im Analyse-Log (Stufe Hinweis, mit Sprungziel).

## User Scenarios & Testing *(mandatory)*

Akteure: der **Nutzer** von CMD PartitionScout, der ein Abbild einer CMD HD untersucht, z. B. um verlorene Daten wiederzufinden, und die **Testsuite**, die das an echten Abbildern aus dem VICE-Testdaten-Generator prüft.

Begriffe:

- **Leerer Eintrag**: ein Eintrag der Partitionstabelle, dessen 32 Bytes ab dem Typ-Byte alle null sind. So legt HD-DOS unbenutzte Plätze an.
- **Rest (gelöschte Partition)**: ein Eintrag mit Typ-Byte `00`, in dem Name, Startblock oder Größe noch ungleich null sind. So bleibt ein Eintrag stehen, nachdem HD-Tools die Partition gelöscht hat. Nachweise in den echten Abbildern: `geloescht` (3 DRITTE, 5 LETZTE), `folgesektoren` (10 ZEHN, 17 SIEBZEHN, 18 ACHTZEHN, 20 ZWANZIG), `luns_loeschen` (1 GRENZE).

### User Story 1 - Reste in der Partitionstabelle sehen (Priority: P1)

Als Nutzer möchte ich in der Partitionstabelle sehen, welche Partitionen früher angelegt und dann gelöscht wurden, mit ihrer Nummer, ihrem Namen, ihrem früheren Startblock und ihrer Größe. So weiß ich, dass es sie gab und wo ihre Daten ungefähr lagen.

**Why this priority**: Das ist der Kern des Features und der eigentliche Nutzen bei der Datenrettung. Heute sind Reste in der Anwendung unsichtbar.

**Independent Test**: Das echte Abbild `geloescht` öffnen. Die Partitionstabelle zeigt neben den fünf Partitionen zwei zusätzliche, deutlich abgesetzte Zeilen: 3 „DRITTE“ (Start 870, 1600 Blöcke) und 5 „LETZTE“ (Start 3153, 342 Blöcke), jeweils mit dem Typ „gelöscht“.

**Acceptance Scenarios**:

1. **Given** das Abbild `geloescht`, **When** es geöffnet wird, **Then** zeigt die Partitionstabelle die Reste 3 und 5 mit Nummer, Name, Startblock und Größe aus der Tabelle. Sie sind als „gelöscht“ gekennzeichnet und optisch von echten Partitionen abgesetzt.
2. **Given** das Abbild `folgesektoren`, **When** es geöffnet wird, **Then** erscheinen auch die Reste aus den Folgesektoren der Tabelle (Nummern 10, 17, 18, 20) mit ihrer richtigen Nummer.
3. **Given** ein Abbild ohne Reste (z. B. `leer`, `alle_typen`, `volle_tabelle`), **When** es geöffnet wird, **Then** zeigt die Partitionstabelle keine zusätzlichen Zeilen.
4. **Given** das Abbild `geloescht`, **When** es geöffnet wird, **Then** bleiben Zahl und Anordnung der echten Partitionen in Tabelle und Grafik unverändert, und es gibt keinen Überlappungshinweis wegen eines Rests.

---

### User Story 2 - Reste im Analyse-Log (Priority: P1)

Als Nutzer möchte ich im Analyse-Log bei jedem Sektor der Partitionstabelle sehen, welche Einträge Reste gelöschter Partitionen sind, statt sie nur in der Zahl der leeren Einträge versteckt zu finden. Ein Klick auf den Eintrag soll die zugehörige Zeile in der Partitionstabelle zeigen.

**Why this priority**: CLAUDE.md verlangt, dass Log und Ansichten nicht auseinanderlaufen. Was die Tabelle zeigt, muss auch im Log stehen.

**Independent Test**: Das Abbild `geloescht` öffnen. Im Schritt zur Partitionstabelle stehen zwei Einträge „Eintrag 3 „DRITTE“ … – Rest einer gelöschten Partition“ (sinngemäß) mit Startblock, Größe und Sprungziel. Die Zahl der übersprungenen leeren Einträge in Sektor 0 sinkt um 2.

**Acceptance Scenarios**:

1. **Given** das Abbild `geloescht`, **When** man den Reiter „Analyse“ öffnet, **Then** steht für jeden Rest genau ein Eintrag mit Stufe Info, Nummer, Name, früherem Start und Größe, Fundstelle (Dateiversatz, Typ-Byte) und Sprungziel zur Zeile in der Partitionstabelle.
2. **Given** dasselbe Abbild, **When** man auf einen solchen Eintrag klickt, **Then** wird die Zeile des Rests in der Partitionstabelle ausgewählt.
3. **Given** ein beliebiges Abbild, **When** das Log aufgebaut wird, **Then** zählt „… leere Einträge in Sektor n übersprungen“ nur noch echte leere Einträge, und leere Einträge plus Reste plus erkannte Einträge ergeben die Zahl der Plätze im Sektor.
4. **Given** das Glossar des Analyse-Logs, **When** man es öffnet, **Then** erklärt es den Begriff „Rest einer gelöschten Partition“ (sinngemäß) und grenzt ihn vom leeren Eintrag ab.

---

### User Story 3 - Früheren Bereich eines Rests in der Grafik andeuten (Priority: P2)

Als Nutzer möchte ich nach der Auswahl eines Rests in der Partitionstabelle in der Grafik sehen, welchen Bereich er früher belegt hat. Ohne Auswahl soll die Grafik nur echte Partitionen zeigen.

**Why this priority**: Das hilft beim Einordnen. Der frühere Bereich ist aber oft schon von anderen Partitionen belegt, weil HD-Tools nachrückt. Ohne Tabelle und Log hat die Grafik allein wenig Wert.

**Independent Test**: Im Abbild `geloescht` die Zeile 3 „DRITTE“ auswählen. Die Grafik zeigt eine gestrichelte Umrandung über den Blöcken 870 bis 2469, die sich klar von Auswahl und Warnrahmen echter Partitionen unterscheidet. Nach Auswahl einer echten Partition oder Aufheben der Auswahl ist die Umrandung weg.

**Acceptance Scenarios**:

1. **Given** das Abbild `geloescht` ohne Auswahl, **When** die Grafik angezeigt wird, **Then** enthält sie keine Darstellung von Resten.
2. **Given** dasselbe Abbild, **When** der Nutzer den Rest 3 in der Tabelle auswählt, **Then** deutet die Grafik dessen früheren Bereich als gestrichelte Umrandung an, auch über echte Partitionen hinweg, die heute dort liegen, und auf allen Datenträgern, über die der Bereich reicht.
3. **Given** ein ausgewählter Rest, **When** der Nutzer eine echte Partition auswählt oder die Auswahl aufhebt, **Then** verschwindet die Umrandung.
4. **Given** ein ausgewählter Rest, **When** der Nutzer in die Grafik klickt, **Then** kann er damit keinen Rest auswählen. Die Grafik wählt wie bisher nur echte Partitionen aus.

---

### User Story 4 - Hinweis bei Partitionen mit 0 Blöcken (Priority: P3)

Als Nutzer möchte ich einen Hinweis bekommen, wenn eine übernommene Partition laut Tabelle 0 Blöcke groß ist, weil das auf eine beschädigte oder ungewöhnliche Tabelle deutet.

**Why this priority**: Selten. Bisher nur als Mutation nachgewiesen (Spec 025, Befund N1 B7), aber mit wenig Aufwand im selben Schritt der Auswertung zu erledigen.

**Independent Test**: Mutation `alle_typen-groesse-null` öffnen. Die betroffene Partition wird weiter angezeigt, das Analyse-Log meldet sie mit Stufe Hinweis „… hat 0 Blöcke“ (sinngemäß) und Sprungziel.

**Acceptance Scenarios**:

1. **Given** die Mutation `alle_typen-groesse-null`, **When** sie geöffnet wird, **Then** werden weiter 8 Partitionen angezeigt, und Partition 4 trägt im Log einen Hinweis „hat 0 Blöcke“ mit Sprungziel.
2. **Given** die echten Abbilder ohne solche Einträge, **When** sie geöffnet werden, **Then** gibt es keinen solchen Hinweis.

---

### Edge Cases

- Rest mit leerem Namen, aber Startblock oder Größe ungleich null: gilt als Rest. Angezeigt wird er ohne Namen bzw. mit einem Platzhalter.
- Rest, dessen früherer Bereich auf eine andere, echte Partition zeigt (Nachrücken durch HD-Tools, z. B. `geloescht` 3 DRITTE bei 870): Es gibt keinen Überlappungshinweis, weder zwischen Rest und Partition noch zwischen zwei Resten.
- Mehrere Reste mit gleichem Startblock (`folgesektoren`: 10, 17, 18, 20 alle bei 1212): Jeder erscheint einzeln.
- Früherer Bereich eines Rests reicht über das Ende der Dateien, auf einen fehlenden Datenträger oder hinter das Ende der Laufwerkstabelle: kein Lagehinweis aus Spec 028 für Reste. Die Umrandung bei Auswahl zeigt den Bereich, soweit die Grafik ihn darstellt.
- Rest auf Platz 0 (Typ-Byte `00` am Platz der Systempartition): wird wie jeder andere Rest gezeigt. Die Prüfung der Systempartition bleibt unverändert.
- Typ-Byte `00`, aber nur unbekannte oder reservierte Bytes sind ungleich null (nicht Name, Start oder Größe): gilt als leerer Eintrag. Es wird nicht geraten.
- Fehlerhafte Partitionstabelle (keine Partitionen angezeigt): Es werden auch keine Reste in der Tabelle angezeigt. Das Log nennt die bis zum Abbruch gelesenen Reste wie die erkannten Einträge, „wird wegen des Fehlers nicht angezeigt“.
- Einträge hinter dem Ende der Sektorkette werden nicht gelesen und erscheinen daher auch nicht als Reste.
- Partition mit 0 Blöcken, die zugleich einen Lagehinweis aus Spec 028 hätte: Sie belegt keinen Block und bekommt deshalb nur den Hinweis „hat 0 Blöcke“.
- Ein Rest mit Größe 0: gilt als Rest, nicht als Partition mit 0 Blöcken. Bei seiner Auswahl zeigt die Grafik keine Umrandung, weil er keinen Block belegt.
- Sortierung: Die Tabelle ordnet echte Partitionen wie bisher. Reste stehen in einem eigenen Block dahinter, nach Nummer sortiert.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Die Anwendung MUSS beim Lesen der Partitionstabelle drei Arten von Einträgen unterscheiden: leerer Eintrag, Rest einer gelöschten Partition (Typ-Byte `00`, Name, Startblock oder Größe ungleich null) und erkannter Eintrag. Die bisherige Entscheidung für erkannte und verworfene Einträge bleibt unverändert.
- **FR-002**: Reste DÜRFEN NICHT als Partitionen gelten: keine Teilnahme an Überlappungsprüfung, Lageprüfung je Datenträger (Spec 028), Zählung der gefundenen Partitionen, Zuordnung zu Datenträgern („Übergreifend“/„Einfach“) und Grafik ohne Auswahl. Das Ergebnis der Auswertung für echte Partitionen MUSS für alle echten Abbilder gleich bleiben.
- **FR-003**: Die Partitionstabelle MUSS jeden Rest als eigene Zeile zeigen, mit Nummer, Name, früherem Startblock und Größe sowie dem Typ „gelöscht“. Die Zeilen MÜSSEN optisch deutlich von echten Partitionen abgesetzt sein (z. B. grau oder kursiv) und hinter den echten Partitionen nach Nummer sortiert stehen. Spalten ohne sinnvollen Wert für Reste (Volume, Layout, Systempartition) bleiben leer oder zeigen einen Strich.
- **FR-004**: Die Auswahl eines Rests in der Tabelle MUSS in der Grafik den früheren Bereich (Startblock bis Startblock + Größe − 1) als gestrichelte Umrandung andeuten, unterscheidbar von der Auswahl und vom Warnrahmen echter Partitionen. Die Auswahl einer echten Partition oder das Aufheben der Auswahl MUSS die Umrandung entfernen. Die Grafik DARF Reste weder ohne Auswahl zeigen noch per Klick auswählbar machen.
- **FR-005**: Das Analyse-Log MUSS im Schritt der Partitionstabelle für jeden Rest einen Eintrag mit Stufe Info enthalten: Nummer, Name, früherer Startblock, Größe, Fundstelle (Dateiversatz, Typ-Byte) und ein Sprungziel zur Zeile des Rests in der Partitionstabelle. Die Zählung „leere Einträge … übersprungen“ MUSS Reste ausschließen. Die Zusammenfassung am Ende des Logs MUSS für den Reiter der Partitionstabelle dieselbe Zahl von Zeilen nennen, die die Tabelle zeigt (Partitionen und Reste).
- **FR-006**: Das Glossar des Analyse-Logs MUSS den Begriff „Rest einer gelöschten Partition“ (Wortlaut legt der Plan fest) erklären, einschließlich der Herkunft (HD-Tools setzt beim Löschen nur das Typ-Byte auf `00`) und der Abgrenzung zum leeren Eintrag.
- **FR-007**: Für jede übernommene Partition (nicht für Reste) mit Größe 0 MUSS das Analyse-Log einen Hinweis „hat 0 Blöcke“ (sinngemäß) mit Stufe Hinweis und Sprungziel zur Partition enthalten. Die Partition wird weiter übernommen und angezeigt. Einen Lagehinweis aus Spec 028 bekommt sie nicht.
- **FR-008**: Die Abdeckungsregel (`tests/log_coverage.py`) MUSS prüfen, dass jeder in der Tabelle gezeigte Rest genau einen Log-Eintrag mit Sprungziel hat und umgekehrt.
- **FR-009**: Die Nachbildungen der Auswertung ohne Qt (`tools/vice_testdata/evaluate.py` und `analyse()` in `tests/test_analysis_log.py`) MÜSSEN mitgezogen werden, damit sie dieselben Log-Einträge liefern wie das Hauptfenster.
- **FR-010**: Die Tests MÜSSEN die Reste an echten Abbildern festhalten und mit den Sollwerten des Generators abgleichen: Für `geloescht` MÜSSEN die erkannten Reste genau den in der Szenariodatei bzw. `expected.json` als gelöscht geführten Einträgen entsprechen (Nummer und Name). Dazu kommen `folgesektoren` und `luns_loeschen` sowie mindestens ein Abbild ohne Reste.
- **FR-011**: Der Katalogeintrag `alle_typen-groesse-null` der Mutationstests MUSS vom Vermerk `open_item` auf das neue Verhalten (Hinweis „hat 0 Blöcke“) umgestellt werden. Mutationstests (Katalog und systematischer Durchlauf) MÜSSEN ohne Absturz und Hänger bleiben.
- **FR-012**: Sollwerte des Testdaten-Generators MÜSSEN konsistent bleiben. Ändern sich durch das Feature erwartete Hinweise eines Szenarios, MÜSSEN Szenariodatei und `expected.json` gemeinsam angepasst werden, sodass ein Neubau `UNVERÄNDERT` meldet. Erwartet wird keine Änderung, weil Reste als Info und nicht als Hinweis eingetragen werden.
- **FR-013**: `docs/OFFENE_PUNKTE.md` MUSS aktualisiert werden: die Punkte „Reste gelöschter Partitionen in der Anwendung sichtbar machen“ und „Partitionen mit 0 Blöcken“ abhaken, mit Verweis auf diese Spec.

### Key Entities

- **Eintrag der Partitionstabelle**: 32 Bytes an einem Platz (Nummer) in einem Sektor der Tabelle. Er ist entweder leer, ein Rest oder ein erkannter Eintrag (übernommen oder verworfen).
- **Rest einer gelöschten Partition**: Nummer, Name, früherer Startblock, Größe, früheres Typ-Byte (`00`, der ursprüngliche Typ ist nicht mehr bekannt) und Fundstelle in der Datei. Er hat keine Lage auf den Datenträgern im Sinne von Spec 028.
- **Partition**: wie bisher. Neu ist nur der Hinweis bei Größe 0.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Bei allen echten Abbildern stimmen die angezeigten Reste zu 100 % mit den Einträgen überein, die Typ-Byte `00` und noch Name, Start oder Größe haben. Bei `geloescht` stimmen sie mit den gelöschten Einträgen der Szenariodatei überein (2 von 2).
- **SC-002**: Bei allen echten Abbildern bleiben Zahl, Lage und Hinweise der echten Partitionen unverändert. Es entsteht kein neuer Überlappungs- oder Lagehinweis durch Reste.
- **SC-003**: Jeder in der Tabelle gezeigte Rest ist im Analyse-Log mit genau einem Eintrag samt Sprungziel zu finden, und kein Log-Eintrag verweist auf einen nicht gezeigten Rest.
- **SC-004**: Ein Nutzer erkennt in der Tabelle auf einen Blick, welche Zeilen Reste sind (eigener Typ „gelöscht“ und abgesetzte Darstellung), und findet nach einem Klick den früheren Bereich in der Grafik.
- **SC-005**: Die Testsuite wird um höchstens 5 Sekunden langsamer. Mutationstests laufen ohne Absturz und Hänger.

## Assumptions

- Die Unterscheidung „leer“ oder „Rest“ stützt sich nur auf Name, Startblock und Größe. Nachweis: In allen echten Abbildern sind unbenutzte Einträge ab dem Typ-Byte vollständig null, Reste behalten Name, Start und Größe (Spec 021, Spec 022).
- Der frühere Typ eines Rests ist nicht rekonstruierbar, weil HD-Tools genau das Typ-Byte löscht. Die Anwendung rät ihn nicht, z. B. nicht aus der Größe.
- Partitionsinhalte werden nicht gelesen. Ob die Daten eines Rests noch vorhanden sind, prüft die Anwendung nicht. Das wäre ein eigenes Feature (vgl. offener Punkt zu den Spuren des Löschfehlers).
- Die Grafik ändert sich nur durch die Umrandung bei Auswahl eines Rests. Legende und Tooltip echter Partitionen bleiben, wie sie sind. Ob die Legende einen Eintrag für die Umrandung bekommt, entscheidet der Plan.
- Die Reihenfolge der Auswertung in `MainWindow._show_disk_set` bleibt voraussichtlich gleich. Ändert sie sich, werden `evaluate.py` und `analyse()` gemeinsam angepasst (CLAUDE.md).
- Den Wortlaut der Log-Einträge, des Glossarbegriffs und der Tabellenspalte legt der Plan fest. Er orientiert sich an den vorhandenen Texten im Schritt der Partitionstabelle.
- Kein Feature-Branch, Arbeit auf `master` (CLAUDE.md).
