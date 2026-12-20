# Petspeed-Decompiler (`tools/petspeed_decompiler`)

Übersetzt den Zwischencode des C64-BASIC-Compilers Petspeed in ein BASIC-ähnliches Listing zurück. Entstanden ist er bei der Suche nach dem Hänger in HD-Tools (`docs/VICE_HAENGER_CMD_HD.md`). Erprobt ist er nur an `hd-tools.64` (HD-Tools V1.12 von CMD). Das Ergebnis liegt nicht im Repo, weil die Rechte an HD-Tools bei CMD liegen. Lokal liegt es unter `~/.local/share/cmd-partitionscout/hd-tools/hd-tools-decompiliert.txt`; mit dem Aufruf unten lässt es sich jederzeit neu erzeugen.

Den Original-Quelltext liefert der Decompiler nicht. Zeilennummern und Variablennamen gibt es im kompilierten Programm nicht mehr. Die Variablen heißen deshalb nach ihrer Adresse (`V2800`), Sprungziele nach der Adresse im Zwischencode (`L2FB6`). Die Klammerung von Ausdrücken ist rekonstruiert.

Das Werkzeug ist ein Entwicklerwerkzeug. Es gehört nicht zur Anwendung und wird von den Tests nicht benutzt. Es braucht nur die Standardbibliothek. Eine spätere Veröffentlichung als eigenständiges Werkzeug ist geplant (`docs/OFFENE_PUNKTE.md`).

## Aufruf

```sh
# Programm von der Disk holen (VICE-Werkzeug c1541)
c1541 -attach <system-disk>.d64 -read "hd-tools.64" hd-tools.prg

# Listing erzeugen
python3 -I petspeed.py hd-tools.prg > roh.txt

# Nachbearbeitung für hd-tools.64: Feldelemente und Textvariablen
python3 -I hdtools_post.py roh.txt c64ram.bin > hd-tools-decompiliert.txt

# Spur der rohen Befehle in einem Adressbereich (zur Fehlersuche)
python3 -I petspeed.py hd-tools.prg 2CBC 4810 3070 30D2
```

`c64ram.bin` ist der C64-Speicher (64 KB) aus einem VICE-Snapshot, während HD-Tools läuft. Daraus liest `hdtools_post.py` das Typbyte der Variablen. Ohne Snapshot reicht auch eine 64 KB große Datei voller Nullen. Dann werden Textvariablen nur an ihrer Verwendung erkannt.

Auf stderr meldet `petspeed.py` die Zahl ungültiger Opcodes. Bei `hd-tools.64` ist sie 0: Der Zwischencode wird ohne Versatz vollständig durchlaufen.

## Aufbau des Zwischencodes (Petspeed, wie in `hd-tools.64`)

- **Kopf:** Das Programm beginnt mit `10 SYS (2073) PETSPEED`. Bei `$0819` steht `JMP` zum Start des Laufzeitsystems. `$081C/$081D` zeigt auf die DATA-Liste, `$0822/$0823` auf den Zwischencode (minus 1). Ab `$0826` steht die Sprungtabelle für die Befehle `$80–$FF`.
- **Interpreter:** Er steht bei `$0926`. Der Befehlszeiger liegt in `$39/$3A`. Gerechnet wird mit zwei Registern, FAC (`$61–$66`) und ARG (`$69–$6E`), dazu kommt der Prozessorstapel. Der Typ des Registerinhalts steht in `$B5`/`$B6`: 0 = Fließkomma, 1 = Ganzzahl, `$FF` = Text.
- **Variablen:** 32 schnelle Variablen zu je 8 Byte ab `$2800` und weitere zu je 7 Byte ab `$2900`. Das Typbyte steht jeweils an Stelle 6.

| Opcode | Bedeutung |
|---|---|
| `$00–$1F` | schnelle Variable *k* nach ARG laden |
| `$20–$3F` | schnelle Variable *k* nach FAC laden |
| `$60–$7F` | FAC in schnelle Variable *k* speichern |
| `$40 lo hi` / `$49` | Ganzzahl nach FAC / ARG |
| `$43` + 6 Byte / `$4C` | Fließkommazahl nach FAC / ARG |
| `$46 n text` / `$4F` | Text nach FAC / ARG |
| `$52 b` / `$55 b` | Byte nach FAC / ARG |
| `$80 s` | Sonderwerte (`TI`, `TI$`, `ST`, π) und `LOAD`/`SAVE`/`VERIFY` |
| `$81–$89`, `$91`, `$92` | `-`, `+`, `*`, `/`, `^` und Text verketten. Es rechnet ARG op FAC, teils auch umgekehrt |
| `$8B`, `$8C`, `$93–$96` | Zahlen vergleichen |
| `$98–$9D` | Texte vergleichen |
| `$8D`, `$8F`, `$90` | `AND`, `OR`, `NOT` |
| `$9F–$A6`, `$FC` | Feldbasis setzen, Element laden oder adressieren |
| `$B4–$C7`, `$DD–$E0`, `$AA` | Funktionen (`INT`, `PEEK`, `LEN`, `CHR$`, `LEFT$`, `MID$` …) |
| `$CB`/`$CC` + `$CD` | `FOR` ohne/mit `STEP`, `$CD var` setzt den Startwert |
| `$AC`, `$D5` | `NEXT` mit / ohne Variable |
| `$CE`, `$E8`, `$E3`/`$E4` | `POKE`, `SYS`, `WAIT` |
| `$CF`, `$D0`, `$8E`, `$E7`, `$EA`, `$EC` | `PRINT`: Zahl, Text, Komma, `SPC`, `TAB`, Zeilenende |
| `$D1`/`$D2 lo hi` | `GOTO` / `GOSUB` |
| `$D4 rel` | bedingter Sprung, wenn FAC = 0 (`IF`) |
| `$D8` | `RETURN` |
| `$E2` | `ON … GOTO/GOSUB` mit Sprungtabelle |
| `$AD–$B2`, `$E5`, `$E6`, `$E9` | `OPEN`, `CLOSE`, Ausgabe- und Eingabekanal setzen bzw. zurücksetzen |
| `$D6`, `$D7`, `$D9`, `$DA`, `$DB`, `$DC` | `INPUT`, `READ`, `GET` (Zahl/Text) |
| `$F0–$F4`, `$ED–$EF` | Variable an fester Adresse laden/speichern |
| `$FD`/`$FE`/`$FF n` | Variable *n* (ab `$2900`) laden/speichern |
| `$F5`, `$F6`, `$F7` | FAC auf den Stapel legen, Stapel nach FAC bzw. ARG holen |
| `$41`/`$42` | Ziel einer Eingabe in ein Feldelement |

Befehle, die in `hd-tools.64` nicht vorkommen, sind nur aus dem Code des Laufzeitsystems erschlossen und nicht am Beispiel geprüft. Dazu gehören `INPUT`, `DEF FN`/`FN`, `LOAD`/`SAVE` und Potenzen.

## Dateien

- `petspeed.py`: Decompiler (allgemein für Petspeed in dieser Fassung)
- `hdtools_post.py`: Nachbearbeitung, speziell für `hd-tools.64` (feste Feldadressen)
