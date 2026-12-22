CMD PartitionScout
==================

Deutsch
-------

Zeigt den Inhalt von CMD-HD-Abbildern (nur lesen). Dieser Ordner bringt alles
mit, was das Programm braucht; Python oder Qt müssen nicht installiert sein.

Starten:          ./cmd-partitionscout
Ins Startmenü:    ./install-menu-entry.sh
Wieder entfernen: ./install-menu-entry.sh --remove

Das Skript legt den Menüeintrag und das Symbol nur für den eigenen Benutzer an
(unter ~/.local/share), ohne Administratorrechte. Wird der Ordner verschoben,
das Skript im neuen Ordner einfach noch einmal aufrufen.

Entpacken am besten mit „tar -xzf <Datei>.tar.gz“, damit die Rechte erhalten
bleiben.

Voraussetzung:
- x86_64: Linux mit glibc 2.35 oder neuer (z. B. Ubuntu 22.04, Debian 12)
- aarch64: Linux mit glibc 2.39 oder neuer (z. B. Ubuntu 24.04, Debian 13)

Die Lizenzen aller mitgelieferten Bestandteile stehen im Programm unter
„Hilfe“ → „Über CMD PartitionScout“ → „Lizenzen“.

Mehr: https://github.com/ZAK256atGitHub/CMD-PartitionScout/blob/master/README.de.md

English
-------

Shows the contents of CMD HD images (read only). This folder brings everything
the program needs; Python or Qt need not be installed.

Run:              ./cmd-partitionscout
Add to the menu:  ./install-menu-entry.sh
Remove again:     ./install-menu-entry.sh --remove

The script adds the menu entry and the icon for your own user only (below
~/.local/share), without administrator rights. If you move the folder, just
run the script again in the new folder.

Best unpacked with "tar -xzf <file>.tar.gz", so the permissions are kept.

Requires:
- x86_64: Linux with glibc 2.35 or newer (e.g. Ubuntu 22.04, Debian 12)
- aarch64: Linux with glibc 2.39 or newer (e.g. Ubuntu 24.04, Debian 13)

The licenses of all bundled components are in the program under
"Hilfe" → "Über CMD PartitionScout" → "Lizenzen".

More: https://github.com/ZAK256atGitHub/CMD-PartitionScout#readme
