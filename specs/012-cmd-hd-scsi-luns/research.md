# Research: CMD-HD-Images mit weiteren SCSI-LUN-Dateien

## R1 – Wie bindet VICE die LUN-Dateien ein?

- **Decision**: Namensregel exakt wie `cmdhd_attach_image()` in VICE `src/drive/iec/cmdhd.c`: Basisname + Endung, deren erstes Zeichen `s` bzw. `S` ist (gleiche Schreibweise wie das `d`/`D` der `.dhd`), gefolgt von ID 0–6 und LUN 0–7; ID 0 LUN 0 wird nicht gesucht (die `.dhd` selbst). Fehlende Dateien werden übersprungen.
- **Rationale**: Der Benutzer wünscht VICE-Verhalten. VICE: `for (i = 0; i < 7; i++) for (j = (i == 0); j < 8; j++)`, `basename[i - 3] = (basename[i - 3] & ~31) | 'S'`; `fopen` ist auf Linux case-sensitiv.
- **Alternatives considered**: Vergleich ohne Groß-/Kleinschreibung (verworfen, Benutzerentscheidung „genau wie VICE“).
- **Abweichung**: VICE ignoriert Dateien, deren Größe kein Vielfaches von 512 ist, sowie schreibgeschützte Dateien (`fopen "rb+"`). Die Anwendung bindet beide ein (Hinweis bzw. normal), weil der Benutzer das so entschieden hat; gesperrt wird nur lesend.

## R2 – Woher kommen die Startpositionen?

- **Decision**: Aus der Laufwerkstabelle im Konfigurationsblock (X·512 + $500): 56 Slots, Byte d = ID (Bits 7–4) / LUN (Bits 3–0), $FF = leer; Start = Byte(d+$38)<<16 | Byte(d+$70)<<8 | Byte(d+$A8). Nicht eingetragene Dateien lückenlos ans Ende.
- **Rationale**: VICE selbst verkettet nicht; jede Datei ist ein eigenes SCSI-Gerät ab LBA 0 (`scsi_image_read`: `context->file[(target << 3) | lun]`). Die Zuordnung des globalen Blockraums macht das CMD-DOS über diese Tabelle. Bei `drive56.dhd` entsprechen die Starts den aufsummierten Dateigrößen; ID 6 LUN 7 fehlt in der Tabelle (55 Einträge).
- **Alternatives considered**: Nur lückenlos verketten (anfangs gewählt, nach Recherche durch Benutzer ersetzt).

## R3 – Verhalten hinter dem Dateiende / fehlende Geräte

- **Decision**: Bereiche ohne Datei werden als „Nicht vorhanden“ gezeigt; ein fehlender letzter Datenträger hat Größe 0.
- **Rationale**: VICE meldet bei Zugriffen hinter dem Dateiende `ILLEGAL REQUEST / LBA OUT OF RANGE` (ohne `Drive#FixedSize`), bei fehlender Datei liefert `scsi_getmaxsize()` 0 (READ CAPACITY = 0). Die Laufwerkstabelle speichert keine Größen; wie das CMD-DOS den letzten Datenträger bemisst, ist undokumentiert.

## R4 – Bereich eines Datenträgers

- **Decision**: Bereich = [Start, nächstgrößerer Start eines anderen Datenträgers). Der letzte hat kein Tabellenende; seine angezeigte Länge = max(Dateilänge, Ende der hineinreichenden Partitionen − Start). Partitionen werden nach diesen Bereichen zerlegt.
- **Rationale**: Entspricht dem Handbuch („The next disk … would start at … the size of the first disk plus its starting point“) und den Benutzerentscheidungen zu „kürzer“, „länger“ und „Datei fehlt“.

## R5 – Darstellung vieler Zeilen

- **Decision**: `QScrollArea` (nur vertikal, `widgetResizable=True`) um den Zeilencontainer; horizontale Scrollleiste aus, damit die Balkenbreite weiterhin der Fensterbreite folgt; `ensureWidgetVisible` für das Scrollen zur Auswahl.
- **Rationale**: Standard-Qt; die bestehende Regel „minimumSizeHint 0“ der Grafikfläche bleibt wirksam.

## R6 – Darstellung von Überlagerung und Teilen

- **Decision**: Ein Partitionsteil bleibt ein einziger Abschnitt mit optionalem `missing_from_blocks` (lokal); der Balken zeichnet ab dort eine rote Schraffur über den Partitionsteil. Freie Bereiche werden an der Dateigrenze in „Nicht zugeordnet“ und „Nicht vorhanden“ geteilt.
- **Rationale**: Ein Klick auf den überlagerten Teil wählt die Partition (Benutzerentscheidung); ein einziger Abschnitt je Teil hält Auswahl, Beschriftung „(Teil x/n)“ und Mindestbreitenlogik einfach.

## R7 – Windows-Datenträgerverwaltung „Volume“/„Layout“

- **Decision**: „Volume“ = „Datenträger N Partition P“, „Layout“ = „Einfach“/„Übergreifend“.
- **Rationale**: Windows zeigt bei Basispartitionen ohne Laufwerksbuchstaben „(Datenträger 0 Partition 1)“; übergreifende Volumes werden über die Spalte „Layout“ („Übergreifend“) kenntlich gemacht (Microsoft: „Create a Spanned Volume“). Ein exakter Beleg für die Anzeige übergreifender Volumes ohne Buchstaben wurde nicht gefunden; Benutzer hat die Variante bestätigt.
