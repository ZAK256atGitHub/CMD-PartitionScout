# Vertrag: Änderungen an `.github/workflows/release.yml` und `python -m tools.release`

Grundlage: [Spec 038, contracts/release-workflow.md](../../038-release-linux/contracts/release-workflow.md). Auslöser, Rechte, Job `pruefen` und die Regeln des Veröffentlichens bleiben unverändert.

## Job `bauen`

```yaml
  bauen:
    needs: pruefen
    strategy:
      fail-fast: false
      matrix:
        # Windows and macOS come later as further entries (Spec 038 FR-006).
        include:
          - system: linux
            arch: x86_64
            runs-on: ubuntu-22.04        # glibc 2.35
          - system: linux
            arch: aarch64
            runs-on: ubuntu-24.04-arm    # glibc 2.39: Qt for Python aarch64 wheels are manylinux_2_39 (research R1)
    runs-on: ${{ matrix.runs-on }}
    # steps:
    #   checkout, setup-python 3.14, system libraries for Qt (unchanged)
    #   python -m tools.release bauen --installieren [--probe]   -> dist/release/<AppImage>, <tar.gz>  (no SHA256SUMS)
    #   extract the tar.gz into an empty folder below $RUNNER_TEMP
    #   python -m tools.release bestand_pruefen <extracted folder>
    #   start test AppImage:  CMD_PS_SELBSTTEST=1 QT_QPA_PLATFORM=offscreen APPIMAGE_EXTRACT_AND_RUN=1 timeout 60 dist/release/*.AppImage
    #   start test archive:   CMD_PS_SELBSTTEST=1 QT_QPA_PLATFORM=offscreen timeout 60 <extracted folder>/cmd-partitionscout
    #   actions/upload-artifact: release-${{ matrix.system }}-${{ matrix.arch }}, path dist/release/
```

## Job `veroeffentlichen`

Neu, nach `download-artifact` (Muster `release-*`, `merge-multiple: true`) und vor `gh release create`:

```yaml
      - run: python3 -m tools.release pruefsummen dist/release
```

`gh release create … dist/release/*` lädt damit vier Pakete und `SHA256SUMS` hoch.

## Zusicherungen (Test `tests/test_release_workflow.py`, zusätzlich zu Spec 038)

- Matrix mit genau zwei Einträgen: `x86_64` auf `ubuntu-22.04`, `aarch64` auf `ubuntu-24.04-arm`; `fail-fast: false`.
- Artefaktname enthält `matrix.system` und `matrix.arch`; `veroeffentlichen` lädt mit `pattern: release-*` und `merge-multiple: true`.
- `bestand_pruefen` läuft auf dem entpackten Archiv; beide Starttests haben `CMD_PS_SELBSTTEST: "1"` und `timeout 60`.
- `pruefsummen` steht im Job `veroeffentlichen` vor `gh release create`; `bauen` ruft keine Prüfsummen auf.

## `python -m tools.release` (Änderungen)

| Befehl | Wirkung | Exit |
|---|---|---|
| `bauen [--installieren] [--probe]` | wie bisher, Architektur aus `platform.machine()` (`x86_64`/`aarch64`, sonst Abbruch mit Meldung); Downloads je Architektur; danach zusätzlich das tar.gz ([archive.md](archive.md)); **keine** `SHA256SUMS` mehr | 0 / 1 |
| `pruefsummen ORDNER` | neu: schreibt `ORDNER/SHA256SUMS` im Format von `sha256sum` über alle anderen Dateien des Ordners | 0 / 1 (Ordner fehlt oder leer) |
| `notizen VERSION` | Text nennt alle vier Dateien mit Architektur und Format, Start beider Formate, Mindestanforderung je Architektur | 0 |
