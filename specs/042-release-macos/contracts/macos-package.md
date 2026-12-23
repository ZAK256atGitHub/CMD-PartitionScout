# Vertrag: macOS-DMG

```text
CMD-PartitionScout-<Version>[-probe]-macos-<arch>.dmg   # Volume „CMD PartitionScout“
├── CMD PartitionScout.app/Contents/
│   ├── Info.plist
│   ├── MacOS/cmd-partitionscout
│   ├── Frameworks/       # Python, Qt-Frameworks einzeln, Plugins
│   └── Resources/        # Symbol, Lizenztexte, Metadaten
├── Applications -> /Applications
└── README.txt            # deutsch und englisch
```

`Info.plist`: `CFBundleIdentifier` `io.github.zak256atgithub.cmd-partitionscout`, `CFBundleShortVersionString` und `CFBundleVersion` = Version aus `pyproject.toml`, `LSMinimumSystemVersion` `14.4`, `CFBundleDevelopmentRegion` `de`, `NSHighResolutionCapable` true.

Zusicherungen:

- Jede Mach-O-Datei der App enthält genau die Architektur des Pakets; sonst bricht `bauen` ab.
- `codesign --verify --deep --strict` besteht nach dem Herauskopieren.
- `README.txt` nennt: Installation, Freigabe mit „Dennoch öffnen“, Prüfsumme, Mindestversion, Entfernen, Neusignieren nach Austausch einer Bibliothek.
- `app-icon.icns` enthält 16, 32, 64, 128, 256, 512 und 1024 Pixel und passt zu einer frischen Darstellung.
