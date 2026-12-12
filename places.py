"""Rebuild the local German place/ZIP search, GeoNames CC BY 4.0."""

import io, json, zipfile
from pathlib import Path
import requests


def build(raw):
    rows = set()
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        for line in archive.read("DE.txt").decode().splitlines():
            fields = line.split("\t")
            if fields[9] and fields[10]:
                rows.add(
                    (
                        fields[2],
                        fields[1],
                        fields[4],
                        float(fields[9]),
                        float(fields[10]),
                    )
                )
    assert len(rows) > 10000
    Path("web/places.json").write_text(
        json.dumps(sorted(rows), ensure_ascii=False, separators=(",", ":"))
    )


if __name__ == "__main__":
    response = requests.get(
        "https://download.geonames.org/export/zip/DE.zip", timeout=60
    )
    response.raise_for_status()
    build(response.content)
