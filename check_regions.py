"""Small online coverage probe, without downloading sixteen regional PBF files."""

import requests
from shapely.geometry import Point
from germany import sources, BASE

cities = {
    "Kiel": (10.13, 54.32),
    "Hamburg": (9.98, 53.55),
    "Bremen": (8.81, 53.08),
    "Hannover": (9.73, 52.37),
    "Schwerin": (11.41, 53.63),
    "Potsdam": (13.06, 52.4),
    "Berlin": (13.4, 52.52),
    "Magdeburg": (11.63, 52.13),
    "Dresden": (13.74, 51.05),
    "Erfurt": (11.03, 50.98),
    "Wiesbaden": (8.24, 50.08),
    "Düsseldorf": (6.78, 51.23),
    "Mainz": (8.24, 49.97),
    "Saarbrücken": (6.99, 49.23),
    "Stuttgart": (9.18, 48.78),
    "München": (11.57, 48.14),
}
if __name__ == "__main__":
    r = requests.get(BASE + "index-v1.json", timeout=40)
    r.raise_for_status()
    index = r.json()
    for name, pt in cities.items():
        urls = sources(index, Point(pt).buffer(0.008))
        print(name, [url.split("/")[-1] for url in urls])
