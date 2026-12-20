"""Glossary of the analysis log and the explanations attached to the entries (Spec 017, research R7).
"""

from __future__ import annotations

import re



# --- glossary (research R7) ------------------------------------------------

GLOSSARY: dict[str, str] = {
    "Block": "Ein Block ist die kleinste Einheit eines Datenträgers: 512 Byte.",
    "Datenträger": "Ein Datenträger ist eine einzelne Festplatte der CMD-HD; "
                   "im Emulator ist das jeweils eine Datei.",
    "LUN": "ID und LUN bilden die Adresse eines Datenträgers am SCSI-Bus "
           "(ID 0–6, LUN 0–7).",
    "Sperre": "Eine Sperre verhindert, dass ein anderes Programm die Datei gleichzeitig verändert.",
    "Signatur": "Die Signatur ist ein fester Erkennungstext („CMD HD“) mit 8 festen Bytes, "
                "an dem die Anwendung den Anfang der CMD-HD erkennt.",
    "Konfigurationsblock": "Der Konfigurationsblock ist ein 512 Byte großer Bereich am Anfang "
                           "der CMD-HD mit Einstellungen und der Laufwerkstabelle.",
    "Laufwerkstabelle": "Die Laufwerkstabelle legt fest, welcher Datenträger an welcher Stelle "
                        "des gemeinsamen Blockbereichs beginnt.",
    "Slot": "Ein Slot ist ein Platz in der Laufwerkstabelle; jeder Slot nennt ID, LUN und Start "
            "eines Datenträgers.",
    "Endmarke": "Die Endmarke ist ein Slot mit dem Wert $FF; sie beendet die Laufwerkstabelle, "
                "und ihr Start ist das Ende des letzten Datenträgers.",
    "Partitionstabelle": "Die Partitionstabelle listet alle Partitionen mit Name, Typ, Start "
                         "und Größe.",
    "Sektor": "Ein Sektor der Partitionstabelle ist 256 Byte groß und enthält 8 Einträge.",
    "Partition": "Eine Partition ist ein Teilbereich der CMD-HD, der wie ein eigenes "
                 "Diskettenlaufwerk benutzt wird.",
    "nicht gespeichert": "Nicht gespeichert ist ein Bereich eines Datenträgers, der hinter dem Ende "
                         "seiner Datei liegt; die Grafik zeigt ihn grau.",
    "nicht erreichbar": "Nicht erreichbar ist ein Teil einer Partition, den HD-DOS über die "
                        "Laufwerkstabelle nicht findet: auf einem Datenträger, der dort nicht steht, "
                        "oder hinter ihrem Ende.",
    "weitere Signatur": "Eine weitere Signatur ist eine CMD-HD-Signatur hinter der ersten; HD-DOS "
                        "startet von der ersten, weitere stammen meist von einer früheren Installation.",
    "gelöschte Partition": "Eine gelöschte Partition hinterlässt einen Rest in der Partitionstabelle: "
                           "HD-Tools setzt beim Löschen nur das Typ-Byte auf $00, Name, Start und Größe "
                           "bleiben stehen. Ein leerer Eintrag ist dagegen ganz mit Nullen gefüllt.",
}

_GLOSSARY_PATTERNS = {
    "Block": r"\bBl(?:ock|öcke|öcken)\b",
    "Datenträger": r"\bDatenträgern?\b",
    "LUN": r"\bLUN\b",
    "Sperre": r"\b(?:Sperren?|gesperrt)\b",
    "Signatur": r"\bSignatur\b",
    "Konfigurationsblock": r"\bKonfigurationsblock\b",
    "Laufwerkstabelle": r"\bLaufwerkstabelle\b",
    "Slot": r"\bSlots?\b",
    "Endmarke": r"\bEndmarke\b",
    "Partitionstabelle": r"\bPartitionstabelle\b",
    "Sektor": r"\bSektor(?:en)?\b",
    "Partition": r"\bPartition(?:en)?\b",
    "nicht gespeichert": r"\bnicht gespeichert\b",
    "nicht erreichbar": r"\bnicht erreichbar\b|\berreicht diesen Teil nicht\b",
    "weitere Signatur": r"\b[Ww]eitere(?:n)? (?:CMD-HD-)?Signatur(?:en)?\b",
    "gelöschte Partition": r"\bgelöschte(?:n|r)? Partition(?:en)?\b",
}


def explain(text: str, explained: set[str]) -> tuple[str, ...]:
    found = []
    for term, pattern in _GLOSSARY_PATTERNS.items():
        if term not in explained and re.search(pattern, text):
            explained.add(term)
            found.append(f"{term}: {GLOSSARY[term]}")
    return tuple(found)
