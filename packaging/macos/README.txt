CMD PartitionScout
==================

Deutsch
-------

Zeigt den Inhalt von CMD-HD-Abbildern (nur lesen). Die App bringt alles mit,
was sie braucht; Python oder Qt müssen nicht installiert sein.

1. „CMD PartitionScout“ auf „Applications“ (Ordner „Programme“) ziehen.
2. Die App dort öffnen.

Beim ersten Start blockiert macOS die App, weil sie nicht von Apple beglaubigt
ist. Einmalig freigeben:

1. Die App öffnen und die Meldung schließen, ohne die App in den Papierkorb
   zu legen.
2. „Systemeinstellungen“ → „Datenschutz & Sicherheit“ öffnen und nach unten
   blättern. Neben dem Hinweis auf „CMD PartitionScout“ auf „Dennoch öffnen“
   klicken und bestätigen. Der Eintrag bleibt nach dem Startversuch etwa eine
   Stunde.

Vorher lässt sich im Programm „Terminal“ prüfen, ob die DMG-Datei unverändert
ist:

  shasum -a 256 <Datei>.dmg

Die angezeigte Prüfsumme muss mit der in der Datei SHA256SUMS auf der
Release-Seite übereinstimmen.

Entfernen: die App in den Papierkorb legen.

Voraussetzung: macOS 14.4 oder neuer. Die Datei mit „arm64“ ist für Macs mit
Apple Silicon (M1 oder neuer), die mit „x64“ für Macs mit Intel-Prozessor.

Die Qt-Bibliotheken liegen einzeln in der App unter
Contents/Frameworks/PySide6/Qt/lib und lassen sich gegen eigene Fassungen
austauschen (GNU LGPL v3). Danach die App neu signieren:

  codesign --force --deep --sign - "/Applications/CMD PartitionScout.app"

Die Lizenzen aller mitgelieferten Bestandteile stehen in der App unter „Über
CMD PartitionScout“ → „Lizenzen“.

Mehr: https://github.com/ZAK256atGitHub/CMD-PartitionScout/blob/master/README.de.md

English
-------

Shows the contents of CMD HD images (read only). The app brings everything it
needs; Python or Qt need not be installed.

1. Drag "CMD PartitionScout" onto "Applications".
2. Open the app there.

On the first start macOS blocks the app, because it is not notarized by Apple.
Allow it once:

1. Open the app and close the message without moving the app to the Trash.
2. Open "System Settings" → "Privacy & Security" and scroll down. Next to the
   note about "CMD PartitionScout" click "Open Anyway" and confirm. The entry
   stays for about an hour after the attempt to start the app.

Before that you can check in "Terminal" that the DMG file is unchanged:

  shasum -a 256 <file>.dmg

The checksum shown must match the one in the file SHA256SUMS on the release
page.

Remove: move the app to the Trash.

Requires: macOS 14.4 or later. The file with "arm64" is for Macs with Apple
silicon (M1 or later), the one with "x64" for Macs with an Intel processor.

The Qt libraries are separate files in the app below
Contents/Frameworks/PySide6/Qt/lib and can be replaced with your own builds
(GNU LGPL v3). Sign the app again afterwards:

  codesign --force --deep --sign - "/Applications/CMD PartitionScout.app"

The licenses of all bundled components are in the app under "Über CMD
PartitionScout" → "Lizenzen".

More: https://github.com/ZAK256atGitHub/CMD-PartitionScout#readme
