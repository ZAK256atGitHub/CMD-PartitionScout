# Recherche: CMD-HD-Signatur

**Feature**: CMD-HD-Signatur in DHD-Dateien erkennen

**Date**: 2026-12-09

## Decision 1: Exakte ROM-Kandidatensequenz

**Decision**: Die Suche setzt `X=0`. Für jeden Kandidaten wird der Konfigurationsblock bei LBA `X+2` geöffnet und die Signatur innerhalb dieses Blocks bei relativem Offset `0xF0` geprüft. Der absolute Signaturbyteoffset ist `(X+2)*512+0xF0`.

**Rationale**: Das Dokument beschreibt `X*$200` als Start in 512er Einheiten und prüft die Signatur in einem Konfigurationsblock bei `(X*$200+$500)+$F0`. Daraus folgt die absolute Adresse `(X+2)*512+0xF0`.

**Alternatives considered**:

- Vollständige Byte-Signatursuche: verworfen, da sie der ROM-Suchsequenz nicht entspricht.
- Festes 0x5F0-Suchen: verwertet nur den ersten Kandidaten und darf deshalb nicht verwendet werden.

## Decision 2: 128-Block-Inkrement

**Decision**: Nach jedem Kandidatenfehler wird `X += 128` verwendet.

**Rationale**: Das DHD-ROM inkrementiert den Startblock in 128er Schritten, unabhängig von gefundenen Daten dazwischen.

**Alternatives considered**:

- Fortschreiten um 1 Block oder Byte: verworfen als unkorrekter Suchalgorithmus.

## Decision 3: Bytegenaue Signatur

**Decision**: Die Signatur wird als unveränderte Sequenz von 16 Bytes verglichen.

**Rationale**: Das Dokument gibt die exakte erste und zweite Signaturhälfte in Hex an.

**Alternatives considered**:

- Teilsignatur oder Substring: verworfen, da sie Nicht-Treffer als Treffer behandeln könnten.

## Decision 4: Dateiende als Abbruch

**Decision**: Kandidaten außerhalb oder teilweise außerhalb der Datei werden nicht als Treffer geprüft; fehlende 16 vollständige Bytes beendet die Suche.

**Rationale**: Das ROM erhält einen Lesefehler am Dateiende. Eine zu kleine oder abgeschnittene Datei darf keine teilweise Signatur liefern.

## Decision 5: Linie als reiner Qt-Overlayer

**Decision**: Die rote Linie wird innerhalb der bestehenden Platzhalterfläche als UI-Überlagerung gezeichnet.

**Rationale**: Damit bleiben Platzhalterbreite und Fenstergrößenbegrenzung getrennt von der Signaturposition.

**Alternatives considered**:

- Neue Platzhalterpartition oder zusätzlicher Layoutblock: verworfen, da keine Partition oder Datenträgerstruktur erzeugt werden soll.
