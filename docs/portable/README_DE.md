# DepthTricia 1.1

[English](README_EN.md)

Aus einem Foto anhand einer geschätzten Tiefenkarte ein Stereopaar erzeugen.

## Voraussetzungen und Start

Das vollständige Paket in einen beschreibbaren Ordner entpacken. Unter Windows `DepthTricia.exe` starten. Windows x64 mit CPU oder kompatibler NVIDIA-Grafikkarte verwenden. Für die Offline-Einrichtung die passenden zusätzlichen Laufzeit- und Modellarchive neben dem entpackten Programmordner belassen.

## Erste Schritte

1. Ein Einzelbild oder einen Bildordner auswählen.
2. **Unterordner im Eingabeordner verwenden** aktivieren oder einen eigenen Ausgabeordner auswählen.
3. Ein Preset wählen. Für CPU-Berechnung **CPU** verwenden.
4. Deviation und Scheinfensterlage nach Bedarf einstellen.
5. Optional Graustufen-Anaglyphen, **Originalgröße ausgeben** oder **Tiefenkarte als PNG speichern** wählen.
6. Auf **Start** klicken.

Modell, Auflösung, Berechnungsgerät und Edge Fix bleiben neben der Presetliste sichtbar. **Abbrechen** fordert den Abbruch an; der aktuelle Verarbeitungsschritt muss gegebenenfalls zunächst beendet werden.

## Bedienung

### Stereoregler

**Deviation** bestimmt den horizontalen Tiefenumfang; Standard sind **15‰**. Die **Scheinfensterlage** verteilt diese Tiefe relativ zur Bildebene; Standard sind **100%**.

Beim zusätzlichen Rückversatz wird die gesamte Szene hinter das Scheinfenster verschoben. Dabei entstehende Randlücken werden automatisch gefüllt. Der Rückversatz ist nur bei Scheinfensterlage 100% verfügbar.

Die **Vorhänge des schwebenden Scheinfensters** maskieren Randbereiche. Nahpunktanzeige und Reglerverhalten entsprechen SplatTricia: Wertebereiche, Schrittweiten, Symmetrie und gegenseitige Sperren bleiben erhalten. Die Nahpunktanzeige beschreibt die Szene anhand von Deviation und Scheinfensterlage vor dem zusätzlichen Rückversatz und den Vorhängen.

Die automatische 2D-zu-3D-Umwandlung bleibt eine Schätzung. Gerade für Projektion sollten Tiefenwirkung, Scheinfensterlage und Bildränder visuell geprüft werden.

## Eingabe und Ausgabe

SBS in `sbs/` und optionaler Kreuzblick in `cross/` unterstützen JPEG 90 oder 95 (4:4:4), PNG und TIFF mit 8 oder 16 Bit je Kanal, AVIF und WebP. Für optionale Anaglyphen in `anaglyph/` stehen JPEG 90 oder 95 sowie PNG und TIFF mit 16 Bit zur Wahl.

Eingabe als einzelnes Foto, beispielsweise JPEG, PNG, TIFF, WebP oder AVIF. Vorhandene gleichnamige Ergebnisse können ersetzt werden. Für Varianten die Einstellungen in den Dateinamen aufnehmen oder separate Ziele verwenden.

## Modelle und Downloads

### Modelle und Presets

Presets wählen Tiefenmodell, Berechnungsgerät, Auflösung und Edge Fix gemeinsam.

| Preset | Modell | Tiefenauflösung | Berechnung |
| --- | --- | --- | --- |
| Standard | DA3 Mono Large | 1218 | Automatisch |
| CPU | DA2 Small | Modellstandard: 518 | CPU |
| Schnell | DA2 Small | Modellstandard: 518 | Automatisch |
| Ausgewogen | DA3 Mono Large | Modellstandard: 504 | Automatisch |
| Fein (experimentell) | DA3 Mono Large | 2048 | Automatisch |
| Depth Pro | Depth Pro | Nativ: intern 1536 × 1536 | Automatisch |

Alle mitgelieferten Presets verwenden Edge Fix **horizontal 2 / vertikal 1**. **Automatisch** wählt CUDA, wenn verfügbar, andernfalls die CPU. Eigene Presets speichern Modell, Berechnungsgerät, Auflösung und Edge Fix gemeinsam. Depth Anything erlaubt eigene Auflösungen von 196 bis 4096 und rundet intern auf sein 14-Pixel-Raster auf; aus 2048 wird 2058. Die interne Auflösung von Depth Pro bleibt fest.

Depth Pro verwendet die iw3-Vorverarbeitung und die native inverse Tiefenkarte, ohne diese zunächst auf die Arbeitsbildgröße zu vergrößern. Die Ausgabefotos behalten ihre gewählte Größe; bei kleinen Quellen folgt die Tiefenkartengröße dem iw3-Ablauf. Bisherige Depth-Pro-Caches werden automatisch neu berechnet. Apples originales Modell und seine Gewichte bleiben ebenso erhalten wie die modellübliche Rechengenauigkeit. **Fein** bleibt experimentell: Sehr hohe Tiefenauflösungen oder Deviationen können fehlerhafte gelernte Lückenmasken erzeugen. Auflösung, Deviation und Gerät werden nicht automatisch reduziert.

DA3 mit hoher Auflösung, Depth Pro und Inpainting in Originalgröße benötigen mehr Zeit und Speicher. Nach einem Speicherfehler werden weder Einstellungen noch Berechnungsgerät automatisch reduziert oder gewechselt.

## Einstellungen und Datenablage

Die persönlichen Einstellungen stehen in `settings.json`. Die Tiefenschätzung kann Daten in `_temp/` wiederverwenden. Die optionale Ausgabe in `depth_maps/` enthält relative Tiefenwerte als 16-Bit-PNG. Weiß bedeutet nah. Ein geändertes Modell oder Quellbild erfordert eine neue Schätzung.

## Tastenkürzel

Mit Tab und Umschalt+Tab zwischen den Bedienelementen wechseln. Die Leertaste schaltet das fokussierte Kontrollkästchen um.

## Fehlerbehebung

Bei fehlender Ausgabe zuerst den Zielpfad und den freien Speicherplatz prüfen. Bei Verarbeitungsfehlern die Hinweise in `logs/depthtricia_error.log` prüfen.

## Lizenzen und Quellen

Für den eigenen Programmcode und die eigene Dokumentation gilt die [MIT-Lizenz](LICENSE.txt). Für Komponenten und Modelle Dritter gelten deren jeweilige Bedingungen.

Lizenzhinweise im Ordner `licenses/`.

[Projektseite](https://github.com/muelli1975/DepthTricia)
