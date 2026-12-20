# Feature Specification: Partitionstabelle an Referenz (DirMaster) angleichen

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-11

**Status**: Implemented

**Input**: User description: "Fix: Partitionstabelle stimmt nicht mit der Referenz (DirMaster v3.1.5) überein. Referenzbilder: test_data/drive56.png (für test_data/drive56.dhd) und test_data/empty_x64sc_.png (für test_data/empty_x64sc_.dhd). Fehler 1 – Partitionsnummern beginnen bei 1 statt 0. Fehler 2 – Partitionen fehlen, wenn ihr Datenbereich über das Dateiende hinausreicht. Abnahme: Die Tabellen für beide Testdateien entsprechen in Nummer, Name, Typ und Anzahl den Referenzbildern."

## Abgelöst oder geändert durch

Spätere Specs haben einzelne Anforderungen dieser Spec abgelöst oder geändert. Der ursprüngliche Text unten bleibt unverändert stehen; es gilt die hier genannte neue Anforderung. Abgleich mit Code und Tests: `docs/SPEC_ABDECKUNG.md` (Stand 17.12.2026).

| Anforderung | Ursprünglich (kurz) | Abgelöst oder geändert durch | Was jetzt gilt |
|---|---|---|---|
| FR-005 | Hinweis mit Partitionsnummer wird protokolliert | [Spec 017](../017-analyse-log/spec.md) FR-019; [Spec 028](../028-partitionen-je-datentraeger/spec.md) FR-002 bis FR-004 | Für den Nutzer steht der Hinweis im Analyse-Log und in den Ansichten; seit Spec 028 wird je Datenträger geprüft, und der Hinweis nennt Datei und Block. |
| FR-009 | `test_data/drive56.dhd` und Bilder eingecheckt | [Spec 024](../024-vice-mehrere-luns/spec.md) FR-011; Aufräumen am 16.12.2026 (`docs/OFFENE_PUNKTE.md`) | `drive56.dhd`, `drive56.png` und `empty_x64sc_.png` sind gelöscht. Ersatz ist der gescrubbte Nachbau `viele_luns` unter `test_data/real/`. |
| FR-010 | Tests gegen `drive56` und `empty_x64sc_` | [Spec 021](../021-vice-testdaten-generator/spec.md) FR-008, FR-031; [Spec 024](../024-vice-mehrere-luns/spec.md) FR-011a, FR-014 | Geprüft wird an den VICE-Abbildern `viele_luns` (statt `drive56`) und `hinter_dateiende` (statt `empty_x64sc_`), ohne Skips. |
| SC-001 | `drive56`: 2 Zeilen wie die Referenz | [Spec 024](../024-vice-mehrere-luns/spec.md) FR-011a | Wie FR-010, mit `viele_luns`. |
| SC-002 | `empty_x64sc_`: 4 Zeilen wie die Referenz | [Spec 021](../021-vice-testdaten-generator/spec.md) FR-008, FR-031 | Wie FR-010, mit `hinter_dateiende`. |

## Ausgangslage

Die Partitionstabelle im Hauptfenster (Spec 008) weicht bei beiden Testdateien von der Referenzanzeige in DirMaster v3.1.5 ab:

| Datei | Referenz (DirMaster) | Aktuelle Anzeige |
|-------|----------------------|------------------|
| `test_data/drive56.dhd` | 0 SYSTEM (SYS), 1 NATIVE#01 (NAT) | 1 SYSTEM, 2 NATIVE#01 |
| `test_data/empty_x64sc_.dhd` | 0 SYSTEM (SYS), 1 65280 (NAT), 2 2 (NAT), 3 1581 (81) | 1 SYSTEM, 2 65280, 3 2 — Partition „1581“ fehlt |

Die Referenzbilder liegen als `test_data/drive56.png` und `test_data/empty_x64sc_.png` vor.

**Ursache 1**: Angezeigt wird eine fortlaufend vergebene interne ID (beginnt bei 1), nicht die Partitionsnummer. Laut DHD-Formatbeschreibung ist die Partitionsnummer die Position des Eintrags in der CMD-Partitionstabelle (8 Einträge pro Tabellensektor, beginnend bei 0); die Systempartition ist immer Partition 0.

**Ursache 2**: `empty_x64sc_.dhd` ist 34.094.080 Bytes (66.590 Blöcke à 512 Bytes) groß. Partition 3 „1581“ (Typ 1581, Start 65.808 Blöcke, Größe 1.600 Blöcke) endet bei Byte 34.512.896, also hinter dem physischen Dateiende. Solche Einträge werden derzeit verworfen. Das Image ist gekürzt: Nicht beschriebene Blöcke am Ende fehlen (typisch für von Emulatoren wie VICE x64sc erzeugte Images). DirMaster zeigt die Partition dennoch an.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Partitionsnummern wie auf dem Gerät anzeigen (Priority: P1)

Als Benutzer möchte ich in der Partitionstabelle dieselben Partitionsnummern sehen, die das CMD HD und andere Werkzeuge (z. B. DirMaster) verwenden. So kann ich Partitionen eindeutig zuordnen, etwa für Laufwerksbefehle, die eine Partitionsnummer erwarten.

**Why this priority**: Falsche Nummern führen direkt zu Verwechslungen von Partitionen und betreffen jede geöffnete Datei.

**Independent Test**: `test_data/drive56.dhd` öffnen und prüfen, dass die Tabelle die Zeilen „0 SYSTEM“ und „1 NATIVE#01“ zeigt.

**Acceptance Scenarios**:

1. **Given** `test_data/drive56.dhd` ist geöffnet, **When** die Partitionstabelle angezeigt wird, **Then** zeigt sie genau zwei Zeilen: Nummer 0 „SYSTEM“ (Systempartition) und Nummer 1 „NATIVE#01“ (Native).
2. **Given** eine Partitionstabelle enthält die Systempartition, **When** die Tabelle angezeigt wird, **Then** hat die Systempartition die Nummer 0.
3. **Given** in einer Partitionstabelle ist ein Eintrag zwischen zwei belegten Einträgen gelöscht (Typ „keine Partition“), **When** die Tabelle angezeigt wird, **Then** behalten die nachfolgenden Partitionen ihre Positionsnummer, und in der Nummerierung entsteht eine Lücke.
4. **Given** eine Partition steht im zweiten Tabellensektor an der ersten Position, **When** die Tabelle angezeigt wird, **Then** hat sie die Nummer 8.

---

### User Story 2 - Alle Partitionen gekürzter Images anzeigen (Priority: P1)

Als Benutzer möchte ich alle in der Partitionstabelle eingetragenen Partitionen sehen, auch wenn das Image-File am Ende gekürzt ist. So fehlen bei Emulator-Images keine Partitionen.

**Why this priority**: Fehlende Partitionen verfälschen den Inhalt des Datenträgers. Gekürzte Images sind bei Emulator-Images der Normalfall.

**Independent Test**: `test_data/empty_x64sc_.dhd` öffnen und prüfen, dass vier Zeilen (0–3) angezeigt werden, einschließlich „3 1581“ vom Typ 1581.

**Acceptance Scenarios**:

1. **Given** `test_data/empty_x64sc_.dhd` ist geöffnet, **When** die Partitionstabelle angezeigt wird, **Then** zeigt sie genau vier Zeilen: 0 „SYSTEM“ (Systempartition), 1 „65280“ (Native), 2 „2“ (Native), 3 „1581“ (1581).
2. **Given** der Datenbereich einer Partition reicht ganz oder teilweise über das Dateiende hinaus, **When** die Partitionstabelle eingelesen wird, **Then** wird die Partition trotzdem übernommen, mit Startposition und Größe aus der Tabelle.
3. **Given** eine Partition reicht über das Dateiende hinaus, **When** sie eingelesen wird, **Then** wird ein Hinweis protokolliert, der die Partitionsnummer und das Überschreiten des Dateiendes nennt.

---

### User Story 3 - Regressionsschutz mit Referenzdateien (Priority: P2)

Als Entwickler möchte ich, dass beide Testdateien mit ihren Referenzbildern Teil der automatisierten Tests und des Repositorys sind. So fallen erneute Abweichungen von der Referenz sofort auf.

**Why this priority**: Verhindert, dass der Fehler unbemerkt zurückkehrt. Für den Benutzer ist das nachrangig gegenüber der eigentlichen Korrektur.

**Independent Test**: Die Testsuite ausführen. Die Tests für beide Testdateien prüfen Nummer, Name, Typ und Anzahl der Partitionen gegen die Referenzwerte.

**Acceptance Scenarios**:

1. **Given** die Testsuite wird ausgeführt, **When** die Tests für `drive56.dhd` und `empty_x64sc_.dhd` laufen, **Then** prüfen sie Nummer, Name, Typ und Anzahl gegen die Referenzwerte dieser Spezifikation.
2. **Given** das Repository wird frisch ausgecheckt, ohne `empty_x64sc_.dhd`, **When** die Testsuite läuft, **Then** wird der Test für diese Datei übersprungen statt zu scheitern, und der synthetische Test für gekürzte Images läuft trotzdem.
3. **Given** das Repository wird ausgecheckt, **When** `test_data/` betrachtet wird, **Then** liegen dort `drive56.dhd` und beide Referenzbilder, aber nicht `empty_x64sc_.dhd`.

---

### Edge Cases

- Ein Partitionseintrag beginnt komplett hinter dem Dateiende: Er wird angezeigt, und ein Hinweis wird protokolliert (wie in User Story 2).
- Ein Systempartitionseintrag (Typ System) steht nicht an Position 0 oder beginnt nicht am CMD-HD-Start: Er wird wie bisher nicht als gültige Partition übernommen (Regel aus Spec 007 bleibt).
- Die Verkettung der Tabellensektoren ist ungültig, bildet eine Schleife, oder ein Tabellensektor liegt hinter dem Dateiende: Das Einlesen schlägt wie bisher fehl, und es wird keine Teilliste angezeigt (Regeln aus Spec 007 bleiben).
- Eine Datei enthält 254 Partitionen über mehrere Tabellensektoren: Die Nummern entsprechen durchgehend der Tabellenposition (Sektorindex × 8 + Position im Sektor).
- Überlappende Partitionen werden wie bisher protokolliert. Bezeichnet werden sie dabei mit ihrer Partitionsnummer.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Die Spalte „Partitions-ID“ der Partitionstabelle MUST die Partitionsnummer anzeigen. Das ist die Position des Eintrags in der CMD-Partitionstabelle (Index des Tabellensektors × 8 + Position im Sektor, beginnend bei 0).
- **FR-002**: Gelöschte oder leere Einträge (Typ „keine Partition“) MUST NOT die Nummer nachfolgender Partitionen verändern.
- **FR-003**: Die Systempartition MUST mit der Nummer 0 angezeigt werden.
- **FR-004**: Partitionseinträge MUST NOT allein deshalb verworfen werden, weil ihr Datenbereich (Start + Größe) ganz oder teilweise hinter dem physischen Dateiende liegt.
- **FR-005**: Für jede Partition, deren Datenbereich über das Dateiende hinausreicht, MUST beim Einlesen ein Hinweis protokolliert werden, der die Partitionsnummer nennt.
- **FR-006**: Alle übrigen Einleseregeln aus Spec 007 (Verkettung, Schleifenerkennung, Dateiende innerhalb der Tabellensektoren, Regeln für die Systempartition) MUST unverändert gelten.
- **FR-007**: Die interne, eindeutige Partitions-ID aus Spec 008 (FR-012) MAY als interne Referenz bestehen bleiben, MUST aber nicht mehr als angezeigte Nummer verwendet werden.
- **FR-008**: Reihenfolge, Spalten und Anzeigeverhalten der Tabelle aus Spec 008 MUST erhalten bleiben. Nur der Inhalt der Spalte „Partitions-ID“ und die Menge der angezeigten Partitionen ändern sich.
- **FR-009**: `test_data/drive56.dhd`, `test_data/drive56.png` und `test_data/empty_x64sc_.png` MUST im Repository liegen. `test_data/empty_x64sc_.dhd` (ca. 32,5 MiB) MUST NOT eingecheckt werden. Die Datei wird von Git ignoriert und liegt nur lokal vor.
- **FR-010**: Die automatisierten Tests MUST `drive56.dhd` gegen die Referenzwerte prüfen. Für `empty_x64sc_.dhd` MUST es einen Test geben, der die Datei gegen die Referenzwerte prüft, wenn sie lokal vorhanden ist, und sonst übersprungen wird. Zusätzlich MUST ein synthetisch erzeugtes, gekürztes Image mit derselben Partitionsstruktur (vier Einträge, Slot 3 reicht über das Dateiende) das Verhalten unabhängig von der lokalen Datei absichern.

### Key Entities

- **Partitionseintrag**: Ein belegter Eintrag der CMD-Partitionstabelle. Wichtige Attribute: Partitionsnummer (Tabellenposition ab 0), Name, Typ, Startposition und Größe in Blöcken, Systemkennzeichnung. Neu ist eine Kennzeichnung, ob der Datenbereich über das Dateiende hinausreicht.
- **Referenzdatensatz**: Die erwartete Partitionsliste je Testdatei (Nummer, Name, Typ), abgeleitet aus den DirMaster-Referenzbildern.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Für `test_data/drive56.dhd` stimmen 100 % der angezeigten Zeilen in Nummer, Name, Typ und Anzahl (2 Zeilen) mit der Referenz überein.
- **SC-002**: Für `test_data/empty_x64sc_.dhd` stimmen 100 % der angezeigten Zeilen in Nummer, Name, Typ und Anzahl (4 Zeilen) mit der Referenz überein.
- **SC-003**: Keine Partition, die in der Tabelle eingetragen ist und die Gültigkeitsregeln aus Spec 007 erfüllt, fehlt in der Anzeige. Das gilt auch, wenn ihr Datenbereich hinter dem Dateiende liegt.
- **SC-004**: Alle bestehenden Tests zu Verkettung, Schleifen und Dateiende innerhalb der Tabellensektoren bestehen weiterhin. Wo sie die angezeigte Nummer prüfen, werden sie an die Nummerierung ab 0 angepasst.

## Assumptions

- DirMaster v3.1.5 gilt als maßgebliche Referenz für Nummerierung und Vollständigkeit.
- Die Typbezeichnung bleibt in der deutschen Langform des Programms („Systempartition“, „Native“, „1581“). Die DirMaster-Kürzel (SYS, NAT, 81) werden nicht übernommen. Verglichen wird der Typ inhaltlich.
- Die Spalten „Startposition“ und „Größe“ zeigen weiterhin die Werte aus der Partitionstabelle. Sie werden nicht auf das physische Dateiende gekürzt.
- Die grafische Datenträgerdarstellung zeigt derzeit keine Partitionen. Sie liegt außerhalb dieses Fixes. Die angezeigte Datenträgergröße basiert weiterhin auf der Dateigröße.
- Die Kopfzeile von DirMaster (Name der Standardpartition, „HD 1“) gehört nicht zum Umfang dieses Fixes.
- Ein sichtbarer Hinweis in der Tabelle auf Partitionen hinter dem Dateiende ist nicht gefordert. Es genügt der protokollierte Hinweis zusammen mit der Kennzeichnung im Partitionseintrag.
