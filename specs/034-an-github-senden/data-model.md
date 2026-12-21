# Data Model: Spätere Stände an GitHub senden

Wiederverwendet aus Spec 033 ohne Änderung: `SourceFile`, `Exclusion`, `AllowEntry`, `Identity`, `Settings`, `Finding`, `ScanReport` (siehe `specs/033-veroeffentlichen-frische-historie/data-model.md`).

## SendPlan

Was gesendet werden soll; entsteht nach den Vorbedingungen, vor dem Commit.

| Feld | Typ | Bedeutung |
|---|---|---|
| `old_master` | `str` | Commit von `master` vor dem Aufruf; Ziel beim Zurücknehmen |
| `develop` | `str` | Commit von `develop`, dessen Baum gesendet wird |
| `tree` | `str` | Baum von `develop` abzüglich der Ausnahmeliste (research R1) |
| `added`, `modified`, `deleted` | `tuple[str, ...]` | Pfade gegenüber dem Baum von `old_master` (FR-006, FR-010) |
| `skipped` | `tuple[str, ...]` | Pfade auf `develop`, die die Ausnahmeliste auslässt |
| `message` | `str` | Nachricht des Entwicklers, nicht leer (FR-002) |
| `identity` | `Identity` | No-Reply-Identität (FR-005) |
| `when` | `datetime` | Zeitpunkt in UTC, ganze Sekunden |

Regeln: `added + modified + deleted` leer ⇒ „nichts Neues“ (FR-003). `master` muss Vorfahr von `develop` sein, sonst kein `SendPlan`.

## SendResult

| Feld | Typ | Bedeutung |
|---|---|---|
| `commit` | `str \| None` | neuer Commit auf `master`; `None` bei „nichts Neues“ oder Funden |
| `sent` | `bool` | Push erfolgreich |
| `merged` | `bool` | Rück-Merge erfolgreich |
| `guard_installed` | `bool` | Pre-Push-Schutz bei diesem Aufruf neu eingerichtet oder aufgefrischt |

## PushUpdate (Pre-Push-Schutz)

Eine Zeile, die Git dem Hook auf stdin gibt.

| Feld | Typ | Bedeutung |
|---|---|---|
| `local_ref` | `str` | z. B. `refs/heads/master`, `refs/tags/v1`, `(delete)` |
| `local_sha` | `str` | 40 Nullen beim Löschen |
| `remote_ref` | `str` | Ziel auf GitHub |
| `remote_sha` | `str` | 40 Nullen, wenn die Ref dort neu ist |

Zulässig nur: `local_ref == remote_ref == "refs/heads/master"`, `local_sha` nicht Null, `remote_sha` Null oder Vorfahr von `local_sha`, Prüfung ohne Funde (research R5).

## Ablauf (Zustände)

```text
Vorbedingungen ─fail→ Exit 2 (nichts verändert)
     │ ok
Schutz einrichten ─fremder Hook→ Exit 2
     │
SendPlan ─nichts Neues→ Exit 0
     │
Prüfung ─Funde→ Exit 1 (nichts angelegt)
     │ 0 Funde
Commit auf master (update-ref alt→neu)
     │
Rückfrage ─nein / Strg+C→ zurücknehmen → Exit 0 / 130
     │ ja / --yes
Senden ─fail→ zurücknehmen → Exit 3
     │ ok
Rück-Merge ─fail→ Exit 4 (gesendet, Hinweis)
     │ ok
Exit 0
```
