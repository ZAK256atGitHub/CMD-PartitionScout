# Research: Gekürzt eingetragene Laufwerke (015)

## R1 – Ersatz von „Überlappt“

**Decision**: `OVERLAP_KIND`, `OVERLAP_LABEL`, `OVERLAP_COLOR` und `DiskSegment.is_overlap` entfallen; an ihre Stelle treten `UNUSED_KIND = "unused"`, `UNUSED_LABEL = "Nicht genutzt"`, `UNUSED_COLOR = "#c4c4c4"`, `UNUSED_HATCH_COLOR = "#7a7a7a"` und `is_unused`. Die Zone in `build_disk_segments.add_gap` bleibt dieselbe (`[Bereich, Dateiende)`).

**Rationale**: Gleiche Zone, nur andere Bedeutung; ein Umbenennen statt Parallelbetrieb vermeidet totes „Überlappt“ (FR-003).

**Alternatives considered**: `OVERLAP_KIND` behalten und nur Texte ändern – verworfen, weil Name und Bedeutung auseinanderliefen.

## R2 – Aussehen

**Decision**: Füllfarbe `UNUSED_COLOR`, darüber `Qt.DiagCrossPattern` in `UNUSED_HATCH_COLOR` (Clarification). Partitionsteile im ungenutzten Bereich werden mit derselben Kreuzschraffur überlagert. Legende: „Nicht genutzt“ zwischen „Nicht gespeichert“ und „Nicht vorhanden“, Schraffur über `LEGEND_HATCHES`.

**Rationale**: „Nicht zugeordnet“ (BDiag) und „Nicht gespeichert“ (FDiag) sind einfach schraffiert; die Kreuzschraffur ist auch bei schmalen Blöcken unterscheidbar und trägt keine Warnfarbe.

## R3 – Neutraler Hinweis

**Decision**: `DiskNote` bekommt `warning: bool = True`. `build_disk_layouts` erzeugt statt `OVERLAPS_NEXT` den Hinweis `SHORTENED = "shortened"` mit `short = "gekürzt eingetragen (N Blöcke ungenutzt)"`, `warning = False` und dem Detail „Die Laufwerkstabelle trägt N Blöcke weniger ein, als die Datei enthält; dieser Rest ist für HD-DOS nicht erreichbar.“ `disk_view` zeigt Warnungen wie bisher („⚠ “, rot `#b00000`), neutrale Hinweise ohne Präfix in `#707070`. Der Tooltip des Informationsfelds listet weiterhin alle Details.

**Rationale**: Kleinster Eingriff; andere Hinweise und ihr Aussehen bleiben unverändert (FR-004).

## R4 – Partitionen im ungenutzten Bereich

**Decision**: Nur beim letzten Datenträger möglich (`split_partitions` begrenzt andere auf `owned_end_block`). In `build_disk_segments` wird für einen Partitionsteil `unused_from = max(start, area)` gesetzt, wenn `area is not None`, `not layout.missing` und `unused_from < min(end, file_end)`. Neues Feld `DiskSegment.unused_from_blocks`, Eigenschaft `unused_blocks` (bis `min(Ende, unstored_from, missing_from)`). `truncated` wird zusätzlich wahr, wenn `unused_blocks > 0`. Tooltip: Zeile „Nicht genutzt ab Block … (N Blöcke, Größe)“ und „⚠ Liegt hinter dem Ende laut Laufwerkstabelle“ (statt bzw. zusätzlich zu „⚠ Reicht über das Dateiende hinaus“, je nach Fall). Rote/graue Überlagerungen hinter dem Dateiende bleiben (FR-006); die Zonen schließen sich aus, da „Nicht gespeichert“ nur bei Datei < Bereich auftritt.

**Rationale**: Gleiches Muster wie `unstored_from_blocks` (Spec 013); die Zuordnung der Partitionen bleibt unverändert (FR-009).

## R5 – Stauchung

**Decision**: `compress_unstored` behandelt `is_unstored or is_unused` gemeinsam (neue Hilfseigenschaft `is_compressible`); Faktor und 25-%-Regel unverändert. `segment_label_lines` zeigt „≈ Nicht genutzt“, der Tooltip „verkürzt dargestellt“.

**Rationale**: FR-007; ein Name bleibt erhalten, damit Aufrufer unverändert bleiben.

## R6 – 1-Block-Fall

**Decision**: Eine um 1 Block zu lange Datei erzeugt einen 1-Block-Abschnitt „Nicht genutzt“ und den Hinweis „gekürzt eingetragen (1 Blöcke ungenutzt)“ → Text grammatisch: „1 Block ungenutzt“ bei N = 1, sonst „N Blöcke ungenutzt“. Die 1-Block-Toleranz hinter einer *kürzeren* Datei (013 FR-015) bleibt.

**Rationale**: FR-001 verlangt die Regel ab 1 Block; nur der umgekehrte Fall ist toleriert.
