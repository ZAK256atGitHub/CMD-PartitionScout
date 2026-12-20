# Research: Ende der Laufwerkstabelle und „Nicht gespeichert“-Bereiche

## R1 – Endmarke der Laufwerkstabelle

**Decision**: `read_drive_map` liest die Slots 0–55 und hört beim ersten ID-Byte `$FF` auf. Die 24-Bit-Startadresse dieses Slots (+$38/+$70/+$A8) ist das Tabellenende. Geräte stehen nur in den Slots 0–54; Slot 55 wird nie als Gerät gelesen. Ohne `$FF` in den Slots 0–55 gilt das Ende als unbekannt, und das Ergebnis meldet „keine Endmarke“.

**Rationale**: Forum-Speicherkarte Kap. 5: höchstens 55 Geräte, `$0537` muss `$FF` sein; die Startadresse des Folgeeintrags ist das Ende des vorigen Geräts. Geprüft an den Testdaten: `drive56.dhd` hat in Slot 55 das `$FF` mit Start 3160064 (= Ende von ID 6 LUN 6, Summe der Dateigrößen bis `.s66`). `empty_x64sc_.dhd` hat in Slot 1 das `$FF` mit 8388607, in Slot 2 nochmals `$FF` mit 16777215. Ein bloßes Überspringen von `$FF`-Slots (Verhalten aus 012) würde diesen zweiten Wert ignorieren, liefert aber kein Ende.

**Alternatives considered**: Alle 56 Slots lesen und `$FF` überspringen (012): kein Tabellenende, verworfen. Slot 55 immer als Ende nehmen: vom Benutzer verworfen (Entscheidung „Ende unbekannt + Hinweis“).

## R2 – Unbrauchbares Tabellenende

**Decision**: Liegt das Tabellenende nicht hinter dem höchsten Start eines gültigen Eintrags (bzw. ist es 0, wenn es keine Einträge gibt), wird es verworfen und wie ein unbekanntes Ende behandelt, ohne Hinweis.

**Rationale**: Die synthetischen Fixtures aus 012 füllen die Slots mit `$FF` und Start 0; ihr „Ende“ 0 ist bedeutungslos. So bleiben die bestehenden Tests gültig und ein Absturz durch negative Bereiche ist ausgeschlossen (FR-018).

**Alternatives considered**: Eigener Hinweis „Tabellenende ungültig“: in der Session nicht verlangt, würde die 012-Fixtures überall mit Hinweisen versehen.

## R3 – Bereich des letzten Eintrags und offenes Ende

**Decision**: Das Ende des eigenen Bereichs eines Datenträgers ist der nächste größere Start eines anderen Datenträgers; bei bekanntem Tabellenende ist es zusätzlich höchstens das Tabellenende, sofern dieses hinter dem eigenen Start liegt. Dateien ohne Eintrag werden ab `max(Tabellenende, bisheriges Ende)` angehängt. Ein neues Merkmal `is_last` kennzeichnet den Datenträger mit dem höchsten Start; nur er nimmt Partitionen auf, die über sein Bereichsende hinausreichen (Verlängerung, rot = „Nicht vorhanden“).

**Rationale**: Damit bekommt der letzte eingetragene Datenträger seinen Bereich bis zum Tabellenende (FR-003/004), angehängte Dateien beginnen frühestens am Ende (FR-005), und Partitionen jenseits des letzten Datenträgers gehen nicht verloren (FR-006). Ohne Tabellenende verhält sich alles wie in 012.

## R4 – Drei Zonen hinter dem Dateiende

**Decision**: `build_disk_segments` teilt die lokale Achse eines Datenträgers in Zonen ein:
1. `[0, min(Datei, Bereich))` → „Nicht zugeordnet“ bzw. Partition
2. `[Bereich, Datei)` → „Überlappt“ (Datei länger als ihr Bereich)
3. `[Datei, Bereich)` bei vorhandener Datei → **„Nicht gespeichert“** (neue Art `unstored`)
4. Rest bis zur angezeigten Länge → „Nicht vorhanden“ (fehlende Datei oder jenseits des Bereichs)

Partitionsteile bekommen zwei Überlagerungen: grau ab `unstored_from_blocks` und rot ab `missing_from_blocks`.

**Rationale**: Eine einzige Zonenfunktion ersetzt die bisherige Zweiteilung (frei/fehlend) und deckt FR-007/008/010 ab, ohne Sonderfälle je Datenträger.

## R5 – Toleranz für eine 1-Block-Lücke

**Decision**: `build_disk_layouts` setzt `gap_tolerated = True`, wenn eine vorhandene Datei genau 1 Block kürzer ist als ihr Bereich und keine Partition diesen einen Block berührt. Dann gilt der Bereich für die Darstellung als genau so lang wie die Datei: die angezeigte Länge ist die Dateilänge (beim letzten Datenträger zuzüglich hineinreichender Partitionen), es gibt keinen Abschnitt und keinen Hinweis.

**Rationale**: ADD DRIVE schreibt `nb = sb + cb + 1` (Forum Kap. 5.2). Weil die Partitionsprüfung im Layout stattfindet, wird eine Partition im Lückenblock normal gezeichnet (FR-015). Überlappung um 1 Block bleibt erkennbar (FR-016).

## R6 – Verkürzung „Nicht gespeichert“

**Decision**: Nach dem Aufbau der Abschnitte einer Zeile: N = Summe der Blöcke aller `unstored`-Abschnitte, R = Summe aller übrigen Abschnitte. Ist R > 0 und N > R/3 (also N/(N+R) > 25 %), bekommt jeder `unstored`-Abschnitt das Anzeigegewicht `size · (R/3)/N` und das Merkmal `compressed`. `layout_segments` verteilt die Pixel nach dem Anzeigegewicht statt nach `size_blocks`. Die Länge der Zeile für den Vergleich zwischen den Zeilen ist die Summe der Gewichte, gerundet auf ganze Blöcke. Die Beschriftung lautet „≈ Nicht gespeichert“, der Tooltip nennt die echte Größe und „verkürzt dargestellt“.

**Rationale**: Exakt 25 % nach der Verkürzung (FR-012), alles andere bleibt linear (FR-013), und die Zeilenbreiten beziehen sich auf die verkürzte Länge (FR-014). Blockwerte in Tooltips und Positionen bleiben echt. Bei `empty_x64sc_.dhd`: R = 67408, N = 8321199 → Gewicht 22469,3, Zeilenlänge ≈ 89877 Blöcke.

**Alternatives considered**: Verkürzen einzeln je Abschnitt: verworfen, weil in einer Zeile mehrere Abschnitte entstehen können (Partition mitten im Bereich). Logarithmische Achse: vom Benutzer verworfen.

## R7 – Zeilenlänge ohne Partitionstabelle

**Decision**: `main_window` baut die Abschnitte immer auf, auch ohne gültige Partitionstabelle (dann ohne Partitionen). Daraus berechnet es die verkürzte Zeilenlänge. An die Ansicht gibt es die Abschnitte aber nur bei gültiger Tabelle weiter.

**Rationale**: Ohne Tabelle bleibt der Balken grau (Spec 010 FR-009), die Länge verkürzt sich trotzdem (Edge Case der Spec).

## R8 – Darstellung

**Decision**: „Nicht gespeichert“: Hintergrund `#d9d9d9`, Schraffur `#6e6e6e` mit `FDiagPattern` (entgegengesetzt zu „Nicht zugeordnet“, das `BDiagPattern` in `#9a9a9a` auf `#f4f4f4` nutzt). Die Legende erhält den Eintrag „Nicht gespeichert“ nach „Nicht zugeordnet“ und vor „Nicht vorhanden“. Die Legende wählt ihre Schraffur über eine Zuordnung Bezeichnung → Schraffurart statt über einen Farbvergleich.

**Rationale**: Beide sind grau, aber durch die Schraffurrichtung und die Helligkeit klar zu unterscheiden (SC-005).
