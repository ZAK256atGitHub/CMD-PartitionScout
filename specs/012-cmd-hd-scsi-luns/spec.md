# Feature Specification: CMD-HD-Images mit weiteren SCSI-LUN-Dateien

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-11

**Status**: Implemented

**Input**: User description: "Die Datei docs/Vice CMD HD LUN.md beschreibt, wie der Emulator VICE weitere Images für alle SCSI-LUNs einer CMD-HD einbindet; im Ordner test_data/drive56 liegen dazu Testdateien. Die Anwendung soll auch mit diesen LUN-Dateien umgehen können."

## Abgelöst oder geändert durch

Spätere Specs haben einzelne Anforderungen dieser Spec abgelöst oder geändert. Der ursprüngliche Text unten bleibt unverändert stehen; es gilt die hier genannte neue Anforderung. Abgleich mit Code und Tests: `docs/SPEC_ABDECKUNG.md` (Stand 17.12.2026).

| Anforderung | Ursprünglich (kurz) | Abgelöst oder geändert durch | Was jetzt gilt |
|---|---|---|---|
| FR-008 | kürzere Datei: Rest „Nicht vorhanden“ | [Spec 013](../013-tabellenende-nicht-gespeichert/spec.md) FR-007, FR-008 | Der Rest heißt „Nicht gespeichert“ (grau); „Nicht vorhanden“ gilt nur noch für fehlende Dateien und Bereiche hinter dem Tabellenende. |
| FR-009 | längere Datei: „überlappt nächsten Datenträger“ | [Spec 015](../015-gekuerzte-laufwerke/spec.md) FR-001, FR-003, FR-004 | Der Teil hinter dem Bereichsende heißt „Nicht genutzt“, die Zeile trägt „gekürzt eingetragen (N Blöcke ungenutzt)“; „Überlappt“ entfällt. |
| SC-001 | `drive56` mit 56 Zeilen | [Spec 024](../024-vice-mehrere-luns/spec.md) FR-011, FR-011a | Geprüft am Nachbau `viele_luns`. |
| SC-002 | `drive56.dhd` allein: 55 Zeilen, 54 „Datei fehlt“ | [Spec 024](../024-vice-mehrere-luns/spec.md) FR-011, FR-011a | Geprüft an `viele_luns.dhd` allein. |
| SC-007 | `empty_x64sc_`: Partition 3 bis zum Ende, rot | [Spec 021](../021-vice-testdaten-generator/spec.md) FR-008, FR-031 | Geprüft an `hinter_dateiende`. |

## Clarifications

### Session 2026-12-11

- Q: Woran wird erkannt, welche LUN-Dateien zu einer `.dhd` gehören? → A: Allein über den Dateinamen, genau wie VICE: gleiches Verzeichnis, Basisname exakt gleich, Endung `s`/`S` (Schreibweise wie das `d`/`D` der `.dhd`-Endung) + ID-Ziffer 0–6 + LUN-Ziffer 0–7; `.s00` wird ignoriert, die `.dhd` ist immer ID 0 / LUN 0.
- Q: Woher kommt die Startposition eines Datenträgers im gemeinsamen CMD-Blockraum? → A: Aus der Laufwerkstabelle im Konfigurationsblock der `.dhd` (so arbeitet das CMD-DOS). Dateien ohne Eintrag (z. B. `drive56.s67`) – oder alle Dateien, wenn die `.dhd` keinen gültigen Konfigurationsblock hat – werden lückenlos hinter dem bisherigen Ende angehängt, in ID/LUN-Reihenfolge; fehlende Dateien hinterlassen dabei keine Lücke. Eine spätere Ansichtsoption für andere Anordnungen ist denkbar.
- Q: Wie werden die Datenträger dargestellt? → A: Eine Zeile je Datenträger, Reihenfolge nach ID/LUN, die `.dhd` immer oben.
- Q: Was steht im Infobereich einer Zeile? → A: Alles wie bisher („Datenträger N“, Größe) plus SCSI-ID/LUN und Dateiname; die Zeilenhöhe wird angepasst.
- Q: Partitionen über Datenträgergrenzen? → A: In Teilblöcke je Datenträger aufteilen, beschriftet mit „(Teil x/n)“; ein Klick wählt alle Teile und die Tabellenzeile.
- Q: Sollen LUN-Dateien gesperrt werden? → A: Ja, alle eingebundenen Dateien wie bisher die `.dhd`.
- Q: LUN-Datei nicht lesbar oder bereits gesperrt? → A: Öffnen abbrechen, Meldung mit Dateiname, bereits gesetzte Sperren freigeben. Schreibgeschützte, aber lesbare Dateien sind zulässig.
- Q: Viele Zeilen (bis 56)? → A: Vertikale Scrollleiste in der Datenträgeransicht; Partitionstabelle und Legende bleiben fest sichtbar.
- Q: Balkenbreiten? → A: Wie bisher relativ zum größten Datenträger, gemessen an der angezeigten Länge (inkl. „Nicht vorhanden“-Verlängerung).
- Q: Partitionstabelle? → A: Neue erste Spalte „Volume“ mit „Datenträger N Partition P“ (Startdatenträger) und direkt danach Spalte „Layout“ mit „Einfach“ oder „Übergreifend“ – wie die Windows-Datenträgerverwaltung.
- Q: Datenträger ohne Partitionen? → A: Vollständig als „Nicht zugeordnet“ (auswählbar).
- Q: Partitionen hinter dem Dateiende? → A: Der Bezug ist die Angabe der Partitionstabelle; der nicht vorhandene Bereich wird sichtbar gemacht: Der Balken wird verlängert und der fehlende Teil rot schraffiert als „Nicht vorhanden“ gezeichnet (ersetzt das Abschneiden aus Spec 010 FR-007); die Warnung „⚠“ bleibt.
- Q: Kürzere Datei als ihr Bereich laut Laufwerkstabelle? → A: Rest bis zum Start des nächsten Datenträgers immer als „Nicht vorhanden“.
- Q: Größere Datei als ihr Bereich (Überlappung)? → A: Ganz zeichnen, überlappenden Teil kennzeichnen, Hinweis; Partitionen werden nach der Laufwerkstabelle zugeordnet.
- Q: Eintrag in der Laufwerkstabelle, Datei fehlt? → A: Zeile „Datei fehlt“ mit ID/LUN und erwartetem Dateinamen, Balken vollständig „Nicht vorhanden“ bis zum Start des nächsten Datenträgers. Ist es der letzte Eintrag: Größe 0 (wie VICE), „Datei fehlt – Größe unbekannt“, kein Balken – außer Partitionen reichen hinein, dann „Nicht vorhanden“ bis zum Ende der letzten Partition.
- Q: Versionierte `test_data/drive56.dhd` ohne LUN-Dateien? → A: Ergibt gewollt 1 echte und 54 „Datei fehlt“-Zeilen.
- Q: Dateigröße kein Vielfaches von 512 Byte? → A: Einbinden mit Hinweis „kein Vielfaches von 512 Byte – von VICE ignoriert“; der angebrochene Block zählt mit.
- Q: Wo erscheinen Hinweise? → A: Als „⚠ Kurztext“ im Infobereich der Zeile, ausführlich im Tooltip des Infobereichs.
- Q: CMD-HD-Marker? → A: Nur auf Datenträger 0; LUN-Dateien werden nicht nach der Signatur durchsucht (die Testdateien enthalten keine).
- Q: „Nicht vorhanden“-Bereiche? → A: Rot schraffiert, auswählbar, mit Tooltip und Legendeneintrag; unter Partitionen wird der Partitionsteil gezeichnet und rot schraffiert überlagert – ein Klick darauf wählt die Partition.
- Q: Auswahl in der Tabelle bei verdecktem Block? → A: Die Datenträgeransicht scrollt zur Zeile des ersten Teils.
- Q: Öffnen-Dialog? → A: Weiterhin nur `.dhd`; die LUN-Dateien werden automatisch dazugeladen.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Alle LUN-Datenträger einer CMD-HD sehen (Priority: P1)

Als Benutzer möchte ich beim Öffnen einer `.dhd` automatisch alle zugehörigen LUN-Dateien als eigene Datenträger sehen, damit ich die gesamte CMD-HD so überblicke, wie VICE sie einbindet.

**Why this priority**: Ohne Erkennung und Darstellung der LUN-Dateien hat das Feature keinen Nutzen.

**Independent Test**: `test_data/drive56/drive56.dhd` öffnen und prüfen, dass 56 Zeilen erscheinen (Datenträger 0 = `drive56.dhd`, danach `drive56.s01` … `drive56.s67` in ID/LUN-Reihenfolge) und jede Zeile Nummer, ID/LUN, Dateiname und Größe zeigt.

**Acceptance Scenarios**:

1. **Given** neben einer `.dhd` liegen Dateien nach VICE-Namensschema, **When** die `.dhd` geöffnet wird, **Then** erscheint für jede gefundene Datei eine eigene Datenträgerzeile, die `.dhd` als Datenträger 0 ganz oben, die übrigen nach ID, dann LUN sortiert.
2. **Given** eine Zeile ist sichtbar, **When** ihr Infobereich betrachtet wird, **Then** zeigt er „Datenträger N“, „ID x · LUN y“, den Dateinamen ohne Pfad und die Größe.
3. **Given** Dateien wie `drive56.S01` (falsche Schreibweise zur `.dhd`), `drive56.s00`, `drive56.s70` oder `DRIVE56.s01` liegen im Ordner, **When** `drive56.dhd` geöffnet wird, **Then** werden sie nicht eingebunden.
4. **Given** eine `.DHD` mit großgeschriebener Endung, **When** sie geöffnet wird, **Then** werden die Dateien mit Endung `.S<ID><LUN>` eingebunden.
5. **Given** mehr Zeilen als in den sichtbaren Bereich passen, **When** der Benutzer scrollt, **Then** sind alle Zeilen erreichbar, während Partitionstabelle und Legende sichtbar bleiben.
6. **Given** keine LUN-Dateien und keine weiteren Einträge in der Laufwerkstabelle, **When** eine `.dhd` geöffnet wird, **Then** verhält sich die Anwendung wie bisher mit einer Zeile.
7. **Given** die Balken mehrerer Datenträger, **When** sie verglichen werden, **Then** ist ihre Breite proportional zu ihrer angezeigten Länge, bezogen auf den längsten Datenträger.
8. **Given** mehrere Datenträger sind sichtbar, **When** der CMD-HD-Marker betrachtet wird, **Then** erscheint er nur auf Datenträger 0.

---

### User Story 2 - Partitionen über alle Datenträger richtig zuordnen (Priority: P1)

Als Benutzer möchte ich jede Partition auf dem Datenträger sehen, auf dem sie laut CMD-Blockraum liegt – auch wenn sie über eine Datenträgergrenze reicht –, damit die Grafik der echten Belegung entspricht.

**Why this priority**: Die korrekte Zuordnung ist der fachliche Kern; ohne sie wäre die Mehrdatenträger-Ansicht irreführend.

**Independent Test**: Ein synthetisches Set aus `.dhd` und `.s01` erzeugen, dessen Partitionstabelle eine Partition über die Grenze enthält; prüfen, dass sie in beiden Zeilen als „(Teil 1/2)“ bzw. „(Teil 2/2)“ erscheint, die Tabelle „Datenträger 0 Partition 1“ / „Übergreifend“ zeigt und ein Klick beide Teile und die Tabellenzeile markiert.

**Acceptance Scenarios**:

1. **Given** die Laufwerkstabelle der `.dhd` nennt Startpositionen, **When** die Datenträger angeordnet werden, **Then** beginnt jeder eingetragene Datenträger an seiner Startposition laut Tabelle.
2. **Given** eine Datei steht nicht in der Laufwerkstabelle oder die `.dhd` hat keinen gültigen Konfigurationsblock, **When** angeordnet wird, **Then** wird sie lückenlos hinter dem bisherigen Ende angehängt und ihre Zeile zeigt „⚠ nicht in Laufwerkstabelle“.
3. **Given** eine Partition liegt vollständig auf einem Datenträger, **When** gezeichnet wird, **Then** erscheint sie nur in dessen Zeile, an ihrer Position relativ zum Datenträgeranfang.
4. **Given** eine Partition reicht über eine Datenträgergrenze, **When** gezeichnet wird, **Then** erscheint in jeder betroffenen Zeile ein Teilblock mit Zusatz „(Teil x/n)“; der Tooltip nennt Gesamtgröße und betroffene Datenträger.
5. **Given** ein Teilblock oder die Tabellenzeile einer übergreifenden Partition wird angeklickt, **When** die Auswahl aktualisiert wird, **Then** sind alle Teilblöcke und die Tabellenzeile hervorgehoben und sonst nichts.
6. **Given** eine Partition wird in der Tabelle ausgewählt und ihr erster Teil liegt außerhalb des sichtbaren Bereichs, **When** die Auswahl erfolgt, **Then** scrollt die Datenträgeransicht, sodass die Zeile des ersten Teils sichtbar ist.
7. **Given** die Partitionstabelle wird angezeigt, **When** ihre Spalten betrachtet werden, **Then** ist die erste Spalte „Volume“ mit „Datenträger N Partition P“ (N = Startdatenträger) und die zweite „Layout“ mit „Einfach“ bzw. „Übergreifend“.
8. **Given** ein Datenträger enthält keine Partition, **When** gezeichnet wird, **Then** besteht sein Balken vollständig aus einem auswählbaren „Nicht zugeordnet“-Block.

---

### User Story 3 - Fehlende und unstimmige Bereiche erkennen (Priority: P2)

Als Benutzer möchte ich sehen, wo laut Partitions- und Laufwerkstabelle Daten erwartet werden, die als Datei nicht vorhanden sind, und wo Dateien nicht zur Tabelle passen, damit ich unvollständige oder fehlerhafte Images erkenne.

**Why this priority**: Wichtig für die richtige Beurteilung, setzt aber die Darstellung aus Story 1 und 2 voraus.

**Independent Test**: `test_data/drive56.dhd` (ohne LUN-Dateien daneben) öffnen und prüfen, dass 54 „Datei fehlt“-Zeilen mit vollständig „Nicht vorhanden“ gezeichneten Balken erscheinen, die letzte (ID 6 · LUN 6) ohne Balken mit „Größe unbekannt“; `empty_x64sc_.dhd` öffnen und prüfen, dass Partition 3 bis zu ihrem Ende laut Tabelle reicht und der Teil hinter dem Dateiende rot schraffiert ist.

**Acceptance Scenarios**:

1. **Given** die Laufwerkstabelle nennt einen Datenträger, dessen Datei fehlt, **When** geöffnet wird, **Then** erscheint eine Zeile „Datei fehlt“ mit ID/LUN und erwartetem Dateinamen, deren Balken vollständig „Nicht vorhanden“ ist und bis zum Start des nächsten Datenträgers laut Tabelle reicht.
2. **Given** der fehlende Datenträger ist der letzte Eintrag der Laufwerkstabelle und keine Partition reicht hinein, **When** geöffnet wird, **Then** zeigt seine Zeile „Datei fehlt – Größe unbekannt“, Größe 0 und keinen Balken.
3. **Given** der fehlende letzte Datenträger enthält Teile von Partitionen, **When** geöffnet wird, **Then** reicht sein „Nicht vorhanden“-Balken bis zum Ende der letzten hineinreichenden Partition.
4. **Given** eine Datei ist kürzer als ihr Bereich laut Laufwerkstabelle, **When** gezeichnet wird, **Then** wird ihr Balken bis zum Start des nächsten Datenträgers verlängert und der Rest als „Nicht vorhanden“ gezeichnet.
5. **Given** eine Partition reicht beim letzten Datenträger über das Dateiende hinaus, **When** gezeichnet wird, **Then** wird der Balken bis zum Partitionsende verlängert, der Teil hinter dem Dateiende als Partitionsteil mit roter Schraffur überlagert und die Partition mit „⚠“ gekennzeichnet.
6. **Given** eine Datei ist größer als ihr Bereich laut Laufwerkstabelle, **When** gezeichnet wird, **Then** wird sie vollständig gezeichnet, der überlappende Teil gekennzeichnet und die Zeile zeigt „⚠ überlappt nächsten Datenträger“.
7. **Given** die Größe einer Datei ist kein Vielfaches von 512 Byte, **When** geöffnet wird, **Then** wird sie eingebunden, der angebrochene Block zählt mit und die Zeile zeigt „⚠ kein Vielfaches von 512 Byte – von VICE ignoriert“.
8. **Given** ein „Nicht vorhanden“-Bereich ohne Partition, **When** er angeklickt wird bzw. die Maus darauf verweilt, **Then** wird nur er ausgewählt (keine Tabellenzeile) bzw. ein Tooltip zeigt „Nicht vorhanden“, Startposition und Größe in Blöcken und benutzerfreundlicher Einheit.
9. **Given** ein rot überlagerter Partitionsteil, **When** er angeklickt wird bzw. die Maus darauf verweilt, **Then** wird die Partition ausgewählt bzw. der Tooltip nennt zusätzlich den fehlenden Bereich.
10. **Given** eine Zeile hat Hinweise, **When** die Maus auf ihrem Infobereich verweilt, **Then** zeigt ein Tooltip die ausführlichen Hinweistexte.
11. **Given** eine gültige Partitionstabelle, **When** die Legende angezeigt wird, **Then** enthält sie zusätzlich den Eintrag „Nicht vorhanden“.

---

### User Story 4 - Alle Dateien sicher sperren (Priority: P2)

Als Benutzer möchte ich, dass alle eingebundenen Dateien während der Bearbeitung gesperrt sind und bei Problemen gar nichts geöffnet wird, damit kein anderer Prozess (z. B. VICE) gleichzeitig darauf schreibt.

**Why this priority**: Schützt vor Datenverlust, ist aber unabhängig von der Darstellung testbar.

**Independent Test**: In einem synthetischen Set `.s02` durch einen anderen Prozess sperren, die `.dhd` öffnen und prüfen, dass eine Meldung `….s02` nennt, nichts geöffnet ist und keine der Dateien gesperrt bleibt.

**Acceptance Scenarios**:

1. **Given** alle Dateien sind lesbar und frei, **When** die `.dhd` geöffnet wird, **Then** sind die `.dhd` und alle eingebundenen LUN-Dateien gesperrt.
2. **Given** Dateien sind geöffnet, **When** die Datei geschlossen, eine andere geöffnet oder das Fenster geschlossen wird, **Then** werden alle Sperren freigegeben.
3. **Given** eine LUN-Datei ist bereits gesperrt oder nicht lesbar, **When** die `.dhd` geöffnet wird, **Then** erscheint eine Meldung mit dem Dateinamen, keine Datei wird angezeigt, alle in diesem Versuch gesetzten Sperren werden freigegeben und eine zuvor geöffnete Datei bleibt unverändert geöffnet.
4. **Given** eine LUN-Datei ist schreibgeschützt, aber lesbar, **When** die `.dhd` geöffnet wird, **Then** wird sie normal eingebunden und gesperrt.

---

### Edge Cases

- `drive56.s67` existiert, steht aber nicht in der Laufwerkstabelle von `drive56.dhd`: Sie wird hinter dem Ende des letzten eingetragenen Datenträgers angehängt und mit „⚠ nicht in Laufwerkstabelle“ gekennzeichnet.
- In der Folge fehlende Dateien ohne Tabelleneintrag hinterlassen keine Lücke; die nachfolgenden Dateien rücken auf.
- `.dhd` ohne CMD-HD-Signatur: keine Partitionstabelle, keine Laufwerkstabelle; LUN-Dateien werden trotzdem gefunden, lückenlos angeordnet und ganz grau bzw. wie bisher ohne Partitionsblöcke gezeichnet.
- Laufwerkstabelle mit Einträgen außerhalb ID 0–6 / LUN 0–7, doppelten Einträgen oder nicht aufsteigenden Startpositionen darf keinen Absturz verursachen; solche Einträge werden ignoriert bzw. die Anordnung bleibt ohne Überlappung der Zeilen nutzbar.
- Eine leere LUN-Datei (0 Byte) wird eingebunden; ohne Partitionen und ohne Tabellenbereich hat sie keinen Balken.
- Eine übergreifende Partition, die über drei oder mehr Datenträger reicht, ergibt entsprechend viele Teile („Teil x/n“).
- Eine Partition, die in eine „Datei fehlt“-Zeile reicht, wird dort als rot überlagerter Partitionsteil gezeichnet.
- 56 Datenträger mit Teilblöcken müssen ohne spürbare Verzögerung angezeigt und gescrollt werden.
- Mindestbreite, Überlappungsfreiheit und Beschriftungsabschneidung aus Spec 010 gelten je Zeile weiter.

## Requirements *(mandatory)*

### Functional Requirements

**Erkennung und Dateien**

- **FR-001**: Beim Öffnen einer `.dhd` MUST die Anwendung im selben Verzeichnis alle Dateien `<Basisname>.<S><ID><LUN>` suchen, wobei `<Basisname>` exakt dem Namen der `.dhd` ohne Endung entspricht, `<S>` als `s` geschrieben ist, wenn das erste Zeichen der `.dhd`-Endung `d` ist, und als `S` bei `D`, `<ID>` eine Ziffer 0–6 und `<LUN>` eine Ziffer 0–7 ist. Die Kombination ID 0 / LUN 0 (`.s00`) MUST ignoriert werden; die `.dhd` ist immer ID 0 / LUN 0.
- **FR-002**: Die `.dhd` und alle gefundenen LUN-Dateien MUST beim Öffnen gesperrt und beim Schließen der Datei, beim Öffnen einer anderen Datei und beim Schließen des Fensters freigegeben werden.
- **FR-003**: Kann eine gefundene LUN-Datei nicht gelesen oder nicht gesperrt werden, MUST das Öffnen abgebrochen, eine Meldung mit dem Dateinamen angezeigt und alle in diesem Versuch gesetzten Sperren freigegeben werden; der vorherige Zustand MUST erhalten bleiben. Schreibgeschützte, lesbare Dateien MUST eingebunden werden.
- **FR-004**: Der Öffnen-Dialog MUST weiterhin nur `.dhd`-Dateien anbieten; der Fenstertitel MUST weiterhin den Pfad der `.dhd` zeigen.

**Anordnung im CMD-Blockraum**

- **FR-005**: Die Anwendung MUST die Laufwerkstabelle aus dem Konfigurationsblock der `.dhd` lesen (bis 56 Einträge mit SCSI-ID/LUN und 24-Bit-Startposition in 512-Byte-Blöcken; Wert $FF = nicht vorhanden) und jedem eingetragenen Datenträger seine Startposition zuweisen.
- **FR-006**: Dateien ohne Eintrag in der Laufwerkstabelle – oder alle Dateien, wenn keine gültige Laufwerkstabelle vorliegt – MUST in ID/LUN-Reihenfolge lückenlos hinter dem Ende des bisher am weitesten reichenden Datenträgers angeordnet werden; fehlende Dateien hinterlassen keine Lücke. Die Zeile MUST den Hinweis „nicht in Laufwerkstabelle“ tragen (außer bei der `.dhd` selbst).
- **FR-007**: Nennt die Laufwerkstabelle einen Datenträger, dessen Datei fehlt, MUST eine Zeile „Datei fehlt“ mit ID/LUN und erwartetem Dateinamen erscheinen. Ihre Länge reicht bis zum Start des nächsten Datenträgers laut Tabelle; beim letzten Eintrag ist sie 0 (Text „Datei fehlt – Größe unbekannt“, kein Balken), außer Partitionen reichen hinein – dann bis zum Ende der letzten solchen Partition.
- **FR-008**: Ist eine Datei kürzer als ihr Bereich laut Laufwerkstabelle (Start bis Start des nächsten Datenträgers), MUST der Rest als „Nicht vorhanden“ angezeigt werden.
- **FR-009**: Ist eine Datei länger als ihr Bereich laut Laufwerkstabelle, MUST sie vollständig gezeichnet, der überlappende Teil gekennzeichnet und die Zeile mit dem Hinweis „überlappt nächsten Datenträger“ versehen werden; Partitionen werden dem Datenträger zugeordnet, in dessen Tabellenbereich ihr Block liegt.
- **FR-010**: Reicht eine Partition beim letzten Datenträger über dessen Ende hinaus, MUST dessen Balken bis zum Partitionsende verlängert und der Teil hinter dem Dateiende als „Nicht vorhanden“ überlagert werden; die Kennzeichnung „⚠“ der Partition (Spec 010 FR-007) MUST bleiben und MUST auch für jeden Partitionsteil mit „Nicht vorhanden“-Anteil an anderer Stelle gelten, das Abschneiden am Balkenrand entfällt. Die Kennzeichnung „Reicht über das Dateiende hinaus“ MUST sich auf das Ende des gesamten Blockraums beziehen.
- **FR-011**: Ist die Dateigröße kein Vielfaches von 512 Byte, MUST die Datei eingebunden, der angebrochene Block mitgezählt und der Hinweis „kein Vielfaches von 512 Byte – von VICE ignoriert“ angezeigt werden.

**Darstellung**

- **FR-012**: Jeder Datenträger MUST als eigene Zeile erscheinen, sortiert nach ID, dann LUN; die `.dhd` steht immer oben. „Datenträger N“ ist die laufende Zeilennummer ab 0.
- **FR-013**: Der Infobereich MUST „Datenträger N“, „ID x · LUN y“, den Dateinamen ohne Pfad, die Größe sowie je Hinweis „⚠ Kurztext“ zeigen; ein Tooltip des Infobereichs MUST die ausführlichen Hinweise zeigen. Die Zeilenhöhe MUST so bemessen sein, dass alle Zeilen lesbar sind.
- **FR-014**: Die Datenträgeransicht MUST vertikal scrollbar sein; Partitionstabelle und Legende MUST dabei sichtbar bleiben.
- **FR-015**: Die Balkenbreite MUST proportional zur angezeigten Länge (Datei bzw. Tabellenbereich inkl. „Nicht vorhanden“) relativ zum längsten Datenträger sein.
- **FR-016**: Partitionen MUST anhand ihrer Startposition und Größe im Blockraum den Datenträgern zugeordnet und relativ zum jeweiligen Datenträgeranfang gezeichnet werden. Reicht eine Partition über mehrere Datenträger, MUST in jeder betroffenen Zeile ein Teilblock mit Zusatz „(Teil x/n)“ erscheinen; der Tooltip MUST zusätzlich Gesamtgröße und betroffene Datenträger nennen.
- **FR-017**: Liegt eine gültige Partitionstabelle vor, MUST jeder Bereich eines Datenträgers ohne Partition als „Nicht zugeordnet“ erscheinen, auch wenn der Datenträger gar keine Partition enthält. Ohne gültige Partitionstabelle bleiben alle Balken grau wie bisher (Spec 010 FR-009).
- **FR-018**: „Nicht vorhanden“-Bereiche MUST rot schraffiert gezeichnet werden. Ohne Partition sind sie eigenständige, auswählbare Blöcke mit Tooltip (Bezeichnung, Startposition, Größe in Blöcken und benutzerfreundlicher Einheit). Unter einer Partition MUST der Partitionsteil gezeichnet und rot schraffiert überlagert werden; ein Klick wählt dann die Partition, der Tooltip nennt zusätzlich den fehlenden Bereich.
- **FR-019**: Die Legende MUST zusätzlich den Eintrag „Nicht vorhanden“ enthalten.
- **FR-020**: Der CMD-HD-Marker MUST nur auf Datenträger 0 erscheinen; LUN-Dateien MUST nicht nach der Signatur durchsucht werden.

**Auswahl und Tabelle**

- **FR-021**: Die Auswahl einer Partition (Block, Teilblock oder Tabellenzeile) MUST alle ihre Teilblöcke und ihre Tabellenzeile hervorheben; ansonsten gelten die Auswahlregeln aus Spec 010 (Einfachauswahl, Esc, Aufheben beim Schließen/Ersetzen) über alle Datenträger hinweg.
- **FR-022**: Wird eine Partition in der Tabelle ausgewählt, MUST die Datenträgeransicht so scrollen, dass die Zeile ihres ersten Teils sichtbar ist.
- **FR-023**: Die Partitionstabelle MUST als erste Spalte „Volume“ mit „Datenträger N Partition P“ (N = Datenträger, auf dem die Partition beginnt; P = Partitionsnummer) und als zweite Spalte „Layout“ mit „Einfach“ (ein Datenträger) oder „Übergreifend“ (mehrere Datenträger) zeigen; die bisherigen Spalten folgen unverändert.
- **FR-024**: Darstellung und Auswahl MUST keine der Dateien verändern.
- **FR-025**: Fehlerhafte Laufwerks- oder Partitionstabellen MUST ohne Absturz behandelt werden.

### Key Entities *(include if feature involves data)*

- **LUN-Datei**: Eine gefundene Image-Datei mit SCSI-ID, LUN, Pfad und Größe; die `.dhd` ist ID 0 / LUN 0.
- **Laufwerkstabelleneintrag**: SCSI-ID, LUN und Startposition (in Blöcken) eines Datenträgers im CMD-Blockraum, gelesen aus dem Konfigurationsblock.
- **Datenträger**: Eine Zeile der Ansicht: Nummer, ID/LUN, Dateiname, Dateigröße (oder „Datei fehlt“), Startposition im Blockraum, angezeigte Länge, Hinweise.
- **Partitionsteil**: Der Teil einer Partition auf einem Datenträger: lokaler Start, Größe, Teilnummer x von n, Bezug zur Partitions-ID, ggf. „Nicht vorhanden“-Überlagerung.
- **Nicht vorhandener Bereich**: Bereich, der laut Tabellen existiert, aber in keiner Datei liegt.
- **Hinweis**: Kurztext und ausführlicher Text zu einem Datenträger (nicht in Laufwerkstabelle, Datei fehlt, überlappt, kein Vielfaches von 512 Byte).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Beim Öffnen von `test_data/drive56/drive56.dhd` erscheinen in 100 % der Prüfungen genau 56 Zeilen in ID/LUN-Reihenfolge; genau eine (ID 6 · LUN 7) trägt „nicht in Laufwerkstabelle“.
- **SC-002**: Beim Öffnen von `test_data/drive56.dhd` ohne LUN-Dateien erscheinen genau 55 Zeilen, davon 54 „Datei fehlt“.
- **SC-003**: Für synthetische Sets liegt jede Partition bzw. jeder Partitionsteil in 100 % der Prüfungen auf dem Datenträger und an der lokalen Position, die sich aus Laufwerkstabelle bzw. lückenloser Anordnung ergibt.
- **SC-004**: Die Auswahl einer übergreifenden Partition markiert in 100 % der Prüfungen genau alle ihre Teile und genau eine Tabellenzeile.
- **SC-005**: Nach einem abgebrochenen Öffnen ist in 100 % der Prüfungen keine der beteiligten Dateien mehr gesperrt und die vorher geöffnete Datei unverändert geöffnet.
- **SC-006**: Das Öffnen der 56 Dateien von `drive56` dauert höchstens 2 Sekunden bis zur vollständigen Anzeige, und Scrollen bleibt flüssig.
- **SC-007**: Bei `empty_x64sc_.dhd` reicht der Block von Partition 3 in 100 % der Prüfungen bis zu ihrem Ende laut Tabelle, und der Teil hinter dem Dateiende ist rot schraffiert.
- **SC-008**: Ein Benutzer findet zu jeder Partition innerhalb von 5 Sekunden ihren Datenträger (über die Spalte „Volume“ oder durch Auswahl mit automatischem Scrollen).

## Assumptions

- Die Startpositionen der Laufwerkstabelle und die Partitionsstarts beziehen sich auf denselben CMD-Blockraum in 512-Byte-Blöcken (bestätigt mit `drive56.dhd`: Starts entsprechen den aufsummierten Dateigrößen).
- VICE-Verhalten laut Quellcode (`cmdhd.c`, `scsi.c`): jede Datei ein eigenes SCSI-Gerät ab LBA 0, ID 0–6 / LUN 0–7, keine `.s00`, exakte Schreibweise, fehlende Geräte melden Kapazität 0. Die Anwendung bildet die Zuordnung des CMD-DOS über die Laufwerkstabelle nach.
- Der „Bereich“ eines Datenträgers laut Tabelle reicht von seinem Start bis zum nächstgrößeren Start eines anderen Eintrags; der letzte Eintrag hat kein Tabellenende.
- Die Kurztexte lauten „nicht in Laufwerkstabelle“, „Datei fehlt“, „überlappt nächsten Datenträger“ und „kein Vielfaches von 512 Byte – von VICE ignoriert“; die genaue Formulierung der Tooltip-Langtexte legt der Plan fest.
- Die Testdaten `test_data/drive56/` (ca. 1,6 GB) bleiben unversioniert; automatische Tests erzeugen kleine synthetische Sets und überspringen Tests mit `test_data/drive56/`, wenn der Ordner fehlt.
- Die Spalte „Layout“ steht direkt nach „Volume“.

## Out of Scope

- Schreiben, Anlegen, Vergrößern oder Löschen von LUN-Dateien oder Partitionen
- Änderung der Laufwerkstabelle
- Umschaltbare Anordnungs- oder Sortieroptionen der Ansicht (spätere Erweiterung)
- Öffnen einer LUN-Datei direkt über den Dialog
- Unterstützung von `Drive#FixedSize`-Semantik (Nullen hinter dem Dateiende)
- Analyse der Dateisysteme innerhalb der Partitionen
