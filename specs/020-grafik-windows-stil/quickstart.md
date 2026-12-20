# Quickstart: Grafikbereich im Stil der Windows-Datenträgerverwaltung

## Tests

```bash
.venv/bin/python -m pytest -q
```

Alle Tests müssen bestehen, auch `tests/test_analysis_log.py` (Analyse-Log unverändert, FR-019).

## Manuelle Prüfung

```bash
.venv/bin/python -m cmd_partitionscout
```

1. `test_data/drive56.dhd` öffnen:
   - Die Zeilen liegen auf weißem Grund direkt untereinander und sind durch dünne Linien getrennt.
   - Links ist ein graues Infofeld mit Laufwerkssymbol vor „Datenträger 0“.
   - Der Bereich vor SYSTEM hat eine schwarze Leiste und ist schraffiert. SYSTEM hat eine blaue Leiste, NATIVE#01 eine grüne, beide mit weißem Körper und Text.
   - Datenträger 1 (Datei fehlt) hat eine rote Leiste und rote Schraffur.
   - Zwischen den Blöcken liegen schmale weiße Fugen.
2. Auf den NATIVE-Block klicken: Punktraster und Rahmen erscheinen, die Tabellenzeile ist markiert. Auf eine Fuge klicken: Nichts ändert sich. Esc: Die Auswahl ist aufgehoben.
3. Auf ein Infofeld klicken: Es bekommt einen Rahmen in der Hervorhebungsfarbe.
4. `test_data/empty_x64sc_.dhd` öffnen:
   - Partition 3 ist rot gestrichelt umrandet und trägt „⚠“. Ihre Leiste ist durchgehend 1581-rot, die Schraffur liegt nur im Körper.
   - „≈ Nicht gespeichert“ hat eine dunkelgraue Leiste.
   - Der rote CMD-HD-Marker geht über die volle Höhe in der Systempartition.
5. Legende: Sie hat zwei Zeilen, die Sonderbereiche haben einen Leistenstreifen, Tooltips erscheinen wie bisher.
6. Das Fenster schmal ziehen: Keine waagerechte Scrollleiste, die Blöcke bleiben bedienbar.
