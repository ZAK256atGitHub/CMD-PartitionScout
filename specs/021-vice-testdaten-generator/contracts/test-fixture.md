# Contract: Test-Hilfe für echte Abbilder

Module `tests/real_images.py` und `tests/conftest.py`. Beide nutzen nur die Standardbibliothek (`json`, `lzma`, `hashlib`) und laufen mit Python 3.10.

## `tests/real_images.py`

```python
REAL_DIR: Path                      # <repo>/test_data/real
def scenario_names() -> list[str]   # sortiert, aus manifest.json
def manifest_entry(name) -> dict
def expected(name) -> dict          # Inhalt von <name>.expected.json
def unpack(name, target_dir) -> Path  # entpackt nach target_dir/<name>.dhd, prüft sha256_scrubbed
```

- `unpack` legt die Datei als `<name>.dhd` an. Der Name endet auf `.dhd`, damit die Anwendung sie öffnet. Vor der Rückgabe prüft `unpack` die SHA-256 und wirft bei einer Abweichung einen `AssertionError` mit beiden Werten.
- `unpack` schreibt nie in `test_data/`.

## Fixture `real_image` (`tests/conftest.py`)

```python
def test_x(real_image):
    image = real_image("hinter_dateiende")
    image.path       # Path in tmp_path
    image.expected   # dict aus expected.json
    image.manifest   # dict aus manifest.json
```

- Es handelt sich um eine Fabrik mit Funktions-Scope. Jeder Aufruf entpackt einmal in den `tmp_path` des Tests.
- Ein unbekannter Szenarioname führt zu `pytest.fail` (nicht `skip`), denn die Tests dürfen nicht stillschweigend ausfallen (SC-002).

## Parametrisierung

`pytest.mark.parametrize("name", real_images.scenario_names())` deckt alle eingecheckten Szenarien ab. Ist die Liste leer, schlägt ein eigener Test fehl („keine echten Abbilder eingecheckt“).

## Gemeinsame Auswertung

`tools.vice_testdata.evaluate.evaluate(path)` liefert dieselbe `Evaluation` wie beim Erzeugen. Die Tests benutzen sie für FR-029a. Die bestehenden Tests, die auf die Fixture umgestellt werden, behalten ihre eigenen Aufrufe der Anwendungsfunktionen bzw. des `MainWindow`.
