# Lock Contract: Projektdatei sperren

## Interface

Die Sperrschnittstelle bietet zwei Operationen:

- `acquire(path) -> lock result`: versucht, die Datei exklusiv zu sperren.
- `release():` gibt die aktive Sperre frei.

## Linux Contract

- Die Datei wird ohne Lesen oder Interpretieren ihres Inhalts geöffnet.
- Eine Prozess-/Dateisperre wird auf die ausgewählte lokale Datei angewendet.
- Die Sperre bleibt gehalten, bis `release()` erfolgreich ausgeführt wird.
- Wird dieselbe Datei erneut geöffnet, bleibt höchstens eine Sperre aktiv.

## Windows Contract

- Die Windows-Implementierung wird über dieselbe Schnittstelle bereitgestellt.
- Sie verwendet native Dateiöffnungs- und Sperrsemantik.
- API-Details dürfen UI- und Dateiverwaltungslogik nicht verändern.

## Result Contract

Possible acquisition results:

- `success`: lock and path are available.
- `already_locked`: another process owns a compatible lock.
- `not_found`: the path no longer exists.
- `access_denied_or_unopenable`: the process cannot open or lock the file.

## Release Contract

- `release()` must be idempotent.
- Releasing a non-active lock must produce no visible error.
- Release occurs when the current file is closed or a new file replaces the current file.
