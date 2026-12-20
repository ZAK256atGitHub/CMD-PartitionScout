# Feature Specification: Grafische Darstellung geöffneter DHD-Dateien als virtuelle Datenträger

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-09

**Status**: Implemented

**Input**: User description: "Geöffnete DHD-Dateien sollen optisch an der Windows-Datenträgerverwaltung als Datenträgerobjekte dargestellt werden. Ohne offene Datei bleibt der Bereich leer. Jeder Datenträger zeigt Nummer und tatsächliche Dateigröße, besitzt einen rechten grafischen Platzhalter über die gesamte Breite und passt seine Breite proportional zur größten dargestellten Datei an. Mehrere Datenträger sollen zukünftig unterstützt werden; in diesem Feature wird nur die aktuell geöffnete Datei angezeigt. Keine Partitionen, Volumes, Dateisysteme oder Inhaltsinformationen."

## Abgelöst oder geändert durch

Spätere Specs haben einzelne Anforderungen dieser Spec abgelöst oder geändert. Der ursprüngliche Text unten bleibt unverändert stehen; es gilt die hier genannte neue Anforderung. Abgleich mit Code und Tests: `docs/SPEC_ABDECKUNG.md` (Stand 17.12.2026).

| Anforderung | Ursprünglich (kurz) | Abgelöst oder geändert durch | Was jetzt gilt |
|---|---|---|---|
| FR-003 | genau ein Datenträger je geöffneter Datei | [Spec 012](../012-cmd-hd-scsi-luns/spec.md) FR-001, FR-012 | Jede LUN-Datei des Satzes und jeder in der Laufwerkstabelle genannte, aber fehlende Datenträger erscheint als eigene Zeile. Eine einzelne DHD-Datei ohne LUN-Dateien ergibt weiter genau einen Datenträger. |
| FR-004 | ein Datenträger entspricht genau einer DHD-Datei | [Spec 012](../012-cmd-hd-scsi-luns/spec.md) FR-007, FR-012 | Ein Datenträger entspricht der DHD-Datei, einer LUN-Datei oder einem fehlenden Datenträger („Datei fehlt“). |
| FR-009 | Platzhalter ohne Partitionen | [Spec 010](../010-partitionen-grafikansicht/spec.md) FR-001 | Der Balken zeigt die Partitionen als Blöcke. |
| FR-017 | kein Inhalt der Datei wird verwendet | [Spec 006](../006-cmd-hd-signatur/spec.md) FR-001, FR-011; [Spec 010](../010-partitionen-grafikansicht/spec.md) FR-001 | Signatur, Partitionstabelle und Laufwerkstabelle aus dem Inhalt bestimmen die Darstellung. |
| SC-002 | genau ein Objekt „Datenträger 0“ | [Spec 012](../012-cmd-hd-scsi-luns/spec.md) FR-012 | Gilt weiter für eine einzelne DHD-Datei; bei LUN-Dateien kommen weitere Zeilen hinzu (siehe FR-003). |
| SC-007 | keine Partitionen usw. in der Darstellung | [Spec 010](../010-partitionen-grafikansicht/spec.md) FR-001 | Wie FR-009. |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Geöffnete DHD-Datei als Datenträger sehen (Priority: P1)

Als Benutzer möchte ich eine geöffnete DHD-Datei als Datenträgerobjekt sehen, damit ich den virtuellen Datenträger visuell erkennen kann.

**Why this priority**: Die sichtbare Datenträgerdarstellung ist der zentrale Zweck des Features.

**Independent Test**: Keine Datei geöffnet starten und prüfen, dass der Darstellungsbereich leer ist. Dann eine DHD-Datei öffnen und prüfen, ob genau ein Objekt „Datenträger 0“ mit tatsächlicher Dateigröße und grafischem Platzhalter erscheint.

**Acceptance Scenarios**:

1. **Given** keine DHD-Datei ist geöffnet, **When** das Hauptfenster angezeigt wird, **Then** enthält der Datenträgerdarstellungsbereich kein Datenträgerobjekt.
2. **Given** eine DHD-Datei wird erfolgreich geöffnet, **When** die Darstellung aktualisiert wird, **Then** erscheint genau ein Datenträgerobjekt.
3. **Given** ein Datenträgerobjekt ist sichtbar, **When** der Benutzer die Bezeichnung betrachtet, **Then** lautet sie für das erste Objekt „Datenträger 0“.
4. **Given** ein Datenträgerobjekt ist sichtbar, **When** der Benutzer die angezeigte Größe betrachtet, **Then** entspricht sie der tatsächlichen Dateigröße in einer benutzerfreundlichen Einheit.
5. **Given** ein Datenträgerobjekt ist sichtbar, **When** der Benutzer den rechten Bereich betrachtet, **Then** enthält er genau einen grafischen Platzhalter über die gesamte Breite.

---

### User Story 2 - Proportionale Datenträgerbreite (Priority: P1)

Als Benutzer möchte ich eine Datenträgerdarstellung sehen, deren Breite proportional zur Dateigröße ist, damit größere Dateien visuell stärker hervortreten.

**Why this priority**: Die proportionale Größenanpassung ist ein ausdrücklich gefordertes und überprüfbares Darstellungsverhalten.

**Independent Test**: Einen Datenträger öffnen und die Breite des Platzhalterbereichs in Relation zur verfügbaren Darstellungsbreite prüfen; dann das Hauptfenster vergrößern beziehungsweise verkleinern und die proportionalen Werte erneut prüfen.

**Acceptance Scenarios**:

1. **Given** ein oder mehrere Datenträger werden dargestellt, **When** die Dateigrößen verglichen werden, **Then** bestimmt die größte Datei 100 Prozent der verfügbaren Grafikbreite.
2. **Given** ein Datenträger ist der größte dargestellte Datenträger, **When** die Anzeige auf die verfügbare Breite skaliert, **Then** verwendet sein Platzhalterbereich die volle verfügbare Breite.
3. **Given** das Hauptfenster wird in der Größe verändert, **When** die Darstellung neu berechnet wird, **Then** bleibt die relative Breite proportional zur größten dargestellten Datei erhalten.
4. **Given** eine DHD-Datei wird geschlossen oder eine weitere Datei ersetzt den aktuellen Datenträger, **When** die Darstellung aktualisiert wird, **Then** werden Objekte und Proportionen unmittelbar angepasst.

---

### User Story 3 - Erweiterbare Mehrfachdarstellung (Priority: P2)

Als Benutzer möchte ich, dass die Darstellungsstruktur für mehrere Datenträger vorbereitet ist, damit spätere Features weitere geöffnete DHD-Dateien untereinander anzeigen können.

**Why this priority**: Eine erweiterbare Struktur reduziert den Aufwand für künftige Mehrfachunterstützung und verhindert eine UI-Implementierung, die mehrere Datenträger nicht aufnehmen kann.

**Independent Test**: Die Darstellungsstruktur mit einer Datenträgerliste modellieren und prüfen, dass sie mehrere Einträge aufnehmen kann, während in dieser Version nur die aktuell geöffnete Datei sichtbar ist.

**Acceptance Scenarios**:

1. **Given** die Darstellung besitzt eine Datenträgerliste, **When** später mehrere Datenträgerobjekte hinzugefügt werden, **Then** können sie untereinander angeordnet werden.
2. **Given** ein Datenträgerobjekt wird aus der Liste entfernt, **When** die Liste aktualisiert wird, **Then** verschwindet genau dieses Objekt.
3. **Given** dieses Feature läuft, **When** eine DHD-Datei geöffnet wird, **Then** wird weiterhin höchstens die aktuell geöffnete Datei dargestellt.

---

### Edge Cases

- Bei einer Dateigröße von null darf keine negative oder unbestimmte Breite entstehen.
- Wenn die verfügbare Darstellungsbreite sehr klein wird, muss die Benutzeroberfläche bedienbar bleiben und darf keine grafische Überlappung erzeugen.
- Beim Schließen der Datei muss der Datenträger sofort aus der Darstellung entfernt werden.
- Die Platzhalterfläche darf keine abgeleiteten Partitionen oder Statusinformationen enthalten.
- Die Darstellung darf bei Dateigrößenänderungen außerhalb der Anwendung nicht auf veraltete Daten vertrauen und muss bei einem erneuten Öffnen die aktuelle Dateigröße verwenden.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Die Anwendung MUST einen Darstellungsbereich für geöffnete DHD-Dateien im Hauptfenster bereitstellen.
- **FR-002**: Bei keiner geöffneten DHD-Datei MUST der Darstellungsbereich keine Datenträgerobjekte enthalten.
- **FR-003**: Nach erfolgreichem Öffnen einer DHD-Datei MUST genau ein Datenträgerobjekt dargestellt werden, sofern diese Feature-Ausgabe nur die aktuell geöffnete Datei berücksichtigt.
- **FR-004**: Jedes dargestellte Datenträgerobjekt MUST genau einer geöffneten DHD-Datei entsprechen.
- **FR-005**: Das erste Datenträgerobjekt MUST die Bezeichnung „Datenträger 0“ tragen.
- **FR-006**: Das Informationsfeld jedes Datenträgers MUST die tatsächliche Dateigröße der entsprechenden DHD-Datei anzeigen.
- **FR-007**: Die Dateigröße MUST benutzerfreundlich in Byte, KB, MB, GB oder TB dargestellt werden.
- **FR-008**: Rechts vom Informationsbereich MUST genau ein grafischer Platzhalterbereich über die gesamte Breite des Datenträgerobjekts angezeigt werden.
- **FR-009**: Der Platzhalterbereich MUST keine Partitionen, Volumes, Dateisysteme, Laufwerksbuchstaben, Statusinformationen oder Aktionen enthalten.
- **FR-010**: Die Platzhalterbreite MUST proportional zur Dateigröße berechnet werden.
- **FR-011**: Der größte dargestellte Datenträger MUST die 100-Prozent-Basis der verfügbaren Platzhalterbreite bestimmen.
- **FR-012**: Kleinere Datenträger MUST proportional zur größten Dateigröße skaliert werden.
- **FR-013**: Die Darstellung MUST bei Fenstergrößenänderungen automatisch neu skaliert werden.
- **FR-014**: Beim Öffnen, Schließen oder Ersetzen einer DHD-Datei MUST die Datenträgerliste und die Proportionen aktualisiert werden.
- **FR-015**: Die Darstellung MUST eine erweiterbare Sammlung für mehrere Datenträgerobjekte bereitstellen.
- **FR-016**: Mehrere zukünftige Datenträgerobjekte MUST untereinander angeordnet werden können.
- **FR-017**: Die Darstellung MUST keine Informationen aus dem Inhalt der DHD-Datei verwenden.

### Key Entities *(include if feature involves data)*

- **Datenträgerobjekt**: Repräsentiert eine geöffnete DHD-Datei; enthält Nummer, tatsächliche Dateigröße und einen grafischen Platzhalter.
- **Datenträgerdarstellung**: Sammlung darstellbarer Datenträgerobjekte, skalierbar gemäß verfügbarer Breite und größter Dateigröße.
- **Grafischer Platzhalter**: Ein reiner dekorativer Bereich pro Datenträger ohne Partitionen, Volumes oder Statusinformationen.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Bei 100 % der Starts ohne geöffnete DHD-Datei enthält der Darstellungsbereich keine Datenträgerobjekte.
- **SC-002**: Nach dem erfolgreichen Öffnen einer DHD-Datei erscheint in 100 % der Prüfungen genau ein Datenträgerobjekt mit der Bezeichnung „Datenträger 0“.
- **SC-003**: Die angezeigte Größe entspricht in 100 % der Prüfungen der tatsächlichen DHD-Dateigröße in einer benutzerfreundlichen Einheit.
- **SC-004**: Der Platzhalterbereich ist in 100 % der Datenträgerdarstellungen genau einmal vorhanden und nimmt die berechnete Breite ein.
- **SC-005**: Bei mindestens zwei unterschiedlichen Fensterbreiten bleibt die relative Proportionalität der Platzhalter erhalten.
- **SC-006**: Nach dem Schließen einer DHD-Datei verschwindet in 100 % der Prüfungen das Datenträgerobjekt vollständig.
- **SC-007**: In 100 % der Darstellungsprüfungen werden keine Partitionen, Volumes, Dateisysteme oder Laufwerksbuchstaben angezeigt.

## Assumptions

- Dieses Feature zeigt ausschließlich die aktuell geöffnete DHD-Datei, obwohl die zugrunde liegende Darstellung für mehrere Objekte vorbereitet wird.
- Die Datenträgernummer beginnt bei 0 und wird fortlaufend vergeben, sobald mehrere Objekte unterstützt werden.
- Die Dateigröße wird aus Dateisystemmetadaten bestimmt und nicht aus dem DHD-Dateiinhalt gelesen.
- Die grafische Platzhalterfläche ist visuell neutral und enthält keine Textlabels außer der vorgeschriebenen Datenträgerinformation.
- Das Layout orientiert sich an der Windows-Datenträgerverwaltung, darf aber der nativen Qt-Umgebung angepasst sein.

## Out of Scope

- Partitionen
- Volumes
- Dateisysteme
- Laufwerksbuchstaben
- Datenträgertypen
- Statusinformationen
- Rechtsklick-Menüs
- Aktionen oder Bearbeitungsfunktionen
- Initialisierung oder Datenträgerverwaltung
- Mehrere gleichzeitig sichtbare Datenträger in dieser Feature-Ausgabe
- Informationen aus dem Inhalt der DHD-Datei
