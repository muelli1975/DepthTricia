# DepthTricia 1.1 · Entwicklungsstand

[Programmordner, Dokumentation und Prüfablauf](docs/standards/Gestaltungs-und-Bedienstandard_0.18.md#programmordner-und-projektstruktur)

Maßgeblich ist der [gemeinsame Gestaltungs- und Bedienstandard 0.18](docs/standards/Gestaltungs-und-Bedienstandard_0.18.md). Er enthält die Regeln für Ausgabeprofile, Abstände, Bedienhilfen, Vorschau und Fensterstart. Die folgenden Nachweise sind versionsgebunden.

## Geltungsbereich und Nachweise

- [Startgeschwindigkeit und Bedienbarkeit](docs/standards/Gestaltungs-und-Bedienstandard_0.18.md#startgeschwindigkeit-und-bedienbarkeit) gelten für die Paketprüfung. Für alle geöffneten Menüs gilt [Variante A](docs/standards/Gestaltungs-und-Bedienstandard_0.18.md#native-menüs-variante-a). Die Regeln für die getrennte [Eingabe und Ausgabe](docs/standards/Gestaltungs-und-Bedienstandard_0.18.md#eingabe-und-ausgabe) und [ExifTool und Bildmetadaten](docs/standards/Gestaltungs-und-Bedienstandard_0.18.md#exiftool-und-bildmetadaten) bleiben bestehen. Fassung 0.16 legt die beiden Varianten für [Status und Fortschritt](docs/standards/Gestaltungs-und-Bedienstandard_0.18.md#status-und-fortschritt) fest. Fassung 0.15 ergänzt die [Rückmeldung direkt am Auslöser](docs/standards/Gestaltungs-und-Bedienstandard_0.18.md#rückmeldung-direkt-am-auslöser). Weiterhin gelten die Regeln für den [sichtbaren Tastaturfokus](docs/standards/Gestaltungs-und-Bedienstandard_0.18.md#sichtbarer-tastaturfokus) und die [Sicherheitsabfrage beim Zurücksetzen](docs/standards/Gestaltungs-und-Bedienstandard_0.18.md#sicherheitsabfrage-beim-zurücksetzen). Der Tk-Baustein 0.18 bündelt Menüfarben und Auswahlzeichen.

- Die [lokale Normfassung 0.18](docs/standards/Gestaltungs-und-Bedienstandard_0.18.md) entspricht dem festen Stand in StereoFine (Commit `78209c7eee2a6316dc1345de2f730cd257e7cc18`). Die Git-Dateikennung lautet `7f51aba5e1a486b8cf0d0396dcc9bd83e749d094`. Der Abgleich funktioniert ohne Netzwerk.
- Die Konstante `STANDARD` in [`ui_standard.py`](src/depthtricia/ui_standard.py) nennt die Fassung des gemeinsamen Tk-Bausteins. Für Kopfzeilen und das Anwendungsfenster ist der jeweilige Aufrufer zuständig.
- Der lokale CustomTkinter-Adapter in [`src/depthtricia/ui_ctk.py`](src/depthtricia/ui_ctk.py) setzt die Interaktion für zusammengesetzte Felder um. Die lokale Prüfsumme in `tests/test_ui_standard.py` erfasst seine programmspezifische Fassung.
- Die Windows-Messung 0.5 prüft in der Messfassung zusätzliche interne Zustände. Die reguläre Fassung wird von außen auf Fensterstart, Bedienung und Schließen geprüft. Maßgeblich sind die tatsächlich ausgeführten Fälle mit Archivprüfsumme. Eine bestandene Quellprüfung lässt noch keine Aussage über den Paketstart zu.
- `python tests/test_ui_actions.py` prüft Normkopie, Baustein, Pflichtaktionen und Gegenproben. Bei einer neuen Fassung Referenz, lokale Kopie und Prüfwerte gemeinsam aktualisieren. Vor dem Austausch die unten aufgeführten Besonderheiten am Programm nachprüfen.

## Besonderheiten und Prüffälle

Start und laufender Abbruch haben getrennte Buttons. Preseteditor und Downloadbestätigung bleiben neutral. Bei Platzmangel scrollen nur die drei Spalten.

## Zuständigkeiten bei der Bedienung

Die Maße sind logische Pixel vor der Skalierung. Die Anwendung steuert den Auftrag und sperrt die jeweils unzulässige Aktion. Der Adapter in `ui_ctk.py` zeichnet die Zustände anhand von `ui_standard.colors`. Die Tastaturbindung `Standard04Keys` liegt vor den Klassenbindungen. Beim Halten einer Taste darf keine zweite Aktion entstehen.

| Steuerelement in `gui.py` | Aktion und Maße | Sperre und Ausnahme |
| --- | --- | --- |
| `start_button` | `start_processing` mit Rolle `start`, 130 × 42 | Während der Verarbeitung gesperrt |
| `cancel_button` | `cancel_processing` mit Rolle `danger`, 130 × 42 | Nur bei laufendem Auftrag aktiv. Nach dem Abbruchsignal gesperrt |
| Temporäre Dateien löschen | `clear_temp_files` mit Rolle `danger` | Eigene Bestätigung. Schließen des Dialogs erhält die Dateien |
| Mehrfachauswahl | 24 × 24 für das Kästchen, Beschriftung ebenfalls anklickbar | Leertaste schaltet den Wert. Tab und Umschalt+Tab überspringen unsichtbare und gesperrte Steuerelemente |
| Dialogschaltflächen | Der Dialog bestimmt Text, Breite und den eigenen Rückgabewert | Ein lokaler Abbruch beendet nur den Dialog |

Für Aktionsbuttons Leertaste, Eingabe und Eingabe am Nummernblock prüfen. Eine gesperrte Schaltfläche darf weder auf Klick noch auf Tastendruck reagieren. Bei kleiner Höhe muss die Tastaturnavigation das gewählte Feld in den sichtbaren Bereich der jeweiligen Spalte holen. Die Aktionszeile bleibt stehen.


Die beiden Kopfzeilen bei geringem Platz und die einzeilige Darstellung mit ausreichender Breite in beiden Sprachen prüfen. Die eingeklappten Werte im Preseteditor müssen nach dem Speichern beim erneuten Öffnen erhalten bleiben.

## Prüfung der Dialoge und Pakete

Vor dem Einblenden müssen Dialogtasten dieselben Maße anfordern wie im sichtbaren Fenster. Die Tasten der Hauptanwendung verwenden die gemeinsame Tastatursteuerung. Eigenständig geöffnete Dialoge behalten die lokale Steuerung.

Für den Vergleich der Reaktionszeiten und des Speicherbedarfs unter Windows gilt `[response-test] LAUFNUMMER SHA256`. Die Prüfsumme gehört zur ZIP-Datei der regulären Fassung. Die Prüfung vergleicht die beiden Programme auf demselben Desktop.

Mit `[inventory-test] LAUFNUMMER SHA256` lässt sich der Datei- und Lizenzvergleich für genau dieses Archiv separat wiederholen.

Beim Start der Oberfläche müssen Cache und Bildverarbeitung entladen bleiben. Der Befehl für temporäre Dateien benötigt nur den Pfad. Beim Abbrechen müssen die vorhandenen Dateien unverändert bleiben. Bei einer Verknüpfung zu einem Ordner bleibt das Ziel vollständig erhalten.

## Wartung

Die lokalen Module [ui_standard.py](src/depthtricia/ui_standard.py), [ui_ctk.py](src/depthtricia/ui_ctk.py) ermöglichen den Offline-Betrieb. [Die gemeinsamen Tests](tests/test_ui_standard.py) prüfen den festgelegten Quellstand und die Interaktion mit Tk. Für die grafischen Tests wird eine aktive Anzeige benötigt.

Änderungen an den gemeinsamen Regeln zuerst in der zentralen Referenz dokumentieren. Bei einer Übernahme die Module mit dem gemeinsamen Stand vergleichen, Prüfsummen abgleichen und die Bedienung am jeweiligen Programm prüfen.

## Abnahme vor einer Veröffentlichung

Abschnitt 9 der Referenz gilt auch für diese Fassung. Am fertigen Paket den ersten sichtbaren Fensteraufbau und wiederholt geöffnete Dialoge prüfen. Auf Deutsch und Englisch die längste mitgelieferte Auswahl geöffnet und geschlossen messen. Mit Full HD bei 100 %, 125 % und 150 % beginnen. Maus, Tab in beiden Richtungen, Eingabetasten, laufende Aufträge und Abbruch prüfen. Die automatisierten Quelltests decken nur einen Teil dieser Abnahme ab.
