# BeamEarth

[Editor öffnen](https://looouuii.github.io/BeamnEarth/) · [A1-Testkarte herunterladen](https://github.com/LOOOUUII/BeamnEarth/releases/download/map-1/BeamEarth.zip)

Lokaler Open-Source-Prototyp für BeamNG.drive. Die mitgelieferte Strecke führt über die A1 bei Bremen und die Weser. Das erzeugte ZIP ist ein **experimentelles Level**. Es wurde außerhalb des Spiels geprüft. Laden, Fahren, Fahrzeugkollision, KI, Beleuchtung und Bildrate sind offen.

## GitHub Pages und iPhone

Die öffentliche Version liegt in docs/. Sie verwendet die statische Region und einen gerichteten Straßengraphen für die Vorschau. Die endgültige Streckenberechnung und der Export laufen auf einem Ubuntu-Runner von GitHub Actions. Bei parallelen Fahrbahnen kann die Vorschau durch unterschiedliche Entfernungsberechnung leicht abweichen.

1. Im Browser „Neu“ antippen und Wegpunkte setzen. „Verschieben“ verhindert versehentliche Punkte. Für die erste Probe die voreingestellte A1 verwenden.
2. „Mit GitHub generieren“ öffnet ein vorausgefülltes Issue. Nur der angemeldete persönliche Repository-Inhaber darf die Generierung auslösen. Titel und Inhalt unverändert absenden. Route und Ergebnis werden öffentlich. Für private Strecken den lokalen Editor verwenden.
3. Zum Kartentab zurückkehren. Die Website prüft alle 20 Sekunden den Issue-Titel über die öffentliche GitHub-API. Der Browser speichert nur den letzten Auftrag mit Route, Zeit und Zufalls-ID in localStorage. Bei einem Tabwechsel oder Neuladen wird die Abfrage fortgesetzt. Nach 30 Minuten endet die Anzeige. Eine API-Ratenbegrenzung kann sie früher verzögern. „Verfolgung beenden“ stoppt die Abfrage. Der Serverauftrag läuft weiter.
4. Über „ZIP laden“ die Datei in Safari herunterladen. Unter GitHub Releases bleibt sie öffentlich erhalten, bis der Inhaber die Vorabversion löscht. Die öffentliche Route bleibt im Issue. Der reguläre manuelle Actions-Export erzeugt weiterhin ein temporäres Artefakt.

Die Anmeldung erfolgt ausschließlich auf github.com. Es gibt keinen Browserzugriff auf Schreib-Tokens. Der Workflow map.yml nimmt nur neu eröffnete Issues des Inhabers an. Er prüft Absender, Titel, Koordinaten und Parameter und übergibt Eingaben ohne Shell-Interpolation. Nur der Exportjob erhält Schreibrechte für Issues und Releases. Der kurzlebige GITHUB_TOKEN wird von GitHub bereitgestellt. Repositories von Organisationen werden vom Inhaber-Modell nicht unterstützt.

### Veröffentlichung und Tests

Die Live-Website wird aus dem Stamm von gh-pages veröffentlicht. Nach Änderungen in web/ oder data/ die statische Ausgabe mit python pages.py LOOOUUII/BeamnEarth aktualisieren und docs/ auf main mit einchecken. Danach ./deploy.sh LOOOUUII/BeamnEarth ausführen. Das Skript aktualisiert main und überträgt den Inhalt von docs/ auf gh-pages. Ein Push nur nach main aktualisiert die Website nicht. Falls die automatische Aktivierung ausbleibt, in Settings → Pages „Deploy from a branch“ mit gh-pages und / (root) wählen.

Zum lokalen Test python -m http.server 8111 -b 127.0.0.1 starten und http://127.0.0.1:8111/docs/ öffnen. python test_pages.py prüft die Touch-Oberfläche mit Chromium. WEBKIT=1 python test_pages.py nutzt Playwright WebKit. Die Tests simulieren GitHub-Antworten und erzeugen keine öffentlichen Issues. Die öffentlichen Endpunkte sind für einzelne Aufträge gedacht. Bei vielen Statusabfragen kann GitHub die anonyme API drosseln.

## Schnellstart

Python 3.12 im entpackten Projektordner verwenden.

```sh
python -m venv .venv
# Linux oder macOS
source .venv/bin/activate
# Alternativ unter Windows PowerShell
# .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python server.py
```

[Editor öffnen](http://127.0.0.1:8080). Der Server lauscht nur lokal. Die A1 ist vorausgewählt. „Neu“ leert die Route. Start, Zwischenpunkte und Ziel durch Klick oder Antippen setzen. Ziehen verschiebt die Karte. „Verschieben“ sperrt die Punkteingabe. ↶ entfernt den letzten Punkt. Unter „Umgebung je Seite“ den beidseitigen Abstand einstellen. „ZIP generieren“ berechnet die Karte, danach „ZIP laden“. Die generierten Dateien sind bis zum Serverende abrufbar. „Route speichern“ exportiert die Eingabe für die Kommandozeile und GitHub.

```sh
python build.py route.json
python verify.py BeamEarth.zip
python profile_route.py
```

Zum Spieltest die erzeugte BeamEarth.zip direkt in den mods-Ordner des aktiven BeamNG-Benutzerordners legen. Immer nur eine Version aktiv lassen, da alle Exporte levels/beamearth verwenden. Im Freeroam nach BeamEarth suchen. Bei Problemen die Konsole und beamng.log auf Material-, TSStatic-, DAE- und Spawnfehler prüfen. Keine Basisspieldateien überschreiben.

## Geodaten und Regionen

Die Weltkarte zeigt außerhalb des lokalen Ausschnitts und bei kleinem Zoom online OSM-Standardkacheln. Sie dienen nur zur Ansicht. Die lokale Vektorkarte, das Routing und der Demoexport funktionieren nach Installation offline. Routing und Export sind auf die importierte Region beschränkt. Der gesamte Korridor muss darin liegen.

Beispiel für die Neuberechnung des mitgelieferten Ausschnitts aus dem [Geofabrik-Download](https://download.geofabrik.de/europe/germany/bremen.html) mit West, Süd, Ost, Nord in WGS84.

```sh
python prepare.py bremen-latest.osm.pbf 8.82 53.012 8.93 53.058
```

Für ein anderes Gebiet einen kleinen regionalen OSM-PBF-Auszug mit vollständigen Wegen und passenden Grenzen verwenden. Der Import ersetzt data/region.gz. Sicherung anlegen, Datenquellen in data/CREDITS.md und die Beispielpunkte in route.json aktualisieren, Server neu starten. Die Demo-Tests sind auf den Bremer Datensatz zugeschnitten. Große PBF-Dateien und große Regionen erhöhen RAM-Bedarf und Browserlast. Die Webansicht lädt alle örtlichen Vektoren auf einmal.

Höhendaten stammen standardmäßig aus [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) im Terrarium-Format. Fehlende Kacheln werden bei Bedarf über HTTPS geladen und lokal gespeichert. Die Bodenauflösung der Kacheln bei Bremen beträgt rund 11,5 m pro Pixel, das Quellmodell kann gröber sein. Ein Ausgaberaster von 2 m erzeugt keine neuen Messwerte. Für höher aufgelöstes Gelände ein rechtmäßig nutzbares DGM als data/dem.tif hinterlegen, erstes Band in Metern, gültiges CRS und NoData-Wert, volle Abdeckung einschließlich Rand. Die Rasterdaten werden reprojiziert, geglättet und um die mittlere Höhe verschoben. Bei Abdeckungslücken bricht der Export ab. Für eigene DGM die erforderlichen Urheberangaben vor der Generierung in data/CREDITS.md ergänzen.

## Datenverarbeitung und Grenzen

* Metrische azimutal äquidistante Projektion um die Region. Eine Spieleinheit entspricht einem Meter. Lokale Projektion mit geringer Restverzerrung, keine Vermessungsgenauigkeit. 2 bis 80 Punkte als [Länge, Breite], maximal 12 km, 50 bis 1.000 m Rand, maximal 1,4 Millionen Rasterpunkte im Begrenzungsrechteck.
* Kürzester Weg im gerichteten Straßengraphen. Einrasten am nächsten Knoten bis 180 m. Bei langen Segmenten oder parallelen Fahrbahnen kann der falsche Knoten gewählt werden. Abbiegerelationen, alle Zutrittsregeln, Tunnel und Live-Daten fehlen.
* Fahrbahnen als Dreiecksflächen mit maximal 4 m Achsabstand. Breiten und Spuren verwenden OSM-Tags oder Schätzwerte. Autobahnmarkierungen mit 6 m Strich und 12 m Lücke. Ausfahrten folgen vorhandenen Verbindungswegen. Die Markierungsphase beginnt je Weg neu. Knoten sind geometrisch noch nicht zu vollständig verschnittenen Kreuzungen verbunden. Überlappungen, Spalten, Geländedurchstöße und abrupte Breitenwechsel sind möglich.
* Brücken erhalten geschätzt 6,2 m Anhebung mit glattem Übergang über 190 m entlang des Graphen. Keine gemessenen Brückenhöhen, Pfeiler oder korrekten Überhöhungen. Leitplanken entstehen an Brücken und erfassten Schutzplanken. Schildpositionen tragen einfache unbeschriftete Tafeln. Verkehrszeichen, reale Autobahnbeschilderung und vollständige StVO-Markierungen fehlen.
* Gebäude verwenden geschlossene Umrisse und vereinfachte Höhen. Wald wird reproduzierbar besetzt. Einzelbäume folgen OSM. Der Export verwirft Gebäude und Schilder im Straßenraum sowie Bäume auf Straßen, Gebäuden und Gewässern. Er versetzt sie nicht. Unvollständige OSM-Relationen, einfache Vegetation, fehlende Fassaden und am Rand ausgelassene Objekte begrenzen den Realismus.
* Prozedurale 512²-Farb- und Normalentexturen sowie PBR-Faktoren in Material 1.5. Keine fotogrammetrischen Assets. Terrain als statisches Mesh, kein editierbarer TerrainBlock. DecalRoad mit oneWay, autoLanes, overObjects und drivability liefert Navigationsdaten. Ob die KI ein zusammenhängendes Netz erkennt und Verkehr spawnt, ist ungeprüft.
* 256-m-Sektoren nach Dreiecksmittelpunkten, getrennte dekorative und physische Objekte. Physische Objekte nutzen Visible Mesh Final, was teuer sein kann. Fernstufe ohne Markierungen, Bäume, Stahl und Schilder über numerische DAE-Knotennamen. Automatische Detailwahl, Frustum- und Occlusion-Culling liegen bei der Engine. LOD-Import und Wirksamkeit sind offen. Keine selbst implementierte Sichtbarkeitsberechnung im Spiel.

## Performance und Streaming

Messung für die mitgelieferte A1 mit 500 m Rand und 4 m Raster. 2.930 m, 366 Straßenabschnitte, 600.819 Dreiecke, 140 TSStatic-Objekte, 29 verworfene Platzierungen. Das Feld sectors im Bericht zählt Mesh-Objekte einschließlich getrennter Dekoration.

profile_route.py tastet die Route alle 25 m ab und prüft einen Kreis um jeden Sektormittelpunkt inklusive halber Zellendiagonale. Große Geometrien können Zellgrenzen überragen. Die XML-Größe beschreibt unkomprimierte Dateien, keinen Grafikspeicher.

| Radius | Max. Objekte | XML MiB | Max. neue Objekte je 25 m |
|---|---:|---:|---:|
| 500 m | 45 | 37,85 | 4 |
| 1.000 m | 85 | 65,70 | 4 |
| 1.500 m | 125 | 95,23 | 6 |

Der Export lädt statisch. Vor dynamischem Nachladen müssen DAE-Kompilierung, kollisionsfreie Übergänge, KI-Netz und Ladezeiten im Spiel untersucht werden. Bei 130 km/h bleiben für 25 m rund 0,69 s. Ein künftiger Lader müsste vorausladen und ausgeschiedene Sektoren verzögert freigeben.

Zielsystem Ryzen 5 5500, RX 6500 XT, 16 GB RAM, 1080p. Für den Benchmark die Strecke nach Aufwärmen dreimal ohne und mit acht KI-Fahrzeugen abfahren. Framezeiten, 1%-Low, RAM und VRAM protokollieren. 60 FPS entsprechen 16,67 ms pro Bild. Es liegen keine Messwerte auf der Zielhardware vor.

## Tests und Automatisierung

```sh
python -m pip install -r requirements-dev.txt
python test_core.py
python test_mcp.py
# Zusätzlich bei laufendem Editor mit Chromium unter /usr/bin/chromium
python test_ui.py
```

Die Kerntests prüfen die Referenzdistanz, Einbahnregeln, ungültige Eingaben, GeoTIFF-Ausrichtung, fehlende Abdeckung und einen kleinen Export. verify.py prüft CRC, Szenenverweise, Spawn, Texturen, Materialzuordnung, Koordinaten und Dreieckszahlen aller DAE-Dateien mit pycollada. Der Browserlauf prüft Maus, Touch-Emulation, Rückgängig und ZIP-Download. Der MCP-Vertragstest nutzt einen lokalen Testserver.

Für eine echte schreibgeschützte Abfrage [eric-rolph/beamng-mcp](https://github.com/eric-rolph/beamng-mcp) separat installieren und dessen native Spielverbindung konfigurieren. Dann bei geladener Karte ausführen.

```sh
python mcp_check.py beamng-mcp serve --transport stdio
```

Der Client prüft die Tool-Liste und ruft native_status sowie native_inspect auf. Er protokolliert die Antworten. Er startet keine Fahrt und bestätigt keine Spielkompatibilität.

Für GitHub Actions den Projektinhalt einschließlich .github im Stamm eines eigenen Repositorys ablegen. Unter Actions → BeamEarth → Run workflow optional den Inhalt der gespeicherten route.json einfügen. Das Artefakt enthält die geprüfte Mod-ZIP. Der manuelle Workflow ist lokal als YAML geprüft. Der Issue-Workflow wurde in [Lauf 48980948785](https://github.com/LOOOUUII/BeamnEarth/actions/runs/48980948785) erfolgreich mit der A1 getestet. Standard-Runner öffentlicher Repositorys sind nach den [GitHub-Abrechnungsregeln](https://docs.github.com/en/billing/concepts/product-billing/github-actions) kostenfrei. Für private Repositorys gelten Kontingente. Keine privaten Strecken in öffentlichen Workflows verwenden.

## Technische Quellen und Lizenzen

* BeamNG-Dokumentation zu [Levelaufbau](https://documentation.beamng.com/modding/levels/level_creation/section1/), [info.json](https://documentation.beamng.com/modding/levels/level_formats/info/), [items.level.json](https://documentation.beamng.com/modding/levels/level_formats/items/), [DecalRoad](https://documentation.beamng.com/modding/levels/level_classes/decalorad/), [TSStatic](https://documentation.beamng.com/modding/levels/level_classes/tsstatic/) und [Materials 1.5](https://documentation.beamng.com/modding/materials/materials_1.5/).
* [GitHub Actions](https://docs.github.com/en/actions/get-started/understand-github-actions) und [OSMF-Kachelrichtlinie](https://operations.osmfoundation.org/policies/tiles/). Keine Kartenkacheln in den Level-Export kopieren. Für stark frequentierte öffentliche Dienste einen passenden Kachelanbieter wählen.
* Eigener Quellcode MIT. Leaflet 1.9.4 BSD-2-Clause gemäß web/LICENSE. Geodaten separat lizenziert. © [OpenStreetMap-Mitwirkende](https://www.openstreetmap.org/copyright), abgeleitete Datenbank data/region.gz unter [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Beim Weitergeben die Attribution beibehalten und die abgeleitete Datenbank gemäß ODbL zugänglich machen. [Terrain-Quellen](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) in data/terrain.md. Siehe auch data/CREDITS.md. Unabhängiges Projekt ohne mitgelieferte BeamNG-Spieldateien.
