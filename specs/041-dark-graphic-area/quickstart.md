# Quickstart: Dunkler Grafikbereich prüfen

## Automatisch

```bash
python -m tools.check
git diff --stat tests/snapshots/    # erwartet: leer (FR-016)
```

Dazu der Vergleich mit den Referenzbildern im hellen Modus (R6): keine abweichenden Pixel.

## Von Hand (Linux und Windows 11)

Testabbilder aus `test_data/real/` auspacken:

```bash
mkdir -p ~/handtest-041
for n in alle_typen hinter_dateiende geloescht; do
  xz -dc test_data/real/$n.dhd.xz > ~/handtest-041/$n.dhd
done
# luns_loeschen: ohne die Datei .s10, dafür .s01 um 2 MB verlängert
for e in dhd s01; do
  xz -dc test_data/real/luns_loeschen.$e.xz > ~/handtest-041/luns_loeschen.$e
done
truncate -s +2M ~/handtest-041/luns_loeschen.s01
```

- `alle_typen`: Typfarben und Legende
- `hinter_dateiende`: Bereiche hinter dem Dateiende
- `geloescht`: Umrandung einer gelöschten Partition
- `luns_loeschen` (verändert): „Nicht vorhanden“ und „Nicht genutzt“, drei Datenträger

1. System auf dunkel stellen, Anwendung ohne Datei starten: Der untere Bereich ist dunkel.
2. `alle_typen.dhd` öffnen: dunkle Zeilen, alle Typfarben wie in der Legende, „Nicht zugeordnet“ mit fast weißer Leiste.
3. `hinter_dateiende.dhd` öffnen: „Nicht gespeichert“ mit mittelgrauer Leiste, die letzte Partition mit rotem Warnrand und teilweise schraffiert, Text lesbar.
4. `geloescht.dhd` öffnen und in der Partitionstabelle eine gelöschte Partition wählen: Die blaue Umrandung ist deutlich.
5. `luns_loeschen.dhd` öffnen (`.s01` muss daneben liegen): „Nicht vorhanden“ mit roter Leiste und roter Schraffur, „Nicht genutzt“ mit mittelgrauer Leiste und Kreuzschraffur; Warnungen im Infofeld lesbar.
6. Alle Einträge der Legende mit den Blöcken vergleichen und Tooltips von Blöcken und Legende ansehen.
7. Fenster niedrig ziehen, Block wählen, scrollen und das System auf hell und zurück stellen: Alles wechselt sofort, Auswahl und Scrollposition bleiben. Dasselbe mit einem markierten Datenträger (Klick aufs Infofeld).
8. Farbwerte beurteilen; Änderungswünsche betreffen nur `DARK` in [contracts/graphic-colors.md](contracts/graphic-colors.md).

Wechselt unter Linux in Schritt 7 auch der obere Teil des Fensters nicht, meldet der Desktop den Wechsel nicht (Annahme der Spec); dann nach einem Neustart prüfen.
