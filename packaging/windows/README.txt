CMD PartitionScout
==================

Deutsch
-------

Zeigt den Inhalt von CMD-HD-Abbildern (nur lesen). Dieser Ordner bringt alles
mit, was das Programm braucht; Python oder Qt müssen nicht installiert sein.

1. Zuerst die ZIP-Datei ganz entpacken (Rechtsklick → „Alle extrahieren“).
   Aus der ZIP-Datei heraus startet das Programm nicht.
2. Im entpackten Ordner cmd-partitionscout.exe starten.

Beim ersten Start kann Windows warnen: „Der Computer wurde durch Windows
geschützt“. Das Programm ist nicht digital signiert, deshalb kennt Windows den
Herausgeber nicht. Mit „Weitere Informationen“ → „Trotzdem ausführen“ startet
es. Vorher lässt sich prüfen, ob die ZIP-Datei unverändert ist:

  certutil -hashfile <Datei>.zip SHA256

Die angezeigte Prüfsumme muss mit der in der Datei SHA256SUMS auf der
Release-Seite übereinstimmen.

Entfernen: den Ordner löschen. Eine Installation gibt es nicht.

Hat ein anderes Programm (z. B. VICE) ein Abbild zum Schreiben geöffnet,
meldet CMD PartitionScout, dass es bereits gesperrt ist. Dann das Abbild dort
zuerst schließen.

Voraussetzung:
- x64: Windows 10 Version 1809 oder neuer, Windows 11
- ARM64: Windows 11

Die Qt-Bibliotheken liegen als einzelne DLL-Dateien in _internal\PySide6 und
lassen sich gegen eigene Fassungen austauschen (GNU LGPL v3). Die Lizenzen
aller mitgelieferten Bestandteile stehen im Programm unter „Hilfe“ → „Über CMD
PartitionScout“ → „Lizenzen“.

Mehr: https://github.com/ZAK256atGitHub/CMD-PartitionScout/blob/master/README.de.md

English
-------

Shows the contents of CMD HD images (read only). This folder brings everything
the program needs; Python or Qt need not be installed.

1. First extract the whole ZIP file (right-click → "Extract All").
   The program does not start from inside the ZIP file.
2. Run cmd-partitionscout.exe in the extracted folder.

On the first start Windows may warn: "Windows protected your PC". The program
is not digitally signed, so Windows does not know the publisher. Choose "More
info" → "Run anyway" to start it. Before that you can check that the ZIP file
is unchanged:

  certutil -hashfile <file>.zip SHA256

The checksum shown must match the one in the file SHA256SUMS on the release
page.

Remove: delete the folder. Nothing is installed.

If another program (e.g. VICE) has an image open for writing, CMD
PartitionScout reports that it is already locked. Close the image there first.

Requires:
- x64: Windows 10 version 1809 or later, Windows 11
- ARM64: Windows 11

The Qt libraries are separate DLL files in _internal\PySide6 and can be
replaced with your own builds (GNU LGPL v3). The licenses of all bundled
components are in the program under "Hilfe" → "Über CMD PartitionScout" →
"Lizenzen".

More: https://github.com/ZAK256atGitHub/CMD-PartitionScout#readme
