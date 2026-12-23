# Abgleich Specs ↔ Code ↔ Tests

Stand: 17.12.2026 (erstellt mit 948 Tests, Zeilen- und Zweigabdeckung 98 %; nachgeführt nach den Testergänzungen, 957 Tests, nach dem Größentest der Testdaten, 975 Tests, nach den Verweisen in den alten Specs nach den Tests des Testdaten-Generators, 1012 Tests, nach den restlichen Testlücken samt zwei Bugfixes im Generator, 1033 Tests, nach dem Zusammenlegen der Auswertung in `analyse_disk_set`, 1037 Tests, nach den Mutationstests am Code (Spec 030), 1150 Tests, und nach dem Aufteilen großer Funktionen (Spec 031), 1251 Tests, und nach dem „Über“-Fenster (Spec 032), 1273 Tests; Abdeckung der App weiter 98 %, des Werkzeugs 82 %). Seit diesem Refactoring steht die Reihenfolge der Auswertung nur noch in `src/cmd_partitionscout/disk_set_analysis.py`; die Anforderungen „Nachbildungen mitgezogen“ (025 FR-011, 026 FR-010, 027 FR-009) sind damit durch den Aufbau erfüllt.

Für jede Anforderung (FR) und jedes Erfolgskriterium (SC) der Specs steht hier, welcher Test sie prüft, ob ein Test fehlt oder ob eine spätere Spec sie abgelöst hat. Seit dem 17.12.2026 nennt jede Spec mit abgelösten Anforderungen diese oben im Abschnitt „Abgelöst oder geändert durch“ samt der neuen Anforderung; der ursprüngliche Text bleibt stehen.

## Legende

| Zeichen | Bedeutung |
|---|---|
| ✅ | automatisch getestet (Testname in der Spalte „Test“) |
| ◐ | teilweise getestet; was fehlt, steht in der Spalte „Anmerkung“ |
| ❌ | kein automatischer Test gefunden |
| ↪ NNN | abgelöst oder geändert durch Spec NNN; geprüft wird das neue Verhalten. Die alte Spec verweist im Abschnitt „Abgelöst oder geändert durch“ darauf |
| 👁 | nur manuell oder durch Augenschein prüfbar (Aussehen, Bedienrichtlinien des Systems) |
| 🛠 | nur beim manuellen `build`-Lauf des Testdaten-Generators prüfbar (braucht VICE); Ergebnis in `docs/OFFENE_PUNKTE.md` bzw. der `research.md` der Spec |
| — | keine prüfbare Anforderung (Vorgabe an die Umsetzung, Abgrenzung) |

Testnamen ohne Dateiangabe stehen in der Datei, die im Abschnittskopf genannt ist. `mw` steht für `tests/test_main_window.py`, `dv` für `tests/test_disk_view.py`, `pf` für `tests/test_project_file.py`, `vt` für `tests/test_vice_testdata_units.py`, `ri` für `tests/test_real_images.py`, `al` für `tests/test_analysis_log.py`, `vb` für `tests/test_vice_testdata_build.py`, `vc` für `tests/test_vice_testdata_cli.py`.

## Zusammenfassung

Erfasst sind 638 Anforderungen und Erfolgskriterien aus 30 Specs (bis 17.12.2026 stand hier irrtümlich 619; nachgezählt per Skript, jede FR/SC der Specs steht genau einmal in den Tabellen).

| Status | Anzahl | Anteil |
|---|---:|---:|
| ✅ getestet | 509 | 80 % |
| ↪ abgelöst durch spätere Spec | 46 | 7 % |
| ◐ teilweise getestet | 24 | 4 % |
| — keine prüfbare Anforderung | 23 | 4 % |
| 👁 nur durch Augenschein | 19 | 3 % |
| 🛠 nur im manuellen `build`-Lauf | 17 | 3 % |
| ❌ kein Test | 0 | 0 % |

Von den prüfbaren und nicht abgelösten Punkten (✅, ◐, ❌) sind 95 % vollständig getestet (mit Spec 032; davor 96 %, vor den Testergänzungen vom 17.12.2026: 93 %).

### Befunde

1. **Fehlende Tests (❌), beide im Testdaten-Generator** (erledigt am 17.12.2026, beide jetzt ✅; dazu FR-024 von 🛠 auf ✅):
   - 021 FR-002: die Kommandozeile `python -m tools.vice_testdata` (`cli.py`, 0 % Abdeckung)
   - 021 FR-025: Die Dateien eines Szenarios dürfen erst nach Erfolg aller Schritte ersetzt werden.
2. **Teilweise getestete Funktionen der Anwendung (◐), die einen Test lohnen** (erledigt am 17.12.2026, alle fünf jetzt ✅):
   - 012 FR-003: Eine **nicht lesbare** LUN-Datei im Satz bricht das Öffnen ab (getestet ist nur eine gesperrte).
   - 012 FR-014: Partitionstabelle und Legende bleiben beim Scrollen der Datenträgeransicht sichtbar.
   - 014 FR-002: Die drei Bereiche im Reiter „DevBlock“ lassen sich in der Größe ändern.
   - 015 SC-001: „Nicht genutzt“ mit 40 und 9000 Blöcken Überstand und auf dem letzten Datenträger.
   - 018 FR-006: Beenden erzeugt keinen Log-Eintrag.
3. **Grenzen für Größe und Laufzeit werden nicht überwacht** (021 SC-005, 023 SC-004/005, 024 SC-005/006, 025 SC-004, 026–029 je SC zur Laufzeit): Alle sind heute erfüllt (Testdaten 473 KB, Testsuite 32 s), aber kein Test schlägt an, wenn sie überschritten werden. **Größe erledigt am 17.12.2026:** `ri::test_checked_in_files_of_a_scenario_stay_small` begrenzt die Dateien jedes Szenarios (Abbild, LUN-Dateien, Sollwerte) auf zusammen 1 MiB, bei Sätzen mit LUN-Dateien auf 2 MiB, und jede einzelne Datei auf 1 MiB; damit sind 023 SC-005, 024 SC-005, 026 SC-004 und 027 SC-005 ✅. Bewusst nicht überwacht: die Laufzeit der Testsuite (hängt vom Rechner ab) und die Gesamtgrenze aller Abbilder aus 021 SC-005 (heute 357 KB).
4. **45 Anforderungen sind durch spätere Specs abgelöst,** ohne dass die alten Specs darauf verweisen (**erledigt am 17.12.2026:** Jede der 16 betroffenen Specs hat oben den Abschnitt „Abgelöst oder geändert durch“ mit den einzelnen FR/SC und der neuen Anforderung. Dazu kam 021 SC-005, abgelöst durch die Grenzen je Szenario aus 023 SC-005 und 024 SC-005, also jetzt 46. Korrigiert: Die Legende von 010 wurde durch 012, 013, 015 und 016 geändert, nicht durch 019). Die größten Gruppen:
   - Testdateien `drive56` und `empty_x64sc_` (009, 010, 012–015, 017, 020) → ersetzt durch die VICE-Abbilder aus Spec 021 und 024
   - Verbote früher Specs, die später aufgehoben wurden: Menü ohne Funktion (002 → 003, 018), Datei wird nicht gelesen (003, 004 → 006), keine Auswahl in der Tabelle (008 → 010)
   - geänderte Darstellungen: ein Datenträger je Datei (004 → 012), „Nicht vorhanden“ bzw. „überlappt“ (012 → 013, 015), Legende mit 10 Einträgen (010 → 13 Einträge), Signatursuche endet beim Treffer (006 → 026)
5. **Veralteter Testname** (erledigt am 17.12.2026): `…legend_has_ten_entries` prüfte 13 Einträge und heißt jetzt `test_type_colors_are_distinct_and_legend_has_thirteen_entries`.
6. **Testdaten-Generator:** eigene Abdeckung 67 % (**am 17.12.2026 auf 82 % erhöht:** `cli.py` 0 → 100 %, `build.py` 42 → 91 %, auch mit LUN-Laufwerken, entfernten Laufwerken und zwei Installationen). Der Ablauf von `build` läuft jetzt in `tests/test_vice_testdata_build.py` mit Ersatzobjekten für VICE, HD-Tools und den X-Server; die „Installation“ legt das eingecheckte Abbild `klein` in die Arbeitsdatei, alles danach (Abgleich, Scrubben, Sollwerte, Ablage) läuft echt. Die Teile, die VICE und den X-Server selbst steuern (`monitor.py`, `session.py`, `xdisplay.py`, die Bildschirmabläufe in `hdtools.py`), sind weiter nur im manuellen Lauf geprüft.
7. **Zwei Fehler im Testdaten-Generator** (gefunden und behoben am 17.12.2026, beide in `_store` in `tools/vice_testdata/build.py`):
   - Bei Szenarien mit LUN-Dateien wurden die LUN-Dateien schon nach `test_data/real/` verschoben, bevor das Abbild gepackt und Sollwerte und Manifest geschrieben waren. Ein Fehler dazwischen (z. B. volle Platte) hätte ein Szenario nur teilweise ersetzt (021 FR-025). Jetzt entstehen alle neuen Dateien zuerst als `*.tmp` neben ihrem Ziel; erst danach wird umbenannt, das Manifest zuletzt. Tests: `vb::test_failure_while_storing_a_lun_scenario_changes_no_file`, `vb::test_failure_while_writing_the_manifest_changes_no_file`.
   - Eine beschädigte LUN-Datei unter `test_data/real/` ergab `UNVERÄNDERT`, weil nur geprüft wurde, ob sie existiert. Jetzt wird ihr Inhalt verglichen, und sie wird ersetzt (021 FR-025a). Test: `vb::test_damaged_lun_file_is_replaced`.

---

## 001 – Leeres Hauptfenster (`mw`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | leeres Hauptfenster beim Start | ↪ 004 | Das Fenster ist seit Spec 004 nicht mehr leer; Start ohne Datei: `test_disk_view_is_empty_without_open_file` |
| FR-002 | Titel „CMD PartitionScout“ | ✅ | `test_main_window_is_empty_and_has_title_and_initial_size` |
| FR-003 | Anfangsgröße 1000 × 700 | ✅ | `test_main_window_is_empty_and_has_title_and_initial_size` |
| FR-004 | Größe frei änderbar | ✅ | `test_main_window_accepts_multiple_sizes` |
| FR-005 | Schließen beendet die Anwendung | ✅ | `test_closing_last_window_exits_application` |
| FR-006 | bleibt nach Größenänderung bedienbar | ✅ | `test_main_window_accepts_multiple_sizes` |
| SC-001 | Fenster und Titel bei jedem Start | ✅ | wie FR-002 |
| SC-002 | Anfangsgröße 1000 × 700 | ✅ | wie FR-003 |
| SC-003 | zwei verschiedene Größen einstellbar | ✅ | wie FR-004 |
| SC-004 | nach Schließen beendet | ✅ | wie FR-005 |

## 002 – Menü „Datei“ (`mw`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | Menüleiste sichtbar | ✅ | `test_application_menu_is_visible_and_has_file_entries` |
| FR-002 | Menü „Datei“ | ✅ | `test_application_menu_is_visible_and_has_file_entries` |
| FR-003 | Einträge Öffnen, Schließen, Beenden | ✅ | `test_application_menu_is_visible_and_has_file_entries` |
| FR-004 | Einträge einzeln anklickbar | ✅ | `test_application_menu_is_visible_and_has_file_entries` |
| FR-005 | Klick erzeugt keine Fehlermeldung | ◐ | für Schließen ohne Datei (`test_close_without_open_file_shows_no_dialog_and_keeps_title`) und Beenden (`test_quit_without_open_file_closes_window_without_dialog`); Öffnen zeigt seit Spec 003 eine Dateiauswahl |
| FR-006 | Klick öffnet/schließt keine Datei | ↪ 003 | Öffnen und Schließen arbeiten seit Spec 003 |
| FR-007 | Klick führt keine Funktion aus | ↪ 003, 018 | Beenden beendet seit Spec 018 |
| FR-008 | Hauptfenster bleibt unverändert | ✅ | `test_main_window_is_empty_and_has_title_and_initial_size`, `test_main_window_accepts_multiple_sizes` |
| FR-009 | Menü folgt den Richtlinien des Systems | 👁 | Qt-Standardmenü; nicht automatisch prüfbar |
| SC-001 | Menüleiste sichtbar | ✅ | wie FR-001 |
| SC-002 | „Datei“ wählbar | ✅ | wie FR-002 |
| SC-003 | drei Einträge sichtbar | ✅ | wie FR-003 |
| SC-004 | Klick ohne Fehler und ohne Dateioperation | ↪ 003, 018 | siehe FR-006/FR-007 |
| SC-005 | Fenster bleibt nach Klick sichtbar | ◐ | für Schließen geprüft; Beenden schließt seit Spec 018 das Fenster |
| SC-006 | Titel, Größe, Schließen bleiben erhalten | ✅ | Tests aus Spec 001 laufen weiter |

## 003 – Projektdatei öffnen und schließen (`mw`, `pf`, `tests/test_file_lock*.py`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | Öffnen zeigt Dateiauswahl | ✅ | `test_open_dialog_offers_only_dhd_filter` |
| FR-002 | nur `.dhd` auswählbar | ✅ | `test_open_dialog_offers_only_dhd_filter`, `pf::test_last_attempt_with_wrong_extension` |
| FR-003 | Datei wird gesperrt | ✅ | `pf::test_free_dhd_file_can_be_opened_and_closed`, `test_file_lock_linux.py::test_linux_lock_is_held_until_release`, `test_file_lock_windows.py::test_other_process_may_read_but_not_write_or_delete` |
| FR-004 | Sperre hält, solange geöffnet | ✅ | `test_opening_free_dhd_file_updates_title`, `test_failed_replacement_keeps_first_file_open_and_locked` |
| FR-005 | Titel zeigt vollständigen Pfad | ✅ | `test_opening_free_dhd_file_updates_title` |
| FR-006 | höchstens eine Projektdatei | ✅ | `test_opening_second_file_replaces_first_file` |
| FR-007 | Ersetzen: alte Sperre weg, neue gesetzt | ✅ | `test_opening_second_file_replaces_first_file`, `pf::test_replacing_file_releases_previous_file_after_new_lock_succeeds` |
| FR-008 | Schließen schließt die Datei | ✅ | `test_closing_window_releases_open_project_file`, `pf::test_free_dhd_file_can_be_opened_and_closed` |
| FR-009 | Schließen hebt Sperre auf | ✅ | `pf::test_free_dhd_file_can_be_opened_and_closed` |
| FR-010 | Pfad verschwindet aus dem Titel | ✅ | `test_opening_free_dhd_file_updates_title` |
| FR-011 | Titel ohne Datei nur Anwendungsname | ✅ | `test_close_without_open_file_shows_no_dialog_and_keeps_title`, `test_main_window_is_empty_and_has_title_and_initial_size` |
| FR-012 | Schließen ohne Datei ohne Fehler | ✅ | `test_close_without_open_file_shows_no_dialog_and_keeps_title` |
| FR-013 | Inhalt wird nicht gelesen | ↪ 004, 006 | Seit Spec 004 wird die Größe gelesen, seit Spec 006 der Inhalt |
| SC-001 | Dateiauswahl nur `.dhd` | ✅ | wie FR-002 |
| SC-002 | genau die gewählte Datei gesperrt | ✅ | wie FR-003 |
| SC-003 | Titel mit Pfad | ✅ | wie FR-005 |
| SC-004 | höchstens eine Datei gesperrt | ✅ | wie FR-007 |
| SC-005 | Sperre weg, Titel zurückgesetzt | ✅ | wie FR-009 und FR-010 |
| SC-006 | Schließen ohne Datei ohne Dialog | ✅ | wie FR-012 |
| SC-007 | kein Lesen des Inhalts | ↪ 004, 006 | siehe FR-013 |

Nicht in der Spec, aber getestet: abgebrochene Auswahl (`test_cancelled_open_keeps_title_unchanged`), bereits gesperrte und fehlende Datei (`test_already_locked_dhd_file_shows_error_without_changing_title`, `test_missing_dhd_file_shows_error_without_opening`).

## 004 – Datenträgeransicht (`mw`, `dv`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | Darstellungsbereich im Hauptfenster | ✅ | `test_disk_view_is_empty_without_open_file` |
| FR-002 | ohne Datei keine Datenträger | ✅ | `test_disk_view_is_empty_without_open_file` |
| FR-003 | genau ein Datenträger je geöffneter Datei | ↪ 012 | seit Spec 012 eine Zeile je LUN-Datei: `test_lun_files_appear_as_rows_in_id_lun_order` |
| FR-004 | Datenträger = eine DHD-Datei | ↪ 012 | wie FR-003 |
| FR-005 | Bezeichnung „Datenträger 0“ | ✅ | `test_open_and_close_updates_disk_view`, `dv::test_information_panel_is_grey_with_a_drive_icon_before_the_title` |
| FR-006 | Informationsfeld zeigt Dateigröße | ✅ | `test_open_and_close_updates_disk_view`; auch wenn der Bereich der Datei abweicht (Spec 013/015, „Nicht gespeichert“ und „Nicht genutzt“): `test_info_field_shows_the_file_size_also_when_the_area_differs` |
| FR-007 | Größe in Byte/KB/MB/GB/TB | ✅ | `dv::test_format_size_supports_friendly_units` |
| FR-008 | ein Platzhalterbereich je Datenträger | ✅ | `dv::test_placeholder_is_white_with_blocks_and_grey_without` |
| FR-009 | Platzhalter ohne Partitionen | ↪ 010 | seit Spec 010 zeigt er die Partitionen |
| FR-010 | Breite proportional zur Größe | ✅ | `dv::test_relative_width_is_based_on_largest_disk` |
| FR-011 | größter Datenträger = 100 % | ✅ | `dv::test_relative_width_is_based_on_largest_disk`, `dv::test_shown_size_drives_the_maximum` |
| FR-012 | kleinere proportional | ✅ | `dv::test_relative_width_is_based_on_largest_disk`, `dv::test_identical_sizes_receive_identical_widths` |
| FR-013 | Neuberechnung bei Größenänderung | ✅ | `test_disk_placeholder_width_recalculates_on_resize` |
| FR-014 | Aktualisierung bei Öffnen/Schließen/Ersetzen | ✅ | `test_open_and_close_updates_disk_view`, `test_partition_table_follows_open_close_and_replacement` |
| FR-015 | Sammlung für mehrere Datenträger | ✅ | `dv::test_disk_list_supports_multiple_disks_and_numbering`, `dv::test_disk_list_add_appends_in_order_with_numbers` |
| FR-016 | mehrere untereinander | ✅ | `test_disk_view_supports_two_modelled_disks_in_vertical_order` |
| FR-017 | kein Inhalt der Datei verwendet | ↪ 006 | seit Spec 006 wird der Inhalt ausgewertet |
| SC-001 | ohne Datei leer | ✅ | wie FR-002 |
| SC-002 | genau ein Objekt „Datenträger 0“ | ↪ 012 | bei einer einzelnen DHD-Datei weiter ✅ (`test_open_and_close_updates_disk_view`) |
| SC-003 | angezeigte Größe = Dateigröße | ✅ | wie FR-006 |
| SC-004 | Platzhalter einmal, berechnete Breite | ✅ | `dv::test_pixel_width_never_exceeds_available_width`, `dv::test_placeholder_is_white_with_blocks_and_grey_without` |
| SC-005 | Proportionen bei zwei Fensterbreiten | ✅ | `test_disk_placeholder_width_recalculates_on_resize` |
| SC-006 | nach Schließen kein Datenträger | ✅ | `test_open_and_close_updates_disk_view` |
| SC-007 | keine Partitionen usw. | ↪ 010 | siehe FR-009 |

## 005 – Fenstergröße beim Öffnen und Schließen (`mw`, `dv`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | Öffnen ändert die Fenstergröße nicht | ✅ | `test_window_size_does_not_change_when_disk_is_opened_and_closed` |
| FR-002 | Schließen ändert die Fenstergröße nicht | ✅ | `test_window_size_does_not_change_when_disk_is_opened_and_closed` |
| FR-003 | Darstellung richtet sich am Platz aus | ✅ | `test_window_can_shrink_while_disk_is_open` |
| FR-004 | keine automatische Fensteränderung | ✅ | `test_window_size_does_not_change_when_disk_is_opened_and_closed` |
| FR-005 | Platzhalter höchstens so breit wie der Platz | ✅ | `dv::test_pixel_width_never_exceeds_available_width` |
| FR-006 | Mindestbreite erzwingt nichts | ✅ | `test_disk_view_minimum_size_hint_ignores_placeholder_width` |
| FR-007 | Proportionen bleiben erhalten | ✅ | `test_disk_placeholder_width_recalculates_on_resize` |
| FR-008 | kein schleichendes Wachsen | ✅ | `test_ten_open_close_cycles_do_not_change_window_size` |
| FR-009 | Neuberechnung bei manueller Größenänderung | ✅ | `test_disk_placeholder_width_recalculates_on_resize`, `test_cmd_hd_marker_follows_window_resize` |
| FR-010 | kein horizontaler Überlauf | ✅ | `test_very_large_and_very_small_disks_stay_inside_disk_view`, `test_window_can_shrink_while_disk_is_open` |
| FR-011 | keine Änderung an Design/Logik | — | Abgrenzung |
| SC-001 | Größe beim Öffnen unverändert | ✅ | wie FR-001 |
| SC-002 | Größe beim Schließen unverändert | ✅ | wie FR-002 |
| SC-003 | 10 Zyklen ohne Änderung | ✅ | `test_ten_open_close_cycles_do_not_change_window_size` |
| SC-004 | Platzhalter nicht breiter als der Platz | ✅ | wie FR-005 |
| SC-005 | sehr kleine/große Dateien sichtbar | ✅ | `test_very_large_and_very_small_disks_stay_inside_disk_view`, `dv::test_zero_and_very_small_sizes_do_not_break_layout` |
| SC-006 | kein Überlauf bei zwei Breiten | ✅ | `test_window_can_shrink_while_disk_is_open` |
| SC-007 | Proportionen korrekt | ✅ | wie FR-007 |

## 018 – Menüeintrag „Beenden“ (`mw`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | „Beenden“ beendet die Anwendung | ✅ | `test_quit_without_open_file_closes_window_without_dialog`, `test_quit_application_exits_with_success` |
| FR-002 | gleicher Ablauf wie Schließen, Datei freigegeben | ✅ | `test_quit_releases_open_project_file` |
| FR-003 | keine Rückfrage | ✅ | `test_quit_without_open_file_closes_window_without_dialog` |
| FR-004 | regulärer Erfolgsstatus | ✅ | `test_quit_application_exits_with_success` |
| FR-005 | kein Tastenkürzel, letzter Eintrag | ✅ | `test_quit_action_is_last_file_entry_after_separator_without_shortcut` |
| FR-006 | kein Log-Eintrag | ✅ | `test_quit_writes_no_analysis_log` |
| FR-007 | Trennlinie über „Beenden“ | ✅ | `test_quit_action_is_last_file_entry_after_separator_without_shortcut` |
| SC-001 | innerhalb 1 s beendet | ◐ | Beenden wird geprüft, die Zeitgrenze nicht |
| SC-002 | Datei danach in neuer Instanz öffenbar | ✅ | `test_quit_releases_open_project_file` (Sperre frei) |
| SC-003 | kein Dialog | ✅ | `test_quit_without_open_file_closes_window_without_dialog` |

## 006 – CMD-HD-Signatur (`tests/test_dhd_analysis.py`, `mw`, `dv`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | Suche nach dem ROM-Verfahren | ✅ | `test_signature_at_first_rom_candidate`, `test_signature_after_multiple_128_block_steps` |
| FR-002 | Beginn bei X = 0 | ✅ | `test_signature_at_first_rom_candidate`; echt: `test_real_images.py::test_signature_lies_at_the_start_block` (`start_null`) |
| FR-003 | Signatur an X+2 geprüft | ✅ | `test_signature_at_first_rom_candidate` |
| FR-004 | Schritt 128 Blöcke | ✅ | `test_signature_after_multiple_128_block_steps`, `test_signature_candidates_cover_every_fitting_position` |
| FR-005 | Suche bis Treffer oder Dateiende | ↪ 026 | Seit Spec 026 läuft die Suche auch nach dem Treffer bis zum Dateiende: `test_first_signature_is_chosen_and_further_ones_are_listed`, `test_signature_at_the_last_position_is_found` |
| FR-006 | genau diese 16 Byte | ✅ | `test_partial_signature_at_end_is_not_a_match` |
| FR-007 | Byteoffset gespeichert | ✅ | `test_signature_at_first_rom_candidate` |
| FR-008 | ohne Treffer keine Position | ✅ | `test_no_signature_returns_no_match`, `test_too_small_file_returns_no_match` |
| FR-009 | Anteil 0…1 an der Dateigröße | ✅ | `dv::test_marker_position_is_proportional_and_bounded` |
| FR-010 | rote Linie bei Treffer | ✅ | `mw::test_opening_dhd_with_cmd_hd_signature_shows_red_marker` |
| FR-011 | Linie proportional | ✅ | `dv::test_marker_position_is_proportional_and_bounded` |
| FR-012 | Neuberechnung bei Größenänderung | ✅ | `mw::test_cmd_hd_marker_follows_window_resize` |
| FR-013 | keine Linie ohne Treffer | ✅ | `mw::test_file_without_signature_shows_no_marker`, `mw::test_unreadable_file_keeps_disk_row_without_marker` |
| FR-014 | Position beim Schließen zurückgesetzt | ✅ | `mw::test_opening_dhd_with_cmd_hd_signature_shows_red_marker` |
| FR-015 | übrige Darstellung unverändert | ✅ | Tests aus Spec 004/005 laufen weiter |
| FR-016 | keine Partitionen auswerten | ↪ 007 | seit Spec 007 wird die Partitionstabelle gelesen |
| SC-001 | erster gültiger Kandidat gefunden | ✅ | wie FR-001; echt für alle Startblöcke: `test_real_images.py::test_signature_lies_at_the_start_block` |
| SC-002 | ohne Signatur kein Absturz, keine Linie | ✅ | `test_no_signature_or_missing_file_has_no_further_ones`, `mw::test_unreadable_file_keeps_disk_row_without_marker` |
| SC-003 | 50 % → Mitte | ✅ | `dv::test_marker_position_is_proportional_and_bounded` |
| SC-004 | 25 % → Viertel | ✅ | `dv::test_marker_position_is_proportional_and_bounded` |
| SC-005 | Linie bleibt bei zwei Fenstergrößen | ✅ | `mw::test_cmd_hd_marker_follows_window_resize` |
| SC-006 | keine Linie nach Schließen/ungültig | ✅ | wie FR-013 und FR-014 |
| SC-007 | keine Partitionen aus der Signatursuche | ↪ 007 | siehe FR-016 |

## 007 – Partitionstabelle lesen (`tests/test_partition_table.py`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | Start der CMD-HD als Grundlage | ✅ | `test_find_table_location_uses_e6_e7_cmd_sectors` |
| FR-002 | Konfigurationsblock auswerten | ✅ | `test_find_table_location_uses_e6_e7_cmd_sectors` |
| FR-003 | `$E6-$E7` MSB, CMD-Sektoren | ✅ | `test_find_table_location_uses_e6_e7_cmd_sectors`, `test_unit_helpers_keep_scsi_blocks_and_cmd_sectors_separate` |
| FR-004 | Tabellenposition gespeichert | ✅ | `test_find_table_location_uses_e6_e7_cmd_sectors` |
| FR-005 | verkettete 256-Byte-Sektoren | ✅ | `test_chained_table_reads_all_sectors_in_order` |
| FR-006 | 8 Einträge à 32 Byte | ✅ | `test_chained_table_reads_all_sectors_in_order` (Nummern 0, 1, 8, 255) |
| FR-007 | Verkettung über die ersten zwei Byte | ✅ | `test_chained_table_reads_all_sectors_in_order`, `test_invalid_links_are_rejected` |
| FR-008 | Ende bei fehlender gültiger Verkettung | ✅ | `test_invalid_links_are_rejected`, `test_cyclic_table_is_rejected_without_loop` |
| FR-009 | Reihenfolge bleibt erhalten | ✅ | `test_chained_table_reads_all_sectors_in_order` |
| FR-010 | Typ, Name, Start, Größe, Rohdaten | ✅ | `test_valid_table_reads_system_and_native_partitions` |
| FR-011 | dokumentierte Einheiten | ✅ | `test_valid_table_reads_system_and_native_partitions`, `test_unit_helpers_keep_scsi_blocks_and_cmd_sectors_separate` |
| FR-012 | Partition 0 = Systempartition | ✅ | `test_valid_table_reads_system_and_native_partitions`, `test_only_slot_zero_can_be_system_partition`, `test_system_partition_must_start_at_cmd_hd_start` |
| FR-013 | ungültige/außerhalb liegende Einträge verwerfen | ↪ 009 | Einträge hinter dem Dateiende bleiben seit Spec 009 erhalten; leere Einträge: `test_empty_entries_do_not_receive_partition_ids`; unbekannte Typen bleiben: `test_unknown_partition_type_is_preserved_as_unbekannt` |
| FR-014 | bei Fehler keine Teilliste | ✅ | `test_invalid_chain_keeps_read_sectors_and_stop_offset`, `test_unexpected_end_of_file_keeps_stop_offset`, `test_remnants_are_dropped_when_the_table_is_invalid`; seit Spec 017 bleiben die gelesenen Sektoren für das Log erhalten, die Partitionsliste ist leer |
| FR-015 | bei Fehler bleibt die Darstellung | ✅ | `mw::test_damaged_partition_table_keeps_marker_and_disk_row` |
| FR-016 | keine Grafik, Datei unverändert | ↪ 008, 010 | Darstellung seit Spec 008/010; unverändert: Datei wird nur lesend geöffnet |
| SC-001 | Position korrekt aus `$E6-$E7` | ✅ | wie FR-003; ungültige Position: `test_out_of_file_table_location_is_rejected`, `test_file_ending_inside_the_configuration_block_has_no_table_location` |
| SC-002 | alle verketteten Sektoren in Reihenfolge | ✅ | wie FR-005; echt: `test_real_images.py::test_remnants_in_two_following_sectors_are_checked_in` (`folgesektoren`) |
| SC-003 | Partition 0 gekennzeichnet | ✅ | wie FR-012 |
| SC-004 | Felder stimmen mit den Bytes | ✅ | `test_valid_table_reads_system_and_native_partitions`, `test_petascii_decoding_removes_a0_padding`, `test_petascii_shifted_letters_are_shown_as_lower_case`; echt gegen den C64: `test_real_images.py::test_partitions_match_the_c64` |
| SC-005 | ungültige Einträge verworfen | ✅ | `test_only_slot_zero_can_be_system_partition`, `test_system_partition_must_start_at_cmd_hd_start` |
| SC-006 | keine Teilliste bei Dateiende/Schleife/Verkettung | ✅ | wie FR-014 |
| SC-007 | Darstellung bleibt bei Fehlern | ✅ | wie FR-015; dazu die Mutationstests aus Spec 025 |

## 009 – Partitionsnummer und Partitionen hinter dem Dateiende (`tests/test_partition_table.py`, `mw`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | Spalte zeigt Partitionsnummer | ✅ | `test_chained_table_reads_all_sectors_in_order`, `mw::test_real_alle_typen_table_matches_c64_partition_list` |
| FR-002 | leere Einträge verschieben keine Nummern | ✅ | `test_partition_number_follows_slot_after_deleted_entry` |
| FR-003 | Systempartition hat Nummer 0 | ✅ | `test_valid_table_reads_system_and_native_partitions` |
| FR-004 | nicht verwerfen wegen Dateiende | ✅ | `test_partition_ending_beyond_file_is_kept_and_logged`, `test_truncated_image_like_empty_x64sc_keeps_all_partitions` |
| FR-005 | Hinweis mit Partitionsnummer protokolliert | ↪ 017, 028 | Python-Logging: `test_partition_ending_beyond_file_is_kept_and_logged`; für den Nutzer seit Spec 017 im Analyse-Log, seit Spec 028 je Datenträger (`partition_placements`) |
| FR-006 | übrige Regeln aus 007 gelten | ✅ | Tests aus Spec 007 laufen weiter |
| FR-007 | interne ID nicht mehr angezeigt | ✅ | `mw::test_real_alle_typen_table_matches_c64_partition_list` |
| FR-008 | Spalten und Anzeige aus 008 bleiben | ✅ | Tests aus Spec 008 laufen weiter |
| FR-009 | `drive56.dhd` eingecheckt | ↪ 024 | `drive56.dhd` ist am 16.12.2026 gelöscht und durch den Nachbau `viele_luns` ersetzt |
| FR-010 | Tests gegen `drive56` und `empty_x64sc_` | ↪ 021, 024 | ersetzt durch `mw::test_real_viele_luns_table_matches_c64_partition_list`, `test_real_viele_luns_matches_c64_partition_list` und `hinter_dateiende` (`mw::test_real_last_partition_beyond_file_end_is_marked_as_truncated`) |
| SC-001 | `drive56`: 2 Zeilen wie Referenz | ↪ 024 | wie FR-010 |
| SC-002 | `empty_x64sc_`: 4 Zeilen wie Referenz | ↪ 021 | wie FR-010 |
| SC-003 | keine gültige Partition fehlt | ✅ | `test_truncated_image_like_empty_x64sc_keeps_all_partitions`, `test_real_images.py::test_partitions_match_the_c64` (alle echten Abbilder gegen `$=P`) |
| SC-004 | bestehende Tests angepasst und grün | ✅ | ganze Testsuite grün |

## 008 – Partitionstabelle als Tabellenansicht (`tests/test_partition_table_view.py`, `mw`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | Tabelle oberhalb der Grafik | ✅ | `test_main_window_places_partition_table_above_disk_view` |
| FR-002 | alle gültigen Einträge angezeigt | ✅ | `mw::test_real_alle_typen_table_matches_c64_partition_list`, `mw::test_real_viele_luns_table_matches_c64_partition_list` |
| FR-003 | sechs Spalten | ✅ | `test_partition_table_has_fixed_readonly_columns_and_original_order` |
| FR-004 | Reihenfolge aus den internen Daten | ✅ | `test_partition_table_has_fixed_readonly_columns_and_original_order` |
| FR-005 | Systempartition gekennzeichnet | ✅ | `test_partition_table_has_fixed_readonly_columns_and_original_order` |
| FR-006 | nur sie als System gekennzeichnet | ✅ | `test_partition_table_has_fixed_readonly_columns_and_original_order` |
| FR-007 | Füllen beim Öffnen | ✅ | `mw::test_partition_table_follows_open_close_and_replacement` |
| FR-008 | Leeren beim Schließen | ✅ | `mw::test_partition_table_follows_open_close_and_replacement`, `test_partition_table_clears_and_replaces_rows` |
| FR-009 | Änderungen nach Aktualisierung sichtbar | ✅ | `test_partition_table_clears_and_replaces_rows` |
| FR-010 | nur Anzeige | ✅ | `mw::test_partition_table_is_display_only_apart_from_row_selection` (keine Bearbeitung) |
| FR-011 | sortierbar vorbereitet, keine Sortierung | ◐ | „keine Sortierung“ geprüft (`isSortingEnabled` ist aus); „vorbereitet“ ist nicht prüfbar |
| FR-012 | interne ID als Datenbasis | ✅ | `test_user_row_click_emits_partition_id`, `test_select_partition_id_selects_row_without_emitting` |
| FR-013 | keine Auswahl, Sortierung, Kontextmenü … | ↪ 010 | Zeilenauswahl seit Spec 010 FR-018; der Rest bleibt verboten: `mw::test_partition_table_is_display_only_apart_from_row_selection` |
| FR-014 | ungültige Einträge nicht angezeigt | ✅ | `test_partition_table_is_empty_for_missing_partitions`; seit Spec 029 erscheinen Reste gelöschter Partitionen als eigene Zeilen |
| FR-015 | ohne gültige Tabelle leer | ✅ | `test_partition_table_is_empty_for_missing_partitions`, `mw::test_file_without_partition_table_shows_no_blocks_and_no_legend` |
| FR-016 | Grafik und Marker unverändert | ✅ | Tests aus Spec 004–006 laufen weiter |
| SC-001 | alle Partitionen in der Tabelle | ✅ | wie FR-002 |
| SC-002 | sechs Spalten | ✅ | wie FR-003 |
| SC-003 | Partition 0 als System | ✅ | wie FR-005 |
| SC-004 | keine andere als System | ✅ | wie FR-006 |
| SC-005 | Reihenfolge stimmt | ✅ | wie FR-004 |
| SC-006 | nach Schließen leer | ✅ | wie FR-008 |
| SC-007 | keine Auswahl-/Sortierfunktion | ↪ 010 | siehe FR-013 |
| SC-008 | bei Fehlern bedienbar | ✅ | `mw::test_damaged_partition_table_keeps_marker_and_disk_row`; Mutationstests im Hauptfenster (`tests/test_mutations_gui.py`) |

## 010 – Partitionen in der Grafik (`tests/test_partition_layout.py`, `tests/test_partition_bar.py`, `mw`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | ein Block je Partition | ✅ | `test_partition_bar.py::test_bar_fills_placeholder_with_one_block_per_segment`, `test_drive56_segments_contain_leading_free_area_and_both_partitions` |
| FR-002 | Lage und Breite proportional | ✅ | `test_layout_is_proportional_without_minimum_correction`, `test_layout_matches_proportion_within_one_pixel` |
| FR-003 | Mindestbreite 6 px, keine Überlappung | ✅ | `test_small_segments_get_minimum_width_without_overlap`, `test_zero_sized_segment_still_gets_minimum_width`, `test_too_narrow_bar_splits_evenly_and_never_overflows` |
| FR-004 | Beschriftung Nummer, Name, Typ, Größe | ✅ | `test_label_lines_for_partition_free_and_truncated` |
| FR-005 | feste Farbe je Typ | ✅ | `test_colors_per_partition_type_and_free_area`, `test_type_colors_are_distinct_and_legend_has_thirteen_entries`, `test_partition_bar.py::test_blocks_are_painted_in_type_colors` |
| FR-006 | freie Bereiche als „Nicht zugeordnet“ | ✅ | `test_gaps_between_and_after_partitions_become_free_segments`, `test_no_partitions_give_one_free_segment_and_empty_file_none` |
| FR-007 | über das Dateiende: abgeschnitten, ⚠, Umrandung | ✅ | `test_empty_x64sc_last_partition_is_clipped_and_marked`, `test_partition_bar.py::test_truncated_partition_has_red_dashed_border`, `mw::test_real_last_partition_beyond_file_end_is_marked_as_truncated`; seit Spec 013/015 zusätzlich „Nicht gespeichert“ |
| FR-008 | Marker im Block seiner Position, obenauf | ✅ | `test_partition_bar.py::test_marker_lies_in_system_block_despite_minimum_widths`, `test_marker_stays_on_top_at_unchanged_position_and_lets_clicks_through`, `test_marker_pixel_is_relative_to_its_block` |
| FR-009 | ohne gültige Tabelle grau mit Marker | ✅ | `test_partition_bar.py::test_marker_without_partitions_stays_file_proportional`, `test_placeholder_keeps_grey_background_and_border` |
| FR-010 | Neuberechnung bei Größenänderung | ✅ | `test_partition_bar.py::test_bar_geometry_follows_resize` |
| FR-011 | Öffnen/Schließen/Ersetzen aktualisiert | ✅ | `mw::test_partitions_and_legend_follow_open_close_and_replacement` |
| FR-012 | Tooltip mit allen Angaben | ✅ | `test_tooltip_contains_all_details`, `test_tooltip_of_truncated_partition_mentions_file_end`, `test_partition_bar.py::test_tooltip_shows_segment_details` |
| FR-013 | Blöcke per Klick wählbar, höchstens einer | ✅ | `test_partition_bar.py::test_click_emits_segment_key_and_selection_is_highlighted` |
| FR-014 | Auswahl hervorgehoben | ✅ | `test_partition_bar.py::test_click_emits_segment_key_and_selection_is_highlighted` |
| FR-015 | Grafik ↔ Tabelle gekoppelt | ✅ | `mw::test_graphic_and_table_selection_are_linked` |
| FR-016 | freier Block hebt Tabellenauswahl auf | ✅ | `mw::test_graphic_and_table_selection_are_linked` |
| FR-017 | Esc, Schließen, Ersetzen heben Auswahl auf | ✅ | `mw::test_graphic_and_table_selection_are_linked` (Esc), `mw::test_closing_or_replacing_file_drops_selection` |
| FR-018 | Tabelle zeilenweise wählbar, sonst nichts | ✅ | `mw::test_partition_table_is_display_only_apart_from_row_selection` |
| FR-019 | keine Daten verändert | ✅ | `mw::test_partition_table_is_display_only_apart_from_row_selection`; Datei nur lesend geöffnet |
| FR-020 | fehlerhafte Daten ohne Absturz | ✅ | `test_overlapping_partition_is_clamped_without_crash`, `test_partition_starting_behind_file_end_is_not_drawn`; Mutationstests aus Spec 025 |
| FR-021 | Farblegende mit allen Typen | ↪ 012, 013, 015, 016 | Legende hat inzwischen 13 Einträge in zwei Zeilen: `test_type_colors_are_distinct_and_legend_has_thirteen_entries`, `test_legend_has_partition_row_and_area_row` |
| SC-001 | ein Block je Partition (Testdateien) | ✅ | wie FR-001; die Testdateien `drive56`/`empty_x64sc_` sind durch nachgebaute Segmentdaten im Test ersetzt |
| SC-002 | Abweichung höchstens 1 px | ✅ | `test_layout_matches_proportion_within_one_pixel` |
| SC-003 | keine Überlappung, auch schmal | ✅ | `test_too_narrow_bar_splits_evenly_and_never_overflows` |
| SC-004 | Partition 3 von `empty_x64sc_` mit Warnung | ↪ 021 | `test_empty_x64sc_last_partition_is_clipped_and_marked` (nachgebaut); echt: `hinter_dateiende` in `mw::test_real_last_partition_beyond_file_end_is_marked_as_truncated` |
| SC-005 | ein konsistent markiertes Element | ✅ | `mw::test_graphic_and_table_selection_are_linked` |
| SC-006 | nach Esc/Schließen/Ersetzen keine Auswahl | ✅ | wie FR-017 |
| SC-007 | Marker im Block der Systempartition | ✅ | `test_partition_bar.py::test_marker_lies_in_system_block_despite_minimum_widths` |
| SC-008 | Tabellenzeile in 5 s gefunden | 👁 | Bedienbarkeit; die Kopplung selbst ist durch FR-015 getestet |
| SC-009 | Legende mit 10 Einträgen | ↪ 012, 013, 015 | jetzt 13 Einträge; Farben gleich den Blockfarben: `test_partition_bar.py::test_legend_swatches_of_special_areas_show_the_strip_colour` |

Befund (behoben am 17.12.2026): Der Test hieß früher `…legend_has_ten_entries`, prüfte aber 13 Einträge.

## 011 – Lesbare Tooltips (`tests/test_partition_bar.py`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | Tooltip nicht transparent | ✅ | `test_tooltip_uses_system_tooltip_colors` |
| FR-002 | Kontrast mindestens 4,5:1 | ✅ | `test_tooltip_uses_system_tooltip_colors` |
| FR-003 | Systemfarben der Tooltips | ✅ | `test_tooltip_uses_system_tooltip_colors`, `test_disk_view_stylesheets_do_not_reach_tooltip` |
| FR-004 | Inhalt und Auslösen unverändert | ✅ | Tooltip-Tests aus Spec 010 laufen weiter |
| FR-005 | übrige Darstellung unverändert | 👁 | Augenschein |
| FR-006 | automatischer Test gegen schwarzen Tooltip | ✅ | `test_tooltip_uses_system_tooltip_colors` |
| SC-001 | Kontrast ≥ 4,5:1 | ✅ | wie FR-002 |
| SC-002 | wie Standard-Tooltips | ✅ | wie FR-003 |
| SC-003 | Tests grün, sonst visuell gleich | ◐ | Tests grün; „visuell gleich“ nur durch Augenschein |

## 012 – LUN-Dateien als weitere Datenträger (`tests/test_disk_set.py`, `mw`, `dv`, `pf`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | LUN-Dateien nach VICE-Namen finden | ✅ | `test_find_lun_files_follows_vice_naming`, `test_upper_case_dhd_extension_uses_upper_case_s`, `test_lun_file_name_of_id_0_lun_0_is_the_dhd_file` |
| FR-002 | alle Dateien sperren und freigeben | ✅ | `pf::test_all_lun_files_are_locked_and_released` |
| FR-003 | Abbruch mit Dateinamen, Sperren zurück | ✅ | gesperrt: `pf::test_locked_lun_file_rolls_back_and_keeps_previous_file`, `mw::test_locked_lun_file_is_named_and_nothing_opens`; nicht lesbar: `pf::test_unreadable_lun_file_rolls_back_and_keeps_previous_file`, `mw::test_unreadable_lun_file_is_named_and_nothing_opens`, `al::test_failed_open_when_lun_file_cannot_be_read` |
| FR-004 | Dialog nur `.dhd`, Titel mit `.dhd` | ✅ | `mw::test_open_dialog_offers_only_dhd_filter`, `mw::test_locked_lun_file_is_named_and_nothing_opens` |
| FR-005 | Laufwerkstabelle lesen | ✅ | `test_read_drive_map_reads_entries_and_skips_invalid_ones`, `test_real_viele_luns_drive_map_has_55_entries` |
| FR-006 | Dateien ohne Eintrag lückenlos anhängen | ✅ | `test_layouts_take_start_from_drive_map_and_append_unlisted_files`, `test_without_drive_map_files_are_placed_gap_free` |
| FR-007 | „Datei fehlt“ mit erwartetem Namen | ✅ | `test_missing_file_in_drive_map_gets_a_row_up_to_the_next_start`, `dv::test_missing_disk_without_size_has_no_bar` |
| FR-008 | kürzere Datei: Rest „Nicht vorhanden“ | ↪ 013 | jetzt „Nicht gespeichert“: `test_shorter_and_longer_files_than_their_area` |
| FR-009 | längere Datei: „überlappt nächsten Datenträger“ | ↪ 015 | jetzt „Nicht genutzt“ / „gekürzt eingetragen“: `test_shorter_and_longer_files_than_their_area` |
| FR-010 | letzter Datenträger bis zum Partitionsende | ✅ | `test_partition_beyond_table_end_extends_the_last_disk_in_red`, `test_missing_area_and_overlay_behind_file_end` |
| FR-011 | Größe kein Vielfaches von 512 | ✅ | `test_size_not_multiple_of_512_is_noted_and_rounded_up` |
| FR-012 | eine Zeile je Datenträger, ID/LUN-Reihenfolge | ✅ | `mw::test_lun_files_appear_as_rows_in_id_lun_order` |
| FR-013 | Infobereich mit Adresse, Name, Größe, Hinweisen, Tooltip | ✅ | `dv::test_rows_show_address_name_notes_and_scroll`, `dv::test_neutral_notes_have_no_warning_sign_and_grey_text` |
| FR-014 | Ansicht scrollbar, Tabelle und Legende bleiben sichtbar | ✅ | `dv::test_rows_show_address_name_notes_and_scroll`, `mw::test_table_and_legend_stay_visible_while_the_disks_scroll` |
| FR-015 | Balkenbreite relativ zum längsten Datenträger | ✅ | `dv::test_shown_size_drives_the_maximum`, `mw::test_row_widths_follow_the_shortened_length` |
| FR-016 | Partitionen nach Blockraum zuordnen, Teile | ✅ | `test_spanning_partition_is_split_into_numbered_parts`, `test_synthetic_set_end_to_end` |
| FR-017 | Bereiche ohne Partition „Nicht zugeordnet“ | ✅ | `test_segments_of_disks_with_and_without_partitions` |
| FR-018 | „Nicht vorhanden“ rot schraffiert, wählbar, Tooltip | ✅ | `test_partition_bar.py::test_missing_area_overlay_and_part_label_are_drawn`, `test_missing_file_row_is_entirely_not_present` |
| FR-019 | Legende mit „Nicht vorhanden“ | ✅ | `test_partition_layout.py::test_type_colors_are_distinct_and_legend_has_thirteen_entries` |
| FR-020 | Marker nur auf Datenträger 0 | ✅ | `mw::test_lun_files_appear_as_rows_in_id_lun_order` |
| FR-021 | Auswahl hebt alle Teile hervor | ✅ | `mw::test_spanning_partition_selects_all_parts_and_scrolls` |
| FR-022 | Ansicht scrollt zum ersten Teil | ✅ | `mw::test_spanning_partition_selects_all_parts_and_scrolls` |
| FR-023 | Spalten „Volume“ und „Layout“ | ✅ | `test_partition_table_view.py::test_partition_table_has_fixed_readonly_columns_and_original_order`, `mw::test_real_viele_luns_set_shows_56_rows` |
| FR-024 | keine Datei verändert | ✅ | Dateien werden nur lesend geöffnet; `test_real_images.py::test_shared_set_can_be_opened_and_closed_twice` |
| FR-025 | fehlerhafte Tabellen ohne Absturz | ✅ | `test_bad_drive_map_does_not_raise`; Mutationstests aus Spec 025 |
| SC-001 | `drive56` mit 56 Zeilen | ↪ 024 | `mw::test_real_viele_luns_set_shows_56_rows`, `test_real_viele_luns_set_has_56_disks` |
| SC-002 | `drive56.dhd` allein: 55 Zeilen, 54 fehlen | ↪ 024 | `test_real_viele_luns_dhd_alone_has_a_sized_last_row`, `mw::test_viele_luns_dhd_alone_sizes_its_missing_last_row` |
| SC-003 | synthetische Sets richtig zugeordnet | ✅ | `test_synthetic_set_end_to_end` |
| SC-004 | alle Teile und eine Tabellenzeile markiert | ✅ | wie FR-021 |
| SC-005 | nach Abbruch nichts gesperrt | ✅ | `pf::test_locked_lun_file_rolls_back_and_keeps_previous_file` |
| SC-006 | 56 Dateien in höchstens 2 s | ◐ | Öffnen < 2 s: `mw::test_real_viele_luns_set_shows_56_rows`; „Scrollen flüssig“ nur durch Augenschein |
| SC-007 | `empty_x64sc_`: Partition 3 bis zum Ende, rot | ↪ 021 | `test_real_hinter_dateiende_layout`, `mw::test_real_last_partition_beyond_file_end_is_marked_as_truncated` |
| SC-008 | Datenträger einer Partition in 5 s gefunden | 👁 | Bedienbarkeit; Spalte „Volume“ und Scrollen sind getestet |

## 013 – Tabellenende und „Nicht gespeichert“ (`tests/test_disk_set.py`, `tests/test_partition_layout.py`, `tests/test_partition_bar.py`, `mw`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | Slots bis zum ersten `$FF` lesen | ✅ | `test_read_drive_map_stops_at_first_end_marker`, `test_end_marker_in_slot_55_after_55_devices` |
| FR-002 | ohne `$FF`: Hinweis „ohne Endmarke“ | ✅ | `test_drive_map_without_end_marker` |
| FR-003 | letzter Eintrag reicht bis zum Tabellenende | ✅ | `test_table_end_bounds_the_last_entry_and_unlisted_files_follow_it`, `test_real_leer_drive_map_ends_at_table_end` |
| FR-004 | fehlende letzte Datei bis zum Tabellenende | ✅ | `test_missing_last_entry_reaches_the_table_end`, `test_real_viele_luns_dhd_alone_has_a_sized_last_row` |
| FR-005 | Dateien ohne Eintrag hinter dem Tabellenende | ✅ | `test_table_end_bounds_the_last_entry_and_unlisted_files_follow_it` |
| FR-006 | Partition über das Tabellenende hinaus | ✅ | `test_partition_beyond_table_end_extends_the_last_disk_in_red` |
| FR-007 | Datei ≥ 2 Blöcke zu kurz → „Nicht gespeichert“ | ✅ | `test_shorter_and_longer_files_than_their_area`, `test_two_block_gap_is_not_stored` |
| FR-008 | „Nicht vorhanden“ nur noch für fehlende Bereiche | ✅ | `test_missing_file_row_is_entirely_not_present`, `test_missing_area_and_overlay_behind_file_end` |
| FR-009 | „Nicht gespeichert“ grau, wählbar, Tooltip | ✅ | `test_partition_bar.py::test_unstored_block_takes_a_quarter_and_is_selectable_alone`, `test_partition_bar.py::test_unstored_block_tooltip_shows_the_real_size`, `test_unstored_colour_label_and_tooltip` |
| FR-010 | Partitionsteile darin überlagert, Tooltip | ✅ | `test_partition_part_with_grey_and_red_overlay`, `test_partition_tooltip_names_the_unstored_part` |
| FR-011 | Legende mit „Nicht gespeichert“ | ✅ | `test_type_colors_are_distinct_and_legend_has_thirteen_entries` |
| FR-012 | über 25 % → auf 25 % gestaucht | ✅ | `test_unstored_area_above_a_quarter_is_shortened_to_exactly_a_quarter`, `test_several_unstored_blocks_share_one_factor`, `test_large_unstored_area_is_shortened_to_a_quarter` |
| FR-013 | übrige Blöcke linear | ✅ | `test_small_or_lone_unstored_areas_stay_linear` |
| FR-014 | Balkenbreite nach der Stauchung | ✅ | `test_layout_uses_the_shortened_weight`, `mw::test_row_widths_follow_the_shortened_length` |
| FR-015 | 1 Block zu kurz wird toleriert | ✅ | `test_one_block_gap_is_tolerated`, `test_partition_in_the_gap_block_is_drawn_normally` |
| FR-016 | 1 Block zu lang → „überlappt“ | ↪ 015 | jetzt „gekürzt eingetragen“: `test_one_block_too_long_is_shortened_too` |
| FR-017 | 55-Geräte-Grenze in keinem Text | ✅ | `test_dev_block.py::test_drive_row_texts_never_mention_a_device_limit`; übrige Texte per Suche geprüft |
| FR-018 | fehlerhafte Werte ohne Absturz | ✅ | `test_bad_drive_map_does_not_raise`, `test_end_not_behind_the_highest_start_is_unusable`; Mutationstests aus Spec 025 |
| SC-001 | `drive56.dhd` allein: letzte Zeile 112640 Blöcke | ↪ 024 | `test_real_viele_luns_dhd_alone_has_a_sized_last_row` (112640 Blöcke), `mw::test_viele_luns_dhd_alone_sizes_its_missing_last_row` |
| SC-002 | `drive56.s67` bei Block 3160064 | ↪ 024 | `test_real_viele_luns_set_has_56_disks`, `test_analysis_log.py` (Endmarke bei Block 3160064) |
| SC-003 | `empty_x64sc_`: „Nicht gespeichert“ = 25 % | ↪ 021 | `mw::test_real_image_shows_a_shortened_not_stored_area` (`hinter_dateiende`) |
| SC-004 | 1-Block-Abstand ohne, ab 2 mit Hinweis | ✅ | `test_one_block_gap_is_tolerated`, `test_two_block_gap_is_not_stored` |
| SC-005 | rot und grau in 5 s unterscheidbar | 👁 | Bedienbarkeit |
| SC-006 | Öffnen weiter höchstens 2 s | ✅ | `mw::test_real_viele_luns_set_shows_56_rows` |

## 015 – Gekürzt eingetragene Laufwerke (`tests/test_disk_set.py`, `tests/test_partition_layout.py`, `tests/test_partition_bar.py`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | Überstand als „Nicht genutzt“ | ✅ | `test_shorter_and_longer_files_than_their_area`, `test_longer_file_gets_unused_segment` |
| FR-002 | mittelgrau, Kreuzschraffur, wählbar, Tooltip | ✅ | `test_partition_bar.py::test_unused_block_is_cross_hatched_grey_and_selectable_alone`, `test_unused_segment_color_label_and_tooltip` |
| FR-003 | „Überlappt“ entfällt | ✅ | `test_shorter_and_longer_files_than_their_area` (nur `SHORTENED`) |
| FR-004 | Hinweis „gekürzt eingetragen (N Blöcke …)“ ohne ⚠ | ✅ | `test_shorter_and_longer_files_than_their_area`, `test_one_block_too_long_is_shortened_too`, `dv::test_neutral_notes_have_no_warning_sign_and_grey_text` |
| FR-005 | Partition hinter der Endmarke in der Datei | ✅ | `test_partition_behind_end_marker_inside_file_is_warned`, `test_partition_bar.py::test_partition_part_behind_drive_map_end_gets_cross_hatch_overlay`, `test_partition_tooltip_behind_drive_map_end` |
| FR-006 | hinter dem Dateiende wie 012/013 | ✅ | `test_partition_behind_end_marker_and_file_end` |
| FR-007 | Stauchung gilt auch für „Nicht genutzt“, mit ≈ | ✅ | `test_unused_segments_are_shortened_together_with_unstored`, `test_large_unused_area_is_shortened_to_a_quarter` |
| FR-008 | Legende mit „Nicht genutzt“ | ✅ | `test_type_colors_are_distinct_and_legend_has_thirteen_entries` |
| FR-009 | Zuordnung und Blockwerte unverändert | ✅ | Tests aus Spec 012/013 laufen weiter; `test_tooltip_area_lines_show_both_block_counts_on_a_disk_of_a_set` |
| FR-010 | nichts verändert, kein Absturz | ✅ | `test_area_of_length_zero_makes_the_whole_file_unused`; Mutationstests aus Spec 025 |
| SC-001 | 1, 40, 9000 Blöcke Überstand ohne „Überlappt“ | ✅ | mittlerer Datenträger: `test_overhang_of_a_middle_disk_is_unused_and_never_an_overlap` (1, 40, 9000); letzter Datenträger: `test_last_disk_shortened_by_end_marker_without_partition` (40), `test_large_unused_area_is_shortened_to_a_quarter` (9000) |
| SC-002 | Partition hinter Endmarke trägt ⚠ | ✅ | `test_partition_behind_end_marker_inside_file_is_warned`, `test_last_disk_shortened_by_end_marker_without_partition` |
| SC-003 | über 25 % → 25 % mit ≈ | ✅ | `test_large_unused_area_is_shortened_to_a_quarter` |
| SC-004 | `drive56`/`empty_x64sc_` unverändert | ↪ 021, 024 | Tests mit `viele_luns` und `hinter_dateiende` |
| SC-005 | „Nicht genutzt“ in 5 s als kein Fehler erkannt | 👁 | Bedienbarkeit; Legendentooltip aus Spec 016 |

## 016 – Zweizeilige Legende (`tests/test_partition_bar.py`, `tests/test_partition_layout.py`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | genau 2 Zeilen, 9 + 4 Einträge | ✅ | `test_legend_draws_two_rows_and_is_narrower`, `test_legend_has_partition_row_and_area_row` |
| FR-002 | 13 Einträge, Farben unverändert | ✅ | `test_legend_draws_two_rows_and_is_narrower`, `test_legend_swatches_of_special_areas_show_the_strip_colour` |
| FR-003 | keine Mindestbreite, Höhe 2 Zeilen | ✅ | `test_legend_draws_two_rows_and_is_narrower`, `test_narrow_legend_keeps_two_rows` |
| FR-004 | Tooltip nur auf den Einträgen | ✅ | `test_legend_shows_tooltip_on_entries_only`, `test_legend_entry_at_hits_swatch_and_text_only` |
| FR-005 | Bezeichnung und Beschreibung im Tooltip | ✅ | `test_legend_tooltip_names_entry_and_gives_spec_description` |
| FR-006 | nicht wählbar, kein Fokus | ✅ | `test_legend_click_does_nothing_and_takes_no_focus` |
| FR-007 | Ein-/Ausblenden unverändert | ✅ | `mw::test_partitions_and_legend_follow_open_close_and_replacement`, `mw::test_file_without_partition_table_shows_no_blocks_and_no_legend` |
| SC-001 | bei 800 px alle 13 sichtbar | ✅ | `test_legend_draws_two_rows_and_is_narrower` (Breite ≤ 800) |
| SC-002 | höchstens 65 % der alten Breite | ✅ | `test_legend_draws_two_rows_and_is_narrower` |
| SC-003 | Tooltip für alle 13 Einträge | ✅ | `test_legend_tooltip_names_entry_and_gives_spec_description`, `test_legend_shows_tooltip_on_entries_only` |
| SC-004 | Unterschiede in 10 s erklärbar | 👁 | Bedienbarkeit |

## 019 – Ziehbarer Trenner zwischen den Bereichen (`mw`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | ziehbarer Trenner | ✅ | `test_splitter_keeps_both_areas_and_has_no_upper_limit`, `test_dragging_splitter_grows_upper_area_beyond_320` |
| FR-002 | Zeigerform beim Überfahren | 👁 | Standardverhalten von `QSplitter`; kein Test |
| FR-003 | Höhen passen sich an, Summe gleich | ✅ | `test_dragging_splitter_grows_upper_area_beyond_320` |
| FR-004 | Mindesthöhen beider Bereiche | ✅ | `test_dragging_splitter_keeps_minimum_heights` |
| FR-005 | keine feste Grenze 320 px mehr | ✅ | `test_splitter_keeps_both_areas_and_has_no_upper_limit`, `test_dragging_splitter_grows_upper_area_beyond_320` |
| FR-006 | zwei getrennte Aufteilungen | ✅ | `test_split_is_remembered_per_tab_group`, `test_jump_from_analysis_log_uses_split_of_target_tab` |
| FR-007 | Startwerte wie bisher | ✅ | `test_upper_area_grows_while_analysis_is_active` |
| FR-008 | bleibt bis zum Beenden, nicht über Neustart | ✅ | `test_split_survives_reopening_but_not_a_new_window`, `test_programmatic_resizes_are_not_remembered` |
| FR-009 | übrige Funktionen unverändert | ✅ | `test_dragging_splitter_with_and_without_open_file`; übrige Tests laufen weiter |
| FR-010 | Analyse-Log nicht betroffen | — | Abgrenzung |
| SC-001 | eine Ziehbewegung genügt | ✅ | `test_dragging_splitter_grows_upper_area_beyond_320` |
| SC-002 | oben deutlich über 320 px | ✅ | `test_dragging_splitter_grows_upper_area_beyond_320` |
| SC-003 | Aufteilung je Reitergruppe gemerkt | ✅ | `test_split_is_remembered_per_tab_group` |
| SC-004 | Start wie vorher | ✅ | `test_upper_area_grows_while_analysis_is_active` |
| SC-005 | kein Bereich zu klein | ✅ | `test_dragging_splitter_keeps_minimum_heights` |

## 014 – Reiter „DevBlock“ (`tests/test_dev_block.py`, `tests/test_dev_block_view.py`, `mw`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | Reiter „Partitionen“ und „DevBlock“ | ✅ | `mw::test_upper_area_has_partition_and_devblock_tabs` |
| FR-002 | drei Bereiche, Größen mit der Maus änderbar | ✅ | `test_dev_block_view.py::test_the_three_areas_can_be_resized` |
| FR-003 | füllen, Hinweis ohne Signatur, leeren | ✅ | `mw::test_devblock_follows_open_and_close`, `mw::test_devblock_shows_hint_without_signature`, `test_show_missing_and_clear` |
| FR-004 | nur lesend, fehlerhafte Werte ohne Absturz | ✅ | `test_drive_table_is_read_only`, `test_read_config_block_rejects_short_files_and_bad_starts`; Mutationstests aus Spec 025 |
| FR-005 | Feldliste mit Gruppen und Spalten | ✅ | `test_field_tree_has_groups_and_columns`, `test_long_raw_values_are_shortened` |
| FR-006 | System-Header mit OS 0–3 | ✅ | `test_os_entries_are_decoded`, `test_empty_os_entries_are_collapsed` |
| FR-007 | Zusammenfassung der Laufwerkstabelle | ✅ | `test_summary_fields`, `test_summary_without_end_marker`, `test_summary_in_field_tree` |
| FR-008 | Geräteparameter | ✅ | `test_device_parameters_are_decoded`, `test_swap_mode` |
| FR-009 | Signatur als Text/Hex, gültig/ungültig | ✅ | `test_reserved_nonzero_and_invalid_signature_are_marked` |
| FR-010 | unbekannte und reservierte Felder | ✅ | `test_reserved_nonzero_and_invalid_signature_are_marked`, `test_every_byte_belongs_to_exactly_one_field_or_slot` |
| FR-011 | Laufwerksliste mit 56 Zeilen, 12 Spalten | ✅ | `test_drive_table_has_all_slots_and_extra_rows` |
| FR-012 | Status-Regeln | ✅ | `test_slot_status_rules`, `test_slot_55_without_end_marker`, `test_slot_states_agree_with_read_drive_map` |
| FR-013 | Ende von Slot k = Start von Slot k+1 | ✅ | `test_slot_status_rules` |
| FR-014 | Zusatzzeile „nicht in Laufwerkstabelle“ | ✅ | `test_drive_rows_link_slots_to_disks`, `test_end_marker_in_slot_0_makes_the_dhd_an_extra_row`, `test_drive_table_has_all_slots_and_extra_rows` |
| FR-015 | Dateiname und Hinweise im Tooltip | ✅ | `test_drive_table_has_all_slots_and_extra_rows`, `test_drive_rows_for_duplicates_and_invalid_slots` |
| FR-016 | Einfachauswahl, sonst nur lesend | ✅ | `test_drive_table_is_read_only` |
| FR-017 | Hex-Dump `$0400–$05FF` | ✅ | `test_hex_dump_format` |
| FR-018 | Auswahl hebt Bytes hervor und scrollt | ✅ | `test_slot_selection_highlights_its_bytes`, `test_field_selection_highlights_and_clears_drive_selection`, `test_group_selection_highlights_all_bytes`, `test_extra_row_and_no_selection_highlight_nothing` |
| FR-019 | Slot-Auswahl markiert die Infobox | ✅ | `mw::test_devblock_and_disk_rows_mark_each_other`, `test_disk_selected_only_on_user_selection` |
| FR-020 | Klick auf Infobox wählt den Slot | ✅ | `mw::test_devblock_and_disk_rows_mark_each_other`, `dv::test_click_on_information_box_marks_and_emits` |
| FR-021 | Markierung und Partitionsauswahl unabhängig | ✅ | `mw::test_devblock_and_disk_rows_mark_each_other`, `dv::test_set_disks_clears_the_marking` |
| SC-001 | `drive56.dhd`: 56 Slots, Endmarke bei 3160064 | ↪ 024 | `test_real_viele_luns_config_block`, `test_real_viele_luns_dhd_alone_rows`, `test_real_viele_luns_set_rows` |
| SC-002 | `empty_x64sc_`: Endmarke in Slot 1 | ↪ 021 | `test_real_leer_config_block` (Endmarke in Slot 1, Slots 2–55 „hinter Endmarke“) |
| SC-003 | jedes Byte zugeordnet, automatisch geprüft | ✅ | `test_every_byte_belongs_to_exactly_one_field_or_slot` |
| SC-004 | Bytes eines Slots in 5 s gefunden | 👁 | Bedienbarkeit; Hervorhebung ist getestet |
| SC-005 | Öffnen weiter höchstens 2 s | ✅ | `mw::test_real_viele_luns_set_shows_56_rows` |

## 020 – Grafik im Stil der Windows-Datenträgerverwaltung (`dv`, `tests/test_partition_bar.py`, `tests/test_partition_layout.py`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | weißer Hintergrund, Zeilen mit Trennlinie | ✅ | `dv::test_rows_are_white_adjacent_and_separated_by_a_line` |
| FR-002 | graues Infofeld, gleiche Breite | ✅ | `dv::test_information_panel_is_grey_with_a_drive_icon_before_the_title` |
| FR-003 | Laufwerkssymbol vor „Datenträger N“ | ✅ | `dv::test_information_panel_is_grey_with_a_drive_icon_before_the_title` |
| FR-004 | Markierung als Rahmen | ✅ | `dv::test_mark_disk_frames_one_row_and_scrolls` |
| FR-005 | farbige Leiste und heller Körper | ✅ | `test_partition_bar.py::test_blocks_are_painted_in_type_colors`, `test_strip_colors_follow_type_and_area` |
| FR-006 | Typfarben unverändert | ✅ | `test_colors_per_partition_type_and_free_area` |
| FR-007 | Leistenfarben der Sonderbereiche | ✅ | `test_strip_colors_follow_type_and_area`, `test_partition_bar.py::test_special_areas_have_their_strip_colour_and_keep_the_hatch` |
| FR-008 | Fuge 2 px, Mindestbreite bleibt | ✅ | `test_block_geometries_leave_a_gap_between_blocks`, `test_block_geometries_drop_the_gap_below_minimum_width` |
| FR-009 | Balkenbreite proportional | ✅ | Tests aus Spec 004/013 |
| FR-010 | Auswahl mit Raster und Rahmen | ✅ | `test_partition_bar.py::test_click_emits_segment_key_and_selection_is_highlighted` |
| FR-011 | Marker über volle Höhe, nie in einer Fuge | ✅ | `test_partition_bar.py::test_marker_is_never_drawn_in_a_gap`, `test_marker_stays_on_top_at_unchanged_position_and_lets_clicks_through` |
| FR-012 | Warnkennzeichnung bleibt | ✅ | `test_partition_bar.py::test_truncated_partition_has_red_dashed_border` |
| FR-013 | Teilschraffur im Körper | ✅ | `test_partition_bar.py::test_partial_overlay_stays_out_of_the_strip` |
| FR-014 | Tooltips über ganzem Block, nicht über Fuge | ✅ | `test_partition_bar.py::test_blocks_are_separated_by_gaps_that_select_nothing` |
| FR-015 | Legende im neuen Stil | ✅ | `test_partition_bar.py::test_legend_swatches_of_special_areas_show_the_strip_colour` |
| FR-016 | Scrollen, Fenstergröße, Trenner, Sprünge bleiben | ✅ | Tests aus Spec 005, 017, 019 laufen weiter |
| FR-017 | hell unabhängig vom Systemdesign | ↪ 041 | seit Spec 041 folgt der Grafikbereich dem System |
| FR-018 | Klick auf Fuge wählt nichts, hebt nichts auf | ✅ | `test_partition_bar.py::test_blocks_are_separated_by_gaps_that_select_nothing` |
| FR-019 | Analyse-Log nicht betroffen | — | Abgrenzung |
| FR-020 | „Keiner Partition zugeordnet“ bei „Nicht gespeichert“ | ✅ | `test_unstored_colour_label_and_tooltip` |
| SC-001 | Aufbau ohne Erklärung erkennbar | 👁 | Augenschein |
| SC-002 | bisherige Tests weiter grün | ✅ | ganze Testsuite grün |
| SC-003 | `drive56`/`empty_x64sc_` an gleichen Stellen | ↪ 024, 021 | Grafiktests mit `viele_luns` und `hinter_dateiende`; „gleiche Stellen wie vorher“ ist nicht mehr prüfbar |
| SC-004 | Leistenfarbe eindeutig der Legende zuzuordnen | ✅ | `test_strip_colors_follow_type_and_area`, `test_partition_bar.py::test_legend_swatches_of_special_areas_show_the_strip_colour` |
| SC-005 | dreizeilige Beschriftung passt | ◐ | Inhalt der drei Zeilen: `test_label_lines_for_partition_free_and_truncated`; dass sie in den Körper passt, nur durch Augenschein |

## 017 – Analyse-Log (`tests/test_analysis_log.py`, `tests/test_analysis_log_view.py`, `mw`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | dritter Reiter „Analyse“, kein Reiterwechsel beim Öffnen | ✅ | `mw::test_analysis_log_follows_open_reopen_and_close`, `mw::test_upper_area_grows_while_analysis_is_active` |
| FR-001a | Analyse 3/5, sonst höchstens 320 px | ↪ 019 | seit Spec 019 nur noch Startwerte: `mw::test_upper_area_grows_while_analysis_is_active` |
| FR-002 | Liste mit Spalten, Kopfzeile, Schaltflächen | ✅ | `test_analysis_log_view.py::test_set_log_builds_tree_and_header`, `test_analysis_log_view.py::test_expand_and_collapse_all` |
| FR-003 | neu bei jedem Öffnungsversuch, leer nach Schließen | ✅ | `mw::test_analysis_log_follows_open_reopen_and_close`, `mw::test_failed_open_replaces_log_and_keeps_open_file` |
| FR-004 | nur lesend, aus derselben Auswertung | ✅ | `test_building_the_log_reads_no_file` |
| FR-005 | Schritt „Datei prüfen“ | ✅ | `test_steps_of_synthetic_set`, `test_failed_open_for_wrong_extension_missing_file_and_folder` |
| FR-006 | Schritt „LUN-Dateien suchen“ | ✅ | `test_steps_of_synthetic_set` |
| FR-007 | Schritt „Dateien sperren“ | ✅ | `test_steps_of_synthetic_set`, `test_failed_open_when_lun_file_is_locked`, `test_reopening_same_file_reuses_files_and_locks` |
| FR-008 | Schritt „Signatur suchen“ | ✅ | `test_many_failed_signature_positions_are_combined`, `test_real_images.py::test_log_names_the_start_block_and_the_drive_booted` |
| FR-009 | Schritt „Konfigurationsblock lesen“ | ✅ | `test_real_leer`, `test_missing_end_marker_and_rejected_system_partition` |
| FR-010 | Schritt „Laufwerkstabelle“, ein Eintrag je Slot | ✅ | `test_real_viele_luns_dhd_alone`, `test_real_leer`, `test_missing_end_marker_and_rejected_system_partition` |
| FR-011 | Schritt „Partitionstabelle lesen“ | ✅ | `test_broken_partition_chain_names_stop_offset`, `test_sector_entries_add_up_to_eight`, `test_log_lists_each_remnant_with_jump_target` |
| FR-012 | Schritt „Datenträger anordnen“ | ✅ | `test_steps_of_synthetic_set`, `test_real_luns_entfernt_logs_the_removed_drive` |
| FR-013 | Schritt „Partitionen zuordnen“, Grenzfälle | ✅ | `test_real_images.py::test_luns_grenze_splits_two_partitions_at_both_boundaries`, `test_real_luns_grenze_partitions_on_a_missing_disk` |
| FR-014 | Schritt „Ergebnis“ | ✅ | `test_steps_of_synthetic_set` |
| FR-015 | übersprungene Schritte mit Grund | ✅ | `test_without_signature_steps_are_skipped`, `test_failed_open_for_wrong_extension_missing_file_and_folder` |
| FR-016 | einfache Sprache, Fachbegriffe beim ersten Auftreten erklärt | ◐ | Glossar: `test_glossary_terms_are_explained_once_at_first_use`, `test_glossary_explains_further_signature`, `test_remnant_without_name_and_glossary`; „vollständiger, verständlicher Satz“ nur durch Lesen prüfbar |
| FR-017 | technische Werte in der Spalte „Werte“ | ✅ | `test_values_stay_out_of_the_text` |
| FR-018 | Stufen mit Symbol und Farbe, Zählung im Hauptschritt | ✅ | `test_step_severity_counts_and_expansion`, `test_analysis_log_view.py::test_severity_text_colors_counts_and_initial_expansion` |
| FR-019 | jeder Hinweis der Ansichten auch im Log | ✅ | `test_every_hint_of_the_views_is_in_the_log`, `test_real_images.py::test_every_drive_hint_is_in_the_log`, `test_real_images.py::test_hint_matching_is_one_to_one`; Regel in `tests/log_coverage.py`, angewandt in den Mutationstests |
| FR-020 | Schritte mit Fehler aufgeklappt | ✅ | `test_step_severity_counts_and_expansion`, `test_analysis_log_view.py::test_severity_text_colors_counts_and_initial_expansion` |
| FR-021 | Sprung zu DevBlock | ✅ | `test_analysis_log_view.py::test_double_click_and_context_menu_emit_targets`, `mw::test_log_targets_switch_tab_and_select` |
| FR-022 | Sprung zu Partitionen | ✅ | `mw::test_log_targets_switch_tab_and_select`, `mw::test_partition_target_without_valid_table_does_nothing`, `mw::test_log_target_selects_a_remnant_row` |
| FR-023 | Sprung zur Grafik ohne Reiterwechsel | ✅ | `mw::test_log_targets_switch_tab_and_select` |
| FR-024 | Sprungziele erkennbar | ✅ | `test_analysis_log_view.py::test_entries_with_target_are_recognisable`, `test_analysis_log_view.py::test_target_labels_name_the_view`, `test_analysis_log_view.py::test_show_button_follows_selection` |
| FR-025 | „Kopieren“ und Strg+C | ✅ | `test_analysis_log_view.py::test_copy_puts_whole_log_on_clipboard`, `test_log_to_text` |
| FR-026 | „Speichern …“ als Markdown | ✅ | `test_log_to_markdown_structure`, `test_markdown_escapes_table_cells`, `test_analysis_log_view.py::test_save_to_file_writes_utf8`, `test_analysis_log_view.py::test_save_dialog_suggestion_cancel_and_error` |
| FR-027 | leeres Log: Schaltflächen aus, Hinweistext | ✅ | `test_analysis_log_view.py::test_clear_shows_empty_message_and_disables_buttons` |
| SC-001 | `drive56.dhd`: 56 Slot-Einträge, Endmarke 3160064 | ↪ 024 | `test_real_viele_luns_dhd_alone` |
| SC-002 | `empty_x64sc_`: Endmarke in Slot 1 | ↪ 021 | `test_real_leer` |
| SC-003 | jeder Hinweis der Ansichten im Log (automatisch) | ✅ | wie FR-019 |
| SC-004 | Ablauf in 2 min erklärbar | 👁 | Verständlichkeit |
| SC-005 | fehlgeschlagenes Öffnen nennt Schritt und Datei | ✅ | `test_failed_open_for_wrong_extension_missing_file_and_folder`, `test_failed_open_when_lun_file_is_locked` |
| SC-006 | Öffnen weiter höchstens 2 s | ✅ | `mw::test_real_viele_luns_set_shows_56_rows` |
| SC-007 | Kopie und Datei mit gleicher Eintragszahl | ✅ | `test_analysis_log_view.py::test_copy_puts_whole_log_on_clipboard` (Kopie = `log_to_text` des ganzen Logs, auch zugeklappt), `test_log_to_text` |

## 021 – VICE-Testdaten-Generator (`vt`, `vb`, `vc`, `tests/test_scrub.py`, `ri`)

Das Werkzeug unter `tools/vice_testdata/` hat eine eigene Abdeckung von **82 %** (17.12.2026, vorher 67 %). Gut abgedeckt sind die Teile ohne VICE: `cli.py` 100 %, `evaluate.py` 98 %, `screen.py` 97 %, `scrub.py` 97 %, `manifest.py` 96 %, `scenario.py` 95 %, `expected.py` 95 %, `build.py` 91 %, `config.py` 90 %, `hdtools.py` 69 %. Kaum abgedeckt sind die Teile, die VICE und den X-Server steuern: `monitor.py` 29 %, `session.py` 28 %, `xdisplay.py` 19 %.

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | eigenes Paket, nur Standardbibliothek | ✅ | `vt::test_tool_needs_only_the_standard_library` (Importe transitiv, auch in die Module der Anwendung), `vt::test_tool_is_not_shipped_with_the_application` |
| FR-002 | Befehle `build`, `build --all`, `scrub` | ✅ | `vc::test_module_can_be_started_with_python_m`, `vc::test_without_arguments_shows_the_help`, `vc::test_help_option_shows_the_help`, `vc::test_build_runs_the_named_scenarios_in_order`, `vc::test_build_all_runs_every_scenario`, `vc::test_scrub_writes_the_set_and_prints_the_report`; Fehlerfälle und Exit-Codes nach `contracts/cli.md` ebenfalls in `vc` (`build` mit Ersatzobjekten, `scrub` echt) |
| FR-003 | keine Testsuite startet VICE | ✅ | durch Aufbau; die Tests nutzen nur eingecheckte Abbilder |
| FR-004 | Einstellungsdatei und Umgebungsvariablen | ✅ | `vt::test_settings_defaults_and_values`, `vt::test_environment_overrides_file`, `vt::test_invalid_settings` |
| FR-005 | Voraussetzungen einzeln melden | ✅ | `vt::test_check_prerequisites_lists_every_missing_item` |
| FR-006 | Szenario je Datei | ✅ | `vt::test_valid_scenario`, `vt::test_all_scenario_files_load`, `vt::test_scenario_name_comes_from_the_file_name` |
| FR-007 | vier Szenarien der ersten Version | ✅ | `ri::test_real_images_are_checked_in` |
| FR-008 | `hinter_dateiende` ersetzt `empty_x64sc_` | ✅ | `test_disk_set.py::test_real_hinter_dateiende_layout`, `al::test_real_hinter_dateiende_names_file_and_block` |
| FR-009 | Szenariodatei vorher prüfen | ✅ | `vt::test_invalid_scenario_names_file_and_field` |
| FR-010 | VICE ohne Fenster, eigener Konfigurationsordner | 🛠 | `xdisplay.py`/`session.py` nur zu 19/28 % abgedeckt |
| FR-011 | HD-DOS installieren | ◐ | Ablauf mit nachgebautem Bildschirm: `vt::test_install_dos_sets_the_start_block`; echt 🛠 |
| FR-012 | Konfigurationsmodus per Klick | ◐ | `vt::test_click_config_mode_repeats_the_click_until_the_menu_is_open`; echt 🛠 |
| FR-013 | Klickpunkte einstellbar | ✅ | `vt::test_settings_defaults_and_values` |
| FR-014 | Abbruch mit Bildschirmfotos, wenn Modus fehlt | ◐ | `vt::test_add_drive_without_config_mode_fails_at_once`, `vt::test_remove_drive_without_config_mode_fails_at_once`; für HD-Tools selbst 🛠 |
| FR-015 | jeder Schritt mit frischem VICE | 🛠 | |
| FR-016 | auf Bildschirmausgaben warten, Zeitgrenze | ✅ | `vt::test_wait_for_polls_until_predicate`, `vt::test_wait_for_times_out_with_screen_text` |
| FR-017 | VICE beenden, Prozesse aufräumen | 🛠 | |
| FR-018 | Sollwerte aus `$=P` im C64-Speicher | ◐ | Auswerten der Liste: `vt::test_parse_basic_listing_skips_header`; Auslesen 🛠 |
| FR-019 | Sollwerte vollständig, auch über einen Bildschirm | ✅ | `vt::test_parse_basic_listing_of_full_table` |
| FR-020 | C64- und Szenariowerte getrennt | ✅ | `vt::test_expected_json_keeps_c64_and_scenario_values_apart` |
| FR-021 | Ablage `test_data/real/`, Manifest | ✅ | `vt::test_manifest_round_trip_is_byte_identical`, `ri::test_manifest_and_files_match` |
| FR-022 | HD-DOS-Code genullt | ✅ | `tests/test_scrub.py::test_scrub_generated_zeros_system_area_except_structures`, `ri::test_checked_in_image_contains_no_hd_dos` |
| FR-023 | Auswertung vor und nach dem Scrubben gleich | ✅ | `tests/test_scrub.py::test_scrub_generated_aborts_when_evaluation_changes`, `vt::test_evaluate_reflects_the_analysis_of_the_app` |
| FR-024 | Rohabbilder nie unter `test_data/` | ✅ | `vb::test_build_stores_a_new_scenario_only_at_the_end` (unter `test_data/real/` liegen danach nur Manifest, Abbild und Sollwerte; das Rohabbild bleibt im Arbeitsordner), `vb::test_build_without_vice_reports_unchanged_for_the_checked_in_scenario` |
| FR-025 | Dateien erst nach Erfolg ersetzt | ✅ | `vb::test_failed_build_leaves_the_checked_in_files_unchanged` (Fehler in jedem Schritt von der Installation bis zum Packen: Dateien byte-gleich, Diagnose geschrieben), `vb::test_interrupted_build_stops_vice_and_leaves_the_files_unchanged`, `vb::test_build_stores_a_new_scenario_only_at_the_end` |
| FR-025a | erneutes Erzeugen byte-identisch | ◐ | Scrubben: `tests/test_scrub.py::test_scrub_generated_twice_is_identical`; Sollwerte: `vt::test_build_expected_reproduces_checked_in_values`; Ablage ohne VICE: `vb::test_build_without_vice_reports_unchanged_for_the_checked_in_scenario`, `vb::test_changed_image_is_stored_with_the_differing_ranges`, `vb::test_same_image_with_changed_expected_values_keeps_the_creation_date`; dass VICE selbst gleiche Abbilder liefert, nur im ganzen Lauf 🛠 (`build --all` am 16.12.2026: alle `UNVERÄNDERT`) |
| FR-026 | `scrub` für Community-Abbilder samt LUN-Dateien | ✅ | `tests/test_scrub.py::test_scrub_community_on_copy_of_real_set`, `tests/test_scrub.py::test_scrub_community_zeros_lun_files_completely`, `tests/test_scrub.py::test_scrub_community_twice_is_identical` |
| FR-027 | `scrub` bricht ohne Signatur bzw. bei Überschreiben ab | ✅ | `tests/test_scrub.py::test_scrub_community_refusals_write_nothing`, `tests/test_scrub.py::test_keep_list_without_signature_fails` |
| FR-027a | Test an einer Kopie von `drive56.dhd` | ↪ 024 | jetzt an `luns_grenze`: `tests/test_scrub.py::test_scrub_community_on_copy_of_real_set` |
| FR-028 | Test-Hilfe entpackt nach `tmp_path` | ✅ | Fixture `real_image`; `ri::test_unpack_checks_the_hash`, `ri::test_unpack_writes_large_images_sparse` |
| FR-029 | Partitionen gegen Sollwerte, je Szenario | ✅ | `ri::test_partitions_match_the_c64` |
| FR-029a | Strukturen erkannt, Log ohne Fehler | ✅ | `ri::test_structures_are_recognised_and_log_is_clean` |
| FR-030 | SHA-256 und Nullbereiche geprüft | ✅ | `ri::test_manifest_and_files_match`, `vt::test_verify_entry_checks_hash_size_and_zero_ranges` |
| FR-031 | keine Skips wegen `empty_x64sc_` | ✅ | Testsuite ohne solche Skips |
| FR-032 | `drive56`-Tests vorerst übersprungen | ↪ 024 | abgelöst |
| FR-033 | README | 👁 | Dokumentation vorhanden |
| FR-034 | offene Punkte aktualisiert | — | Dokumentation |
| FR-035 | Auswertung unverändert | — | Abgrenzung |
| SC-001 | `build --all` (4 Szenarien) ≤ 10 min | 🛠 | 542 s am 15.12.2026; inzwischen 18 Szenarien in 23 min (16.12.2026) |
| SC-002 | frischer Klon ohne Skips | ✅ | Testsuite ohne Skips wegen Testdaten |
| SC-003 | Partitionen gleich den C64-Sollwerten | ✅ | `ri::test_partitions_match_the_c64` |
| SC-004 | Nullbereiche und Prüfsummen | ✅ | wie FR-030 |
| SC-005 | Abbilder ≤ 1 MB, Entpacken ≤ 5 s | ↪ 023, 024 | Grenzen je Szenario statt Gesamtgrenze (023 SC-005, 024 SC-005); je Szenario ≤ 1 MiB (LUN-Sätze ≤ 2 MiB): `ri::test_checked_in_files_of_a_scenario_stay_small`; die Gesamtgrenze (heute 357 KB für alle 18 Abbildsätze) und die 5 s fürs Entpacken überwacht bewusst kein Test |
| SC-006 | keine Prozesse nach `build` | 🛠 | |
| SC-007 | fehlgeschlagener Klick wird erkannt | ◐ | wie FR-014 |
| SC-008 | gescrubbtes Community-Abbild zeigt dasselbe | ✅ | `tests/test_scrub.py::test_scrub_community_on_copy_of_real_set` |
| SC-009 | erstes Szenario in 30 min nach README | 👁 | |
| SC-010 | zwei Läufe ändern nichts | 🛠 | `build --all` am 16.12.2026: alle `UNVERÄNDERT` |

## 022 – Gelöschte Partitionen im Generator (`vt`, `ri`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | Schritte „anlegen“/„löschen“ | ✅ | `vt::test_steps_scenario_plays_the_steps` |
| FR-002 | alte Szenariodateien bleiben gültig | ✅ | `vt::test_partition_file_is_a_sequence_of_create_steps`, `vt::test_all_scenario_files_load` |
| FR-003 | Schritte beim Laden prüfen | ✅ | `vt::test_invalid_steps_name_file_step_and_reason`, `vt::test_deleting_again_keeps_the_latest_name` |
| FR-004 | Löschen über HD-Tools mit Prüfung | ✅ | `vt::test_delete_partition_selects_checks_and_confirms`, `vt::test_delete_partition_answers_n_when_the_name_differs` |
| FR-005 | Schritte in Reihenfolge mit Fortschritt | ✅ | Reihenfolge: `vt::test_steps_scenario_plays_the_steps`; Ausgabe mit Art, Nummer, Name, Dauer und Fortschritt: `vt::test_every_step_is_reported_with_kind_number_name_duration_and_progress`, `vt::test_duration_text_switches_to_minutes` |
| FR-006 | nach Hänger beim selben Schritt weiter | ✅ | `vt::test_run_steps_continues_with_the_same_step_after_a_hang`, `vt::test_run_steps_gives_up_after_too_many_hangs`, `vt::test_run_steps_does_not_restart_after_other_errors` |
| FR-007 | Sollwerte mit Schritten und Resten | ✅ | `vt::test_expected_json_lists_steps_and_deleted_entries_only_for_step_scenarios` |
| FR-008 | `$=P` gegen den Endzustand prüfen | ✅ | `vt::test_missing_or_extra_compares_with_the_final_state`, `vt::test_missing_or_extra_partitions_are_reported` |
| FR-009 | Szenario `geloescht` | ✅ | `ri::test_an_image_with_deleted_partitions_is_checked_in` |
| FR-010 | gescrubbt und abgelegt | ✅ | `ri::test_manifest_and_files_match` |
| FR-011 | Tests: Liste wie `$=P`, Reste, keine Lücke | ✅ | `ri::test_deleted_entries_remain_as_empty_entries_with_their_name`, `ri::test_occupied_partitions_are_contiguous_without_overlap`, `ri::test_geloescht_keeps_a_remnant_inside_a_moved_partition` |
| FR-012 | Log ohne Fehler, Reste gezählt | ✅ | `ri::test_log_lists_deleted_entries_separately`, `ri::test_structures_are_recognised_and_log_is_clean` |
| FR-013 | alte Szenarien `UNVERÄNDERT` | 🛠 | |
| FR-014 | README | 👁 | |
| SC-001 | `geloescht` ≤ 2 min | 🛠 | ca. 40 s |
| SC-002 | `build --all` ≤ 12 min | 🛠 | einmal knapp verfehlt (799 s), siehe offener Punkt zu `volle_tabelle` |
| SC-003 | zweiter Lauf `UNVERÄNDERT` | 🛠 | |
| SC-004 | Tests ohne VICE, keine Skips | ✅ | |
| SC-005 | mindestens zwei Reste, einer in verschobener Partition | ✅ | `ri::test_geloescht_keeps_a_remnant_inside_a_moved_partition` |

## 023 – Plattengrößen und Startversatz im Generator (`vt`, `ri`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | Plattengröße unter/über 32 MiB | ✅ | `vt::test_disk_size_sets_the_vice_fixed_size`, `vt::test_disk_blocks_uses_disk_size_if_set` |
| FR-002 | Szenarien `klein` und `gross` | ✅ | `ri::test_small_and_large_disks_are_checked_in` |
| FR-003 | Partition über 32 MiB bei `gross` | ✅ | `ri::test_disk_ends_at_the_file_size_without_overlap` |
| FR-003a | Plattengröße reicht für den Startblock | ✅ | `vt::test_invalid_start_block_names_file_field_and_reason` |
| FR-004 | Tests je Größen-Szenario | ✅ | `ri::test_disk_ends_at_the_file_size_without_overlap`, `al::test_real_klein_has_no_not_stored_area` |
| FR-005 | optionaler Startblock | ✅ | `vt::test_valid_start_block`, `vt::test_start_block_works_with_steps` |
| FR-006 | Startblock prüfen | ✅ | `vt::test_invalid_start_block_names_file_field_and_reason` |
| FR-007 | Startblock bei `create sys` eingeben | ✅ | `vt::test_install_dos_sets_the_start_block`; Booten danach 🛠 |
| FR-008 | Startblock < 384 und > 384 | ✅ | `ri::test_images_with_other_start_blocks_are_checked_in` |
| FR-009 | Scrubben mit dem tatsächlichen X | ✅ | `tests/test_scrub.py::test_keep_list_of_synthetic_image_at_x0`, `tests/test_scrub.py::test_keep_list_of_real_image_at_x384` |
| FR-010 | Sollwerte mit Startblock, Signatur bei X | ✅ | `vt::test_expected_json_has_start_block_only_if_the_scenario_sets_it`, `ri::test_signature_lies_at_the_start_block` |
| FR-011 | Reste in zwei Folgesektoren | ✅ | `vt::test_folgesektoren_leaves_remnants_in_two_following_sectors`, `ri::test_remnants_in_two_following_sectors_are_checked_in` |
| FR-012 | leere Einträge je Sektor im Log | ✅ | `al::test_sector_entries_add_up_to_eight`, `al::test_log_lists_remnants_of_following_sectors` |
| FR-013 | HD-Tools sonst unverändert bedient | — | Abgrenzung |
| FR-014 | gescrubbt und abgelegt | ✅ | `ri::test_manifest_and_files_match` |
| FR-015 | alte Szenarien `UNVERÄNDERT` | 🛠 | |
| FR-016 | Log ohne Fehler für neue Abbilder | ✅ | `ri::test_structures_are_recognised_and_log_is_clean`, `ri::test_log_names_the_start_block_and_the_drive_booted` |
| FR-017 | README, offene Punkte | 👁 | |
| SC-001 | ein Befehl je Szenario | 🛠 | |
| SC-002 | zweiter Lauf `UNVERÄNDERT` | 🛠 | |
| SC-003 | ≥ 3 Plattengrößen, ≥ 3 Startblöcke | ✅ | `ri::test_small_and_large_disks_are_checked_in`, `ri::test_images_with_other_start_blocks_are_checked_in` |
| SC-004 | ohne VICE, keine Skips, Laufzeit | ◐ | ohne VICE und Skips ✅; die Laufzeitgrenze überwacht kein Test (Testsuite heute 32 s) |
| SC-005 | Dateien ≤ 1 MiB | ✅ | `ri::test_checked_in_files_of_a_scenario_stay_small` (jede Datei ≤ 1 MiB; größte heute `gross.dhd.xz` mit 39 KB) |
| SC-006 | Zählung an ≥ 3 Sektoren | ✅ | `al::test_log_lists_remnants_of_following_sectors` |

## 024 – Mehrere Laufwerke im Generator (`vt`, `ri`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | Vorversuch vor der Umsetzung | — | Vorgehen; dokumentiert in `specs/024-vice-mehrere-luns/research.md` |
| FR-002 | Ergebnis dokumentiert | — | Dokumentation |
| FR-003 | weitere Laufwerke im Szenario | ✅ | `vt::test_valid_drives_keep_their_order`, `vt::test_scenario_without_drives_has_none` |
| FR-004 | Laufwerke prüfen | ✅ | `vt::test_invalid_drive_names_file_field_and_reason`, `vt::test_drive_must_be_a_list`, `vt::test_at_most_54_further_drives_in_the_table` |
| FR-005 | LUN-Dateien mit VICE-Namen | ✅ | `vt::test_add_drives_lays_out_one_file_per_pass_in_scenario_order` |
| FR-006 | LUN-Datei außerhalb der Tabelle | ✅ | `ri::test_an_image_with_55_drives_in_mixed_order_is_checked_in` (`viele_luns.s67`) |
| FR-007 | Manifest und Fixture mit mehreren Dateien | ✅ | `vt::test_manifest_with_lun_files_round_trip_is_byte_identical`, `vt::test_verify_entry_checks_every_lun_file`, `ri::test_unpack_writes_dhd_and_lun_files_side_by_side`, `ri::test_unpack_checks_the_hash_of_every_lun_file` |
| FR-008 | Scrubben auf allen Dateien | ✅ | `tests/test_scrub.py::test_scrub_community_zeros_lun_files_completely` |
| FR-009 | alte Szenarien unverändert | ◐ | Manifest: `vt::test_entry_without_lun_files_writes_no_key`; ganzer Lauf 🛠 |
| FR-010 | Szenario mit Partition über eine Grenze | ✅ | `ri::test_a_partition_crosses_a_drive_boundary`, `ri::test_luns_grenze_splits_two_partitions_at_both_boundaries` |
| FR-011 | Nachbau von `drive56` | ✅ | `ri::test_an_image_with_55_drives_in_mixed_order_is_checked_in` |
| FR-011a | Erwartungen der `drive56`-Tests übernommen | ✅ | `mw::test_real_viele_luns_set_shows_56_rows`, `test_disk_set.py::test_real_viele_luns_set_has_56_disks`, `test_disk_set.py::test_real_viele_luns_dhd_alone_has_a_sized_last_row` |
| FR-012 | Löschfehler-Szenario | ✅ | `ri::test_luns_loeschfehler_keeps_the_table_from_before_the_delete`, `ri::test_luns_loeschen_moves_partitions_from_another_drive`, `vt::test_delete_fails_keeps_the_partitions_from_before_the_delete` |
| FR-013 | Tests je neuem Abbild | ✅ | `ri::test_drives_lie_in_table_order`, `ri::test_every_drive_hint_is_in_the_log`, `ri::test_missing_lun_file_is_shown_as_missing` |
| FR-014 | `drive56`-Skips abgelöst | ✅ | keine Skips mehr |
| FR-015 | `lun_fixtures.py` gegen echtes Abbild | ✅ | `ri::test_lun_fixture_writes_the_same_drive_table_as_hd_dos` |
| FR-016 | Analyse-Log bei Bedarf angepasst | — | keine Änderung nötig gewesen |
| FR-017 | README | 👁 | |
| SC-001 | Vorversuch vor dem Code | — | Vorgehen |
| SC-002 | keine Skips wegen Testdaten | ✅ | |
| SC-003 | Abdeckung: IDs/LUNs, Grenze, LUN außerhalb | ✅ | `ri::test_images_with_several_drives_are_checked_in` |
| SC-004 | ein Befehl, zweiter Lauf `UNVERÄNDERT` | 🛠 | |
| SC-005 | ≤ 2 MiB je Szenario | ✅ | `ri::test_checked_in_files_of_a_scenario_stay_small` (größter Satz heute `viele_luns` mit 256 KB) |
| SC-006 | Testsuite ≤ 30 s langsamer, ≤ 500 MB beim Entpacken | ◐ | Entpacken dünnbesetzt: `ri::test_unpack_writes_large_images_sparse`; Grenzen selbst nicht überwacht |

## 025 – Mutationstests (`tests/test_mutations.py`, `tests/test_mutations_gui.py`, `tests/mutations.py`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | Beschädigungen nur als Kopien in `tmp_path` | ✅ | `test_prepare_never_writes_into_test_data` |
| FR-002 | fester Katalog mit Namen | ✅ | `test_catalog_is_complete` |
| FR-003 | alle geforderten Arten abgedeckt | ✅ | `test_catalog_is_complete` (alle `KINDS`) |
| FR-004 | systematischer Byte-Durchlauf | ✅ | `test_byte_sweep_never_fails`, `test_sweep_values_are_three_distinct_changes` |
| FR-005 | deterministisch | ✅ | `test_sweep_values_are_three_distinct_changes`; Katalog mit festen Werten |
| FR-006 | ganze Auswertungskette ohne Ausnahme | ✅ | `test_mutation`, `test_byte_sweep_never_fails` |
| FR-007 | erwarteter Schritt, Ergebnis, Stufe | ✅ | `test_mutation` |
| FR-008 | Abdeckungsregel je Beschädigung | ✅ | `test_mutation` (Regel aus `tests/log_coverage.py`) |
| FR-009 | Originale ohne Fehler | ✅ | `test_originals_have_no_errors` |
| FR-009a | Stichprobe im Hauptfenster | ✅ | `test_mutations_gui.py::test_gui_sample`; Umfang 5–8: `test_catalog_is_complete` |
| FR-010 | Befunde behoben oder als offener Punkt | ✅ | Befunde in `specs/025-mutationstests/research.md`; B1b, B2, B7 seither mit Spec 028/029 erledigt, B6 offen |
| FR-011 | Nachbildungen mitgezogen | ✅ | `vt::test_evaluate_reflects_the_analysis_of_the_app` |
| FR-012 | Befunde in der Recherche | — | Dokumentation |
| FR-013 | ohne VICE und Netzwerk | ✅ | durch Aufbau |
| FR-014 | große Sätze nicht ganz kopieren | ✅ | `test_dhd_only_copies_only_the_dhd_file` |
| FR-015 | offene Punkte aktualisiert | — | Dokumentation |
| SC-001 | ≥ 40 Beschädigungen, ≥ 4 Abbilder, ein Satz | ✅ | `test_catalog_is_complete` |
| SC-002 | keine Ausnahme, begrenzte Zeit | ✅ | `test_mutation` (mit Zeitmessung), `test_byte_sweep_never_fails` |
| SC-003 | jeder Hinweis im Log | ✅ | `test_mutation` |
| SC-004 | Testsuite ≤ 15 s langsamer | ◐ | nicht überwacht; heute dauert die ganze Suite 32 s |
| SC-005 | Schwächen behoben oder eingetragen | ✅ | siehe FR-010 |
| SC-006 | `test_data/` danach byte-gleich | ✅ | `test_prepare_never_writes_into_test_data` |

## 026 – Altes System unter einem neuen (`vt`, `ri`, `tests/test_dhd_analysis.py`, `al`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | Vorversuch | — | `specs/026-vice-altes-system/research.md` |
| FR-002 | Ergebnis dokumentiert | — | Dokumentation |
| FR-003 | mehrere Installationen im Szenario | ✅ | `vt::test_installation_steps_are_played`, `vt::test_scenario_without_installations_has_none` |
| FR-003a | Installationsmodus über das Menü | ✅ | `vt::test_click_install_mode_uses_its_own_menu_item`, `vt::test_install_item_default_and_environment` |
| FR-003b | Sollwerte vom fertigen Abbild | ✅ | `vt::test_compose_scenario_shows_the_partitions_of_the_lower_installation`, `vt::test_reinstall_with_expected_error_shows_no_partitions`, `vt::test_reinstall_without_error_shows_the_partitions_of_the_new_installation` |
| FR-004 | alte Szenarien gültig | ✅ | `vt::test_all_scenario_files_load`; Lauf `UNVERÄNDERT` 🛠 |
| FR-005 | Installationen prüfen | ✅ | `vt::test_invalid_installations_name_file_field_and_reason`, `vt::test_invalid_reinstall_options`, `vt::test_clear_below_false_needs_a_start_block_above_zero`, `vt::test_install_mode_without_installations_is_an_error` |
| FR-006 | Scrubben erhält beide Systeme | ✅ | `vt::test_keep_list_keeps_the_structures_of_both_systems`, `vt::test_keep_list_without_readable_upper_table_keeps_its_config_block`, `vt::test_scrub_zeroes_up_to_the_end_of_the_upper_system`, `vt::test_scrub_without_valid_system_partition_uses_144_blocks` |
| FR-007 | Szenario `altes_system` | ✅ | `ri::test_altes_system_shows_the_lower_system`, `vt::test_compose_takes_the_lower_part_from_the_first_image`, `vt::test_compose_refuses_partitions_reaching_the_upper_system` |
| FR-007a | Szenario `neuinstallation_abgebrochen` | ✅ | `ri::test_neuinstallation_abgebrochen_shows_the_old_system_without_partitions`, `vt::test_install_dos_answers_n_when_the_area_below_is_kept`, `vt::test_install_dos_accepts_the_expected_error`, `vt::test_install_dos_rejects_an_unexpected_ending` |
| FR-008 | Szenario `start_max` | ✅ | `ri::test_start_max_has_the_signature_at_the_upper_limit` |
| FR-009 | niedrigste Signatur wird ausgewertet | ✅ | `tests/test_dhd_analysis.py::test_first_signature_is_chosen_and_further_ones_are_listed`, `ri::test_altes_system_shows_the_lower_system` |
| FR-010 | Log nennt gefundene und gewählte Signatur | ✅ | `al::test_further_signature_is_a_hint_in_the_signature_step`, `al::test_several_further_signatures_and_plural`, `al::test_single_position_behind_the_hit_uses_singular`, `al::test_no_position_behind_the_hit_no_summary`, `al::test_glossary_explains_further_signature` |
| FR-011 | Suche bis zum Dateiende, Hinweis „weitere Signatur“ | ✅ | `tests/test_dhd_analysis.py::test_signature_at_the_last_position_is_found`, `test_disk_set.py::test_further_signature_note_on_the_dhd_file`, `test_disk_set.py::test_one_note_per_further_signature`, `ri::test_further_signatures_only_from_installations` |
| FR-012 | Tests je neuem Abbild | ✅ | `ri::test_structures_are_recognised_and_log_is_clean`, `ri::test_partitions_match_the_c64` |
| FR-013 | README, offene Punkte | 👁 | |
| SC-001 | Vorversuch zuerst | — | Vorgehen |
| SC-002 | `altes_system` gleich `$=P` | ✅ | `ri::test_altes_system_shows_the_lower_system`, `ri::test_partitions_match_the_c64` |
| SC-003 | ein Befehl, `UNVERÄNDERT` | 🛠 | |
| SC-004 | ≤ 1 MiB | ✅ | `ri::test_checked_in_files_of_a_scenario_stay_small` |
| SC-005 | Testsuite ≤ 10 s langsamer | ◐ | nicht überwacht |
| SC-006 | offene Punkte abgehakt | — | erledigt |

## 027 – Laufwerk entfernen im Generator (`vt`, `ri`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | Vorversuch | — | `specs/027-vice-laufwerk-entfernen/research.md` |
| FR-002 | Ergebnis dokumentiert | — | Dokumentation |
| FR-003 | Schritt „Laufwerk entfernen“ | ✅ | `vt::test_remove_drive_entries_in_file_order`, `vt::test_remove_drive_selects_the_slot_and_returns_the_table`, `vt::test_remove_drive_moves_across_columns`, `vt::test_remove_drives_one_pass_per_entry_with_the_current_slot` |
| FR-004 | Datei bleibt im Satz; Fall ohne Datei per Kopie | ✅ | `ri::test_luns_entfernt_shows_the_removed_drive_behind_the_others`, `ri::test_luns_entfernt_without_the_removed_file` |
| FR-005 | Tabelle aus „add drive“ als Sollwert | ✅ | `vt::test_expected_drive_order_and_values_with_removals`, `vt::test_remove_drives_stops_when_the_table_differs` |
| FR-006 | `$=P` vom fertigen Satz | ✅ | `ri::test_partitions_match_the_c64` |
| FR-007 | Schritt beim Laden prüfen | ✅ | `vt::test_invalid_remove_drive_names_file_field_and_reason`, `vt::test_remove_drive_not_with_installations`, `vt::test_remove_drive_never_selects_the_system_drive`, `vt::test_remove_drive_refuses_another_drive` |
| FR-008 | alte Szenarien unverändert | ✅ | `vt::test_checked_in_expected_values_have_no_removed_drives_except_luns_entfernt`, `vt::test_all_scenario_files_load_and_only_luns_entfernt_removes`; Lauf 🛠 |
| FR-009 | Szenario mit entferntem mittleren Laufwerk | ✅ | `ri::test_luns_entfernt_shows_the_removed_drive_behind_the_others` |
| FR-010 | Scrubben, Manifest, Entpacken | ✅ | `ri::test_manifest_and_files_match` |
| FR-011 | Log-Tests mit neuem Abbild | ✅ | `al::test_real_luns_entfernt_logs_the_removed_drive`, `al::test_real_luns_entfernt_without_the_removed_file` |
| FR-012 | Fehler der Anwendung als Bugfix | — | keiner aufgetreten; Befunde gingen in Spec 028 |
| FR-013 | Tests für das neue Abbild | ✅ | wie FR-004, FR-011 |
| FR-014 | README, offene Punkte | 👁 | |
| SC-001 | Vorversuch zuerst | — | Vorgehen |
| SC-002 | ein Befehl, `UNVERÄNDERT` | 🛠 | |
| SC-003 | übrige 17 Szenarien unverändert | 🛠 | `build --all` am 16.12.2026 |
| SC-004 | Laufwerke und Partitionen 100 % gleich, Abdeckung | ✅ | `ri::test_partitions_match_the_c64`, `ri::test_every_drive_hint_is_in_the_log` |
| SC-005 | ≤ 1 MiB | ✅ | `ri::test_checked_in_files_of_a_scenario_stay_small` (Sätze mit LUN-Dateien ≤ 2 MiB nach 024 SC-005) |
| SC-006 | Testsuite ≤ 5 s langsamer | ◐ | nicht überwacht |
| SC-007 | offene Punkte aktualisiert | — | erledigt |

## 028 – Lage der Partitionen je Datenträger (`tests/test_disk_set.py`, `al`, `mw`, `tests/test_mutations.py`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | Teile ohne passende Daten erkennen, Gründe (a)–(d) | ✅ | `test_reason_texts`, `test_behind_the_end_of_a_shortened_file_in_the_middle`, `test_behind_all_files_without_end_marker`, `test_missing_disk_in_the_middle_and_at_the_end`, `test_disk_outside_the_drive_map_is_unreachable_and_framed`, `test_behind_the_table_end_inside_the_last_file` |
| FR-002 | je Datenträger, gleich wie die Grafik | ✅ | `test_segments_carry_the_sentences_of_their_partition`, `test_no_reasons_for_empty_partitions_gaps_and_partial_blocks` |
| FR-003 | genau ein Hinweis mit allen Gründen, Datei und Block | ✅ | `test_several_reasons_are_sorted_by_block`, `test_neighbouring_missing_disks_are_merged`, `test_overlapping_partitions_keep_their_own_reasons` |
| FR-004 | im Log mit Stufe Hinweis und Sprungziel | ✅ | `al::test_real_hinter_dateiende_names_file_and_block`, `al::test_real_luns_grenze_partitions_on_a_missing_disk`, `al::test_real_luns_entfernt_logs_the_removed_drive` |
| FR-005 | Tooltip zeigt dieselben Gründe | ✅ | `test_partition_layout.py::test_tooltip_shows_the_placement_reasons_instead_of_the_general_notes`, `test_real_tooltip_without_s10_uses_both_block_counts`, `mw::test_real_luns_entfernt_frames_unreachable_parts_with_the_log_sentence` |
| FR-006 | alle Gründe Stufe Hinweis | ✅ | `al::test_real_luns_grenze_partitions_on_a_missing_disk` |
| FR-007 | keine Hinweise ohne Grund; echte Abbilder unverändert | ✅ | `test_placements_are_empty_without_partitions`, `test_no_reasons_for_empty_partitions_gaps_and_partial_blocks`, `test_real_placements`, `ri::test_structures_are_recognised_and_log_is_clean` |
| FR-008 | neue Fachbegriffe im Glossar | ✅ | Begriff „nicht erreichbar“; `al::test_glossary_terms_are_explained_once_at_first_use` |
| FR-009 | Abdeckungsregel für Lagehinweise | ✅ | `tests/log_coverage.py` (`partition_placements`), angewandt in `test_mutations.py::test_mutation` und `al::test_every_hint_of_the_views_is_in_the_log` |
| FR-010 | Nachbildungen mitgezogen | ✅ | `vt::test_evaluate_reflects_the_analysis_of_the_app` |
| FR-011 | Fälle an echten Abbildern und Mutationen | ✅ | `test_real_placements`, `al::test_real_luns_grenze_partitions_on_a_missing_disk`, Katalogeinträge `luns_grenze-dhd-halbiert`, `luns_grenze-s10-fehlt`, `luns_grenze-s01-fehlt` in `test_mutations.py::test_mutation` |
| FR-012 | Sollwerte konsistent | ✅ | `vt::test_build_expected_reproduces_checked_in_values` |
| FR-013 | offene Punkte aktualisiert | — | erledigt |
| SC-001 | genau ein Hinweis je betroffener Partition | ✅ | wie FR-009 und FR-011 |
| SC-002 | übrige echte Abbilder unverändert | ✅ | `ri::test_structures_are_recognised_and_log_is_clean`, `ri::test_hint_matching_is_one_to_one` |
| SC-003 | fehlender Datenträger Mitte/Ende gleichartig | ✅ | `test_missing_disk_in_the_middle_and_at_the_end` |
| SC-004 | Hinweis nennt Datei und Block | ✅ | `test_reason_texts`, `al::test_real_hinter_dateiende_names_file_and_block` |
| SC-005 | Mutationen ohne Absturz, ≤ 5 s langsamer | ◐ | Mutationen ✅; Laufzeitgrenze nicht überwacht |

## 029 – Reste gelöschter Partitionen (`tests/test_partition_table.py`, `tests/test_partition_table_view.py`, `al`, `mw`, `tests/test_partition_bar.py`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | leer / Rest / Partition unterscheiden | ✅ | `test_entry_decision_tells_empty_entries_from_remnants`, `test_entry_decision_slot_zero_ignores_the_chain_bytes`, `test_read_partition_table_collects_remnants_separately` |
| FR-002 | Reste zählen nicht als Partitionen | ✅ | `test_read_partition_table_collects_remnants_separately`, `ri::test_occupied_partitions_are_contiguous_without_overlap` |
| FR-003 | eigene Zeilen „gelöscht“, abgesetzt | ✅ | `test_partition_table_view.py::test_remnant_rows_follow_the_partitions_by_number`, `test_partition_table_view.py::test_remnant_rows_are_italic_dimmed_and_explained`, `mw::test_geloescht_shows_remnant_rows_behind_the_partitions` |
| FR-004 | Auswahl zeigt früheren Bereich gestrichelt | ✅ | `mw::test_selecting_a_remnant_outlines_its_former_area`, `mw::test_remnant_across_a_drive_boundary_outlines_two_rows`, `mw::test_remnant_of_size_zero_draws_no_outline`, `test_partition_bar.py::test_outline_spans_several_blocks_and_the_gaps_between`, `test_partition_bar.py::test_outline_is_painted_and_keeps_clicks_and_tooltips`, `test_disk_set.py::test_deleted_range_across_a_disk_boundary` |
| FR-005 | Log-Eintrag je Rest mit Sprungziel | ✅ | `al::test_log_lists_each_remnant_with_jump_target`, `al::test_log_lists_remnants_of_following_sectors`, `al::test_remnant_before_an_invalid_link_is_named_but_not_shown` |
| FR-006 | Glossarbegriff | ✅ | `al::test_remnant_without_name_and_glossary` |
| FR-007 | Hinweis „0 Blöcke“ | ✅ | `al::test_partition_of_size_zero_gets_a_hint`, `al::test_remnant_of_size_zero_and_real_images_have_no_zero_hint` |
| FR-008 | Abdeckungsregel für Reste | ✅ | `tests/log_coverage.py`, angewandt in `test_mutations.py::test_mutation` |
| FR-009 | Nachbildungen mitgezogen | ✅ | `vt::test_evaluate_reflects_the_analysis_of_the_app` |
| FR-010 | Reste an echten Abbildern gegen Sollwerte | ✅ | `ri::test_remnants_of_every_real_image`, `ri::test_remnants_match_the_deleted_entries_of_the_scenario` |
| FR-011 | Katalogeintrag `groesse-null` umgestellt | ✅ | `test_mutations.py::test_mutation` |
| FR-012 | Sollwerte konsistent | ✅ | `vt::test_build_expected_reproduces_checked_in_values` |
| FR-013 | offene Punkte aktualisiert | — | erledigt |
| SC-001 | angezeigte Reste = Einträge mit Typ `00` und Inhalt | ✅ | wie FR-010 |
| SC-002 | echte Partitionen unverändert | ✅ | `ri::test_structures_are_recognised_and_log_is_clean`, `ri::test_partitions_match_the_c64` |
| SC-003 | ein Log-Eintrag je gezeigtem Rest | ✅ | wie FR-008 |
| SC-004 | Reste auf einen Blick erkennbar | 👁 | Darstellung getestet (FR-003), Erkennbarkeit nur durch Augenschein |
| SC-005 | ≤ 5 s langsamer, Mutationen ohne Absturz | ◐ | Mutationen ✅; Laufzeitgrenze nicht überwacht |

## 030 – Mutationstests am Code (`tools/mutation.py`, `tests/test_mutation_tool.py`, `tests/test_mutmut_isolation.py`, `tests/test_snapshots.py`)

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | Werkzeug fest in den Entwicklungsabhängigkeiten | ✅ | `tests/test_requirements_lock.py` (mutmut steht mit Obergrenze in `pyproject.toml` und genau in `requirements-lock.txt`) |
| FR-002 | ein Befehl für den Lauf | ✅ | `test_mutation_tool.py::test_mutmut_runs_with_the_same_python_and_gets_the_patterns`, `test_mutation_tool.py::test_main_passes_the_patterns` |
| FR-003 | nicht Teil von `tools.check` | ✅ | `test_mutation_tool.py::test_the_check_command_does_not_run_mutmut` |
| FR-004 | Lauf ändert keine eingecheckten Dateien, Arbeitsordner ignoriert | ◐ | `test_mutmut_isolation.py` (Temp-Ordner je Sitzung), `test_real_images.py` (`copy_sparse` schreibt nie nach `test_data/`); `git status` nach dem Lauf von Hand geprüft (research.md „Ergebnis“) |
| FR-005 | Zusammenfassung je Modul | ✅ | `test_mutation_tool.py::test_counts_per_module_and_exit_code_zero_when_all_are_killed`, `test_mutation_tool.py::test_survivors_are_listed_and_give_exit_code_one`, `test_mutation_tool.py::test_with_patterns_only_the_selected_mutants_count` |
| FR-006 | jeder Überlebende getötet oder begründet ausgenommen | ◐ | Ergebnis des Laufs (research.md „Ergebnis“); kein automatischer Test, der Lauf dauert gut 10 Minuten |
| FR-007 | Ausnahmen mit Begründung im Code | ✅ | `test_mutation_tool.py::test_every_exclusion_in_the_mutated_modules_has_a_reason`, `test_mutation_tool.py::test_an_exclusion_needs_the_line_form_with_a_reason` |
| FR-008 | echte Fehler behoben oder als offener Punkt | — | keine gefunden (research.md „Befunde“) |
| FR-009 | Dokumentation | — | `docs/MUTATIONSTESTS.md` |
| FR-010 | Ergebnis in den offenen Punkten | — | erledigt |
| FR-011 | Analyse-Log nicht betroffen | — | keine Änderung an der Auswertung; alle Tests von `al` unverändert grün |
| FR-012 | weitere Module später | — | Konfiguration `[tool.mutmut] only_mutate` |
| SC-001 | 0 nicht ausgenommene Überlebende | ◐ | wie FR-006 |
| SC-002 | höchstens 5 % Ausnahmen je Modul | ◐ | 7 Zeilen insgesamt; die Zahl der Ausnahmen zeigt die Zusammenfassung |
| SC-003 | ein Befehl nach der Doku | 👁 | `docs/MUTATIONSTESTS.md`, README |
| SC-004 | Lauf ≤ 30 min | ◐ | 612 s am 17.12.2026; nicht überwacht |
| SC-005 | `tools.check` ≤ 5 s langsamer | ◐ | 35,8 s statt 35,3 s; nicht überwacht |
| SC-006 | `git status` sauber nach dem Lauf | ◐ | wie FR-004 |

## 032 – „Über“-Fenster (`tests/test_about_info.py`, `tests/test_about_dialog.py`, `mw`)

Testnamen mit `ai::` stehen in `tests/test_about_info.py`, mit `ad::` in `tests/test_about_dialog.py`.

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | Menü „Hilfe“ nach „Datei“ mit beiden Einträgen | ✅ | `test_help_menu_follows_file_menu_with_about_entries_without_shortcuts` |
| FR-001a | „Über Qt“ öffnet das Fenster von Qt | ✅ | `test_about_qt_action_shows_the_qt_dialog` |
| FR-002 | Titel, Name, Version, Beschreibung, Copyright, Lizenz | ✅ | `ad::test_dialog_has_title_two_tabs_and_starts_on_about`, `ad::test_about_tab_shows_texts_from_the_contract` |
| FR-003 | Version aus der Installation | ✅ | `ai::test_application_version_comes_from_the_installed_package`, `ai::test_application_version_is_unknown_without_package_metadata`, `ad::test_version_shows_unknown_without_package_metadata` |
| FR-003a | zwei Reiter, „Über“ beim Öffnen | ✅ | `ad::test_dialog_has_title_two_tabs_and_starts_on_about` |
| FR-003b | technische Angaben und „Kopieren“ | ✅ | `ai::test_system_info_reads_the_running_versions`, `ai::test_copy_text_has_name_and_version_first_then_one_detail_per_line`, `ad::test_copy_button_puts_the_details_on_the_clipboard` |
| FR-004 | Lizenzliste mit vollständigen Texten | ✅ | `ai::test_license_notices_order_and_fields`, `ai::test_mit_text_equals_repository_license`, `ai::test_gnu_license_texts_are_unchanged`, `ad::test_license_list_shows_one_row_per_notice`, `ad::test_changing_the_selection_replaces_name_link_and_text` |
| FR-005 | Texte ohne Netz lesbar | ✅ | `ai::test_license_text_is_available_for_every_notice` (Paketdaten unter `src/cmd_partitionscout/licenses/`) |
| FR-006 | modal; „Schließen“, Escape, Schließen-Symbol | ◐ | `ad::test_close_button_and_escape_close_the_dialog`; das Schließen-Symbol der Titelleiste nur von Hand (quickstart.md) |
| FR-007 | Zustand des Hauptfensters unverändert | ✅ | `test_about_dialogs_leave_the_open_file_and_views_unchanged`, `test_about_action_opens_a_new_about_dialog_each_time` |
| FR-008 | Analyse-Log unverändert | ✅ | `test_about_dialogs_leave_the_open_file_and_views_unchanged` (Log vor und nach dem Öffnen gleich); keine Änderung an `analysis_log/`, alle Tests von `al` und die Vergleichsdateien unverändert |
| FR-009 | Texte deutsch | ✅ | `ad::test_about_tab_shows_texts_from_the_contract` (Sollwerte aus contracts/about-dialog.md); „Über Qt“ ist als einzige Ausnahme englisch |
| FR-010 | keine Tastenkürzel, Rollen für macOS | ✅ | `test_help_menu_follows_file_menu_with_about_entries_without_shortcuts` |
| FR-011 | Links im Browser, ohne Browser kein Hängen | ◐ | `ad::test_changing_the_selection_replaces_name_link_and_text` (`openExternalLinks`); Verhalten ohne Netz nur von Hand (quickstart.md) |
| SC-001 | zwei Klicks, unter 1 s | ✅ | `ad::test_dialog_opens_in_under_one_second`; zwei Klicks: Menü „Hilfe“, Eintrag |
| SC-002 | Version stimmt | ✅ | `ai::test_application_version_comes_from_the_installed_package` |
| SC-003 | jede Fremdsoftware mit Lizenztext | ✅ | `ai::test_license_notices_order_and_fields`, `ai::test_license_text_is_available_for_every_notice` |
| SC-004 | Zustand nach dem Schließen unverändert | ✅ | `test_about_dialogs_leave_the_open_file_and_views_unchanged` |

## 041 – Dunkler Grafikbereich (`tests/test_graphic_colors.py`, `tests/test_partition_bar.py`, `tests/test_disk_view.py`, `mw`)

Testnamen mit `gc::` stehen in `tests/test_graphic_colors.py`, mit `pb::` in `tests/test_partition_bar.py`, mit `dv::` in `tests/test_disk_view.py`.

| ID | Anforderung (kurz) | Status | Test / Anmerkung |
|---|---|---|---|
| FR-001 | dunkel bzw. hell nach dem System, auch leer | ✅ | `dv::test_empty_view_and_rows_are_dark_in_a_dark_theme`, `dv::test_view_created_dark_becomes_light_and_new_rows_follow` |
| FR-002 | gleiche Entscheidung wie Tabellen und Legende | ✅ | `test_theme_change_keeps_the_open_file_and_reaches_all_views` |
| FR-003 | Flächen dunkel, Schrift hell, Linien erkennbar | ✅ | `dv::test_empty_view_and_rows_are_dark_in_a_dark_theme`, `dv::test_information_panel_is_readable_in_both_themes` |
| FR-004 | Typfarben gleich | ✅ | `pb::test_type_strips_keep_their_colour_on_a_dark_body` |
| FR-005 | Leisten und Schraffuren der Sonderbereiche | ✅ | `pb::test_special_areas_and_legend_share_the_dark_colours`, `pb::test_overlays_and_outlines_are_drawn_in_dark_colours` |
| FR-006 | Warnrand, Marker, Umrandung, Symbol, Hinweise | ✅ | `pb::test_overlays_and_outlines_are_drawn_in_dark_colours`, `dv::test_notes_marker_icon_and_mark_are_visible_in_a_dark_theme` |
| FR-007 | Hervorhebungsfarbe des Systems | ✅ | `dv::test_theme_change_recolours_the_view_and_keeps_its_state`, `dv::test_no_widget_of_the_disk_view_has_a_style_sheet` |
| FR-008 | Legende wie die Blöcke | ✅ | `pb::test_special_areas_and_legend_share_the_dark_colours` |
| FR-009 | Tooltips in Systemfarben | ✅ | `pb::test_disk_view_stylesheets_do_not_reach_tooltip`, `pb::test_tooltip_uses_system_tooltip_colors` |
| FR-010, FR-011 | Mindestkontraste | ✅ | `gc::test_dark_colours_have_enough_contrast`, `gc::test_type_colours_stand_out_from_the_dark_body` |
| FR-012 | Wechsel sofort, beide Richtungen, mehrfach | ✅ | `dv::test_theme_change_recolours_the_view_and_keeps_its_state` |
| FR-013 | Zustand bleibt, keine neue Auswertung | ✅ | wie FR-012, dazu `test_theme_change_keeps_the_open_file_and_reaches_all_views` |
| FR-014 | heller Modus unverändert | ✅ | `gc::test_light_colours_are_unchanged`; Bildvergleich vor und nach dem Umbau am 23.12.2026: 0 abweichende Pixel in 7 Bildern |
| FR-015 | Aufbau und Bedienung unverändert | ✅ | Tests aus Spec 010 bis 029 laufen weiter |
| FR-016 | Analyse-Log nicht betroffen | ✅ | `test_theme_change_keeps_the_open_file_and_reaches_all_views`; Vergleichsdateien unverändert |
| FR-017, FR-018 | Tests und Dokumente | 👁 | dieser Abschnitt |
| SC-001 | keine helle Hintergrundfläche | ✅ | wie FR-001 |
| SC-002 | Kontraste zu 100 % | ✅ | wie FR-010 |
| SC-003 | hell bildgleich | ◐ | wie FR-014; der Bildvergleich läuft nicht dauerhaft |
| SC-004 | Wechsel unter 1 s, Zustand bleibt | ◐ | Zustand wie FR-012; Dauer nicht überwacht |
| SC-005 | Handtest Linux und Windows 11 | 👁 | `quickstart.md` |
