# BeamEarth

[Editor öffnen](https://looouuii.github.io/BeamnEarth/) · [A1-Testkarte herunterladen](https://github.com/LOOOUUII/BeamnEarth/releases/download/map-3/BeamEarth.zip)

Open-Source-Prototyp für BeamNG.drive. Die Karte startet in der Deutschlandansicht ohne voreingestellte Route. Das erzeugte ZIP ist ein **experimentelles Level**. Es wurde außerhalb des Spiels geprüft. Laden, Fahren, Fahrzeugkollision, KI, Beleuchtung und Bildrate sind offen.

## GitHub Pages und iPhone

Die öffentliche Version liegt in docs/. Die endgültige Streckenberechnung und der Export laufen auf einem Ubuntu-Runner von GitHub Actions. Bei parallelen Fahrbahnen kann die Vorschau durch unterschiedliche Entfernungsberechnung leicht abweichen.

1. Oben Ort oder PLZ suchen, beispielsweise Michendorf oder 14552. Treffer antippen und im Modus „Karte“ zum Start zoomen. Mit „Freihand“ in Fahrtrichtung über die Autobahn streichen oder mit „Punkte“ einzelne Wegpunkte setzen.
2. „Mit GitHub generieren“ öffnet ein vorausgefülltes Issue. Nur der angemeldete persönliche Repository-Inhaber darf die Generierung auslösen. Titel und Inhalt unverändert absenden. Route und Ergebnis werden öffentlich. Für private Strecken den lokalen Editor verwenden.
3. Zum Kartentab zurückkehren. Die Website prüft alle 20 Sekunden den Issue-Titel über die öffentliche GitHub-API. Der Browser speichert nur den letzten Auftrag mit Route, Zeit und Zufalls-ID in localStorage. Bei einem Tabwechsel oder Neuladen wird die Abfrage fortgesetzt. Nach 35 Minuten endet die Anzeige. Eine API-Ratenbegrenzung kann sie früher verzögern. „Verfolgung beenden“ stoppt die Abfrage. Der Serverauftrag läuft weiter.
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

[Editor öffnen](http://127.0.0.1:8080). Der Server lauscht nur lokal. Die A1 steht über „Demo A1“ zur Verfügung. „Neu“ leert die Route. Start, Zwischenpunkte und Ziel durch Klick oder Antippen setzen. Ziehen verschiebt die Karte. „Karte“ sperrt die Punkteingabe. ↶ entfernt den letzten Punkt. Unter „Umgebung je Seite“ den beidseitigen Abstand einstellen. „ZIP generieren“ berechnet die Karte, danach „ZIP laden“. Die generierten Dateien sind bis zum Serverende abrufbar. „Route speichern“ exportiert die Eingabe für die Kommandozeile und GitHub.

```sh
python build.py route.json
python verify.py BeamEarth.zip
python profile_route.py
```

Zum Spieltest die erzeugte BeamEarth.zip direkt in den mods-Ordner des aktiven BeamNG-Benutzerordners legen. Immer nur eine Version aktiv lassen, da alle Exporte levels/beamearth verwenden. Im Freeroam nach BeamEarth suchen. Bei Problemen die Konsole und beamng.log auf Material-, TSStatic-, DAE- und Spawnfehler prüfen. Keine Basisspieldateien überschreiben.

## Deutschland und Routing

„Deutschland“ und die Auswahl eines neuen Suchtreffers löschen die bisherigen Wegpunkte. Die Ortssuche verwendet die lokale, gekürzte [GeoNames-Postleitzahlendatei](https://download.geonames.org/export/zip/DE.zip) unter [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Mit python places.py lässt sich die Datei erneuern. Im Modus „Karte“ zum Start zoomen. Mit „Neu“ löschen und per Klick oder Berührung einzelne Punkte setzen. Für eine durchgehende Linie „Freihand“ wählen und mit Finger oder Maus ziehen. Ein neuer Strich ersetzt die bisherige Linie. Der Editor reduziert ihn auf maximal 32 Wegpunkte. An engen Parallelfahrbahnen besser wenige präzise Punkte in Fahrtrichtung setzen.

„Demo A1“ verwendet die mitgelieferte OSM-Region. Bei frei gewählten Orten werden Koordinaten und Zeichenrichtung zur Vorschau an den [öffentlichen OSRM-Demodienst](https://project-osrm.org/docs/v5.24.0/api/) übertragen. Die Kartenansicht lädt OSM-Kacheln. Es gibt keine Verfügbarkeitsgarantie. Für größere öffentliche Installationen sind eigene Routing- und Kacheldienste erforderlich. Der Export ermittelt die endgültige Route aus den übergebenen Punkten neu. Abweichungen zur OSRM-Vorschau sind möglich.

Die Vorschau vermeidet große Umwege an Auffahrten, indem sie bei Bedarf eine zweite Abfrage mit Start und Ziel durchführt. Diese Alternative wird nur verwendet, wenn alle vereinfachten Wegpunkte innerhalb von 100 m liegen. Blau zeigt den berechneten Verlauf. Orange gestrichelt bedeutet, dass es keine belastbare Vorschau gibt. Dann berechnet erst der Export die Route und kann scheitern. Die endgültige Suche bewertet die Fahrtrichtung der Straßenkanten und bevorzugt die Autobahn.

**Kein manueller Geodatendownload.** Der Cloud-Runner installiert osmium-tool, sucht über den [Geofabrik-Index](https://download.geofabrik.de/index-v1.json) geeignete deutsche Regionalauszüge, schneidet die Umgebung aus und kombiniert bei Bedarf mehrere PBF-Dateien. Die Extraktion arbeitet mit mindestens 1.500 m Puffer um das Rechteck der Wegpunkte. Umwege außerhalb dieses Fensters, Grenzübertritte ins Ausland und fehlende OSM-Daten können zu einem Abbruch führen. Nach zwei Wiederholungsversuchen bei Netzwerkfehlern greift der Import auf den [GWDG-Spiegel](https://ftp.gwdg.de/pub/misc/openstreetmap/download.geofabrik.de/) zurück. Diese Ausweichquelle enthält Deutschland am Stück und kann rund 5 GB herunterladen. Bei 3 % läuft der Import einschließlich der Extraktion. Pro Quelldatei gilt ein Limit von 6 GB. Große Regionen können die Laufzeit von 30 Minuten oder das Speicherlimit des Runners überschreiten. Lokale Downloads unter .cache werden bis zu 24 Stunden wiederverwendet. Das ZIP enthält die verwendete abgeleitete Datenbank unter source/region.gz.

Für lokale Exporte außerhalb der mitgelieferten Region zusätzlich das Kommando osmium aus [osmium-tool](https://osmcode.org/osmium-tool/) installieren, etwa unter Debian oder Ubuntu mit `sudo apt install osmium-tool`. Dann `python build.py hamburg.json` ausführen. Für lokale Einzelaufträge verwendet der Webserver einen separaten Python-Prozess. Der automatische Import verändert die mitgelieferte Datenbank nicht.

Höhendaten stammen standardmäßig aus [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) im Terrarium-Format. Fehlende Kacheln werden bei Bedarf über HTTPS geladen und lokal gespeichert. Die Bodenauflösung der Kacheln bei Bremen beträgt rund 11,5 m pro Pixel, das Quellmodell kann gröber sein. Ein Ausgaberaster von 2 m erzeugt keine neuen Messwerte. Für höher aufgelöstes Gelände ein rechtmäßig nutzbares DGM als data/dem.tif hinterlegen, erstes Band in Metern, gültiges CRS und NoData-Wert, volle Abdeckung einschließlich Rand. Die Rasterdaten werden reprojiziert, geglättet und um die mittlere Höhe verschoben. Bei Abdeckungslücken bricht der Export ab. Für eigene DGM die erforderlichen Urheberangaben vor der Generierung in data/CREDITS.md ergänzen.

## Datenverarbeitung und Grenzen

* Metrische azimutal äquidistante Projektion um die Region. Eine Spieleinheit entspricht einem Meter. Lokale Projektion mit geringer Restverzerrung, keine Vermessungsgenauigkeit. 2 bis 80 Punkte als [Länge, Breite], maximal 12 km, 50 bis 1.000 m Rand, maximal 1,4 Millionen Rasterpunkte im Begrenzungsrechteck.
* Gerichtetes Routing mit maximal 20 m Knotenabstand und 180 m Fangradius. Der Wegpreis pro Meter beträgt 0,58 auf Autobahnen, 0,77 auf Rampen, 0,9 auf Hauptstraßen und 1,2 auf Wohnstraßen. Das Längenlimit bezieht sich auf die tatsächliche Strecke. Abbiegerelationen, alle Zutrittsregeln, Tunnel und Live-Daten fehlen.
* Gemeinsames mit 18 m Standardabweichung geglättetes Höhenfeld der Straßen, abgesenktes Gelände darunter und ein separater Standstreifen von 2,4 m rechts auf Autobahnen außerhalb von Brücken. Spuren beruhen auf OSM oder Schätzungen. Strichmarkierungen beginnen an jedem Weg neu. Bei Kreuzungen und abrupten Breitenwechseln können Lücken, Überlappungen oder steile Abschnitte bleiben.
* Geschätzte Brückenanhebung von 6,2 m mit 190 m Übergang entlang verbundener Straßen. Leitplanken mit Pfosten werden im Umkreis von 48 m um erkannte Verzweigungen ausgespart. Ausfahrten folgen OSM-Verbindungen und erhalten bei Platz eine blaue Ausfahrttafel mit Pfeil. Erfasste sonstige Schilder sind vereinfachte Tafeln. Keine verbindlichen Durchfahrtshöhen, Fahrbahnüberhöhungen, vollständigen StVO-Zeichen oder individuellen Wegweiser.
* Überlappende Gebäudegrundrisse werden nach Fläche priorisiert. Angrenzende Gebäude dürfen eine Wand teilen. Waldflächen werden reproduzierbar mit Laub- und Nadelbäumen besetzt. Die Prüfung hält Kronen mit 2,6 m Abstand von gepufferten Straßen, Gebäuden und Gewässern fern. Die Bodenhöhe folgt den exportierten Geländedreiecken. Unvollständige OSM-Relationen, Modellgrenzen und Brücken erfordern weiterhin eine Sichtkontrolle. Keine Garantie gegen sämtliche schwebenden oder überlappenden Objekte.
* Prozedurale Material-1.5-Texturen mit mehreren Detailgrößen, Normalen- und Rauheitskarten für strukturierte Oberflächen. Asphalt und Gras nutzen 1024², kleinere Materialien meist 256². Die Vegetation ist stilisiert. Gelände als statisches Mesh, kein editierbarer TerrainBlock. DecalRoad liefert Navigationsdaten. Ob KI-Verkehr zuverlässig spawnt und alle Knoten befährt, ist im Spiel zu prüfen.
* 256-m-Sektoren, indizierte Vertices und geglättete Normalen. Dekoration wie Bäume, Markierungen, Schilder und Pfosten wird ohne Kollision exportiert. Verkehrssichere Barrieren sind ungeprüft. Fahrbahn, Gebäude, Geländeflächen und Leitplanken verwenden Visible Mesh Final. Das ist teurer als eigene niedrig aufgelöste Kollisionsnetze. Numerische DAE-Detailstufen 240 und 2 sind bildschirmgrößenabhängig. Nur Dekoration wird früh ausgeblendet. Tatsächlicher LOD-Wechsel, Sichtweite, Frustum- und Occlusion-Culling, Kollision, Beleuchtung und Performance benötigen einen BeamNG-Test.

## Performance und Langstrecken

Lokaler Referenzlauf A1, 2.930 m, 500 m Rand je Seite, 4 m Raster. 366 Straßenabschnitte, 718.477 Dreiecke, 619.021 indizierte Vertices, 574.008 Dreiecke in kollidierenden Objekten, 144 TSStatic-Objekte, 2.221 Bäume, 619 Gebäude, fünf Ausfahrttafeln und 222 verworfene Platzierungen. Der Bericht in report.json enthält auch das 95. Perzentil der absoluten Steigungsänderung zwischen benachbarten Autobahnsegmenten innerhalb eines Wegs. Das misst keine Fahrqualität. Der [Cloud-Lauf](https://github.com/LOOOUUII/BeamnEarth/actions/runs/48982545223) lieferte 718.473 Dreiecke und 619.010 Vertices. Die kleine Abweichung zum lokalen Ergebnis ist nicht abschließend geklärt.

profile_route.py untersucht alle 25 m eine hypothetische Ladezone um das Fahrzeug. Der Radius enthält einen Zuschlag von einer halben Zellendiagonale. Große Geometrien können Zellgrenzen überragen. Die unkomprimierte COLLADA-Größe ist keine VRAM-Messung.

| Radius | Max. Objekte | XML MiB | Max. neue Objekte je 25 m |
|---|---:|---:|---:|
| 500 m | 47 | 19,23 | 4 |
| 1.000 m | 89 | 30,41 | 4 |
| 1.500 m | 129 | 43,07 | 6 |

`python long_routes.py` untersucht einen von OSRM gerouteten A9-Abschnitt nördlich von München mit 500 m Rand und 4 m Raster. Geometrie © OpenStreetMap-Mitwirkende. Die folgenden Werte sind Flächenberechnungen ohne Level-Export.

| Strecke | Zellen im Rechteck | Geländedreiecke im Korridor ca. | Größtes 2-km-Teilstück in Zellen |
|---|---:|---:|---:|
| 20 km | 6.565.335 | 2.598.006 | 318.357 |
| 35 km | 13.825.310 | 4.472.935 | 318.357 |
| 50 km | 32.589.956 | 6.347.865 | 363.564 |

Die Rechtecke überschreiten die Grenze von 1,4 Millionen Rasterpunkten. Ein gestückelter Aufbau wäre bei 2-km-Abschnitten für diesen Testfall rechnerisch möglich. Nahtlose Höhenübergänge, Objektzuordnung, KI-Netz und rechtzeitiges Nachladen bei hoher Geschwindigkeit sind offen. Der aktuelle Export lädt statisch und ist auf 12 km begrenzt.

Zielsystem Ryzen 5 5500, RX 6500 XT, 16 GB RAM, 1080p. Für den Benchmark die Strecke nach Aufwärmen dreimal ohne und mit acht KI-Fahrzeugen abfahren. Framezeiten, 1%-Low, RAM und VRAM protokollieren. 60 FPS entsprechen 16,67 ms pro Bild. Es liegen keine Messwerte auf der Zielhardware vor.

## A10 bei Michendorf reproduzieren

[Geprüfte ZIP herunterladen](https://github.com/LOOOUUII/BeamnEarth/releases/download/map-5/BeamEarth.zip) · [GitHub-Actions-Lauf](https://github.com/LOOOUUII/BeamnEarth/actions/runs/48985621584)

Die veröffentlichte Website erzeugte mit der Touch-Geste eine Vorschau von 2,89 km. Die autorisierte GitHub-CLI hat den im Browser erzeugten Issue-Inhalt unverändert übermittelt. Der Testbrowser hat die fertige Datei über „ZIP laden“ heruntergeladen. Die Prüfung ergab 2.876 m Fahrstrecke, 100 % innerhalb des A10-Achsenpuffers, 204 Straßenabschnitte im Korridor und 142 geprüfte COLLADA-Dateien. Die reine Workflow-Laufzeit betrug 3 min 6 s. Das erste Experiment scheiterte am Netzwerkzugriff auf den Datenindex. Wiederholungsversuche und Ausweichquelle sind durch simulierte Ausfälle getestet. Im erfolgreichen Lauf war kein Spiegel nötig.


1. Im [Editor](https://looouuii.github.io/BeamnEarth/) nach **Michendorf** oder **14552** suchen. Die Ortsauswahl setzt den Ausschnitt, ohne einen Startpunkt vorzugeben.
2. „Freihand“ wählen und auf dem südlichen Berliner Ring von westlich der Anschlussstelle Michendorf über die B 2 nach Osten zeichnen. Die Beispielroute liegt etwa zwischen 13,009° und 13,049° östlicher Länge. Alternativ mit „Punkte“ Start und Ziel setzen.
3. Die Vorschau zeigt ca. 2,89 km auf der A 10. Der Export mit 500 m Umgebung und 4 m Raster verwendet die Geodaten zum Zeitpunkt des Abrufs. Die gespeicherten Stützpunkte befinden sich in michendorf.json.

Der Test `SITE=https://looouuii.github.io/BeamnEarth/ python test_michendorf.py` sendet Touch-Ereignisse an die echte Karte im emulierten iPhone-13-Profil von Chromium. Er prüft die Suche, die erkannte Straße, den GitHub-Dialog und die übergebenen Koordinaten. Ohne CAPTURE veröffentlicht er kein Issue. `SITE=https://looouuii.github.io/BeamnEarth/ python test_germany_ui.py` prüft den Wechsel von Bremen nach Michendorf und Hamburg mit Playwright WebKit. `python check_michendorf.py BeamEarth.zip` prüft die heruntergeladene ZIP und rekonstruiert die Route aus dem enthaltenen OSM-Auszug. Mindestens 99,5 % der rekonstruierten Länge müssen im 0,5-m-Puffer der A10-Achsen liegen.

## Tests und Automatisierung

Die Regionssuche wurde mit Koordinaten aller 16 Landeshauptstädte geprüft. Das ist ein Test der Datenquellenauswahl. Vollständige Exporte wurden für Bremen und [Hamburg](https://github.com/LOOOUUII/BeamnEarth/actions/runs/48982301893) geprüft. Der Hamburger Test lief vor der abschließenden Vertex-Optimierung. Die Live-Seite lässt sich mit `SITE=https://looouuii.github.io/BeamnEarth/ ONLINE=1 python test_draw.py` mit Playwright in Chromium und WebKit prüfen. Dazu muss Playwright WebKit installiert sein. Emulation ersetzt weder ein physisches iPhone noch einen BeamNG-Test.


```sh
python -m pip install -r requirements-dev.txt
python -m unittest test_core test_improvements test_downloads
python check_regions.py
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
