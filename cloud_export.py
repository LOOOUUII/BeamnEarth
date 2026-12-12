"""GitHub owns authentication. Never execute issue text or use it as a filename."""

import json, os, re, subprocess, math
from pathlib import Path


def validate(event, repo):
    issue = event["issue"]
    owner = repo.split("/")[0].lower()
    if (
        event["action"] != "opened"
        or event["repository"]["full_name"].lower() != repo.lower()
        or issue["user"]["login"].lower() != owner
        or event["sender"]["login"].lower() != owner
        or not re.fullmatch("BeamEarth [0-9a-f]{32} 0%", issue["title"])
    ):
        raise PermissionError("Unauthorized request")
    data = json.loads(issue["body"])
    if (
        set(data) - {"hq"} != {"points", "margin", "grid"}
        or type(data.get("hq", False)) != bool
        or type(data["margin"]) != int
        or data["margin"] not in range(50, 1001, 50)
        or type(data["grid"]) != int
        or data["grid"] not in (2, 4, 8)
    ):
        raise ValueError("Invalid settings")
    if not isinstance(data["points"], list) or not 2 <= len(data["points"]) <= 80:
        raise ValueError("Invalid route")
    for p in data["points"]:
        if (
            not isinstance(p, list)
            or len(p) != 2
            or not all(type(v) in (float, int) and math.isfinite(v) for v in p)
            or abs(p[0]) > 180
            or abs(p[1]) > 85
        ):
            raise ValueError("Invalid coordinates")
    return data


def export(event, repo):
    data = validate(event, repo)
    number = int(event["issue"]["number"])
    title = event["issue"]["title"][:-2]

    def status(v):
        subprocess.run(
            [
                "gh",
                "api",
                "--method",
                "PATCH",
                f"repos/{repo}/issues/{number}",
                "-f",
                "title=" + title + str(v) + "%",
                "--silent",
            ],
            check=True,
        )

    status(3)
    from germany import activate

    activate(data)
    status(8)
    from build import build
    from verify import verify

    build(data, "BeamEarth.zip", lambda n: status(min(n, 92)))
    verify("BeamEarth.zip")
    status(96)
    subprocess.run(
        [
            "gh",
            "release",
            "create",
            f"map-{number}",
            "BeamEarth.zip",
            "--target",
            os.environ["GITHUB_SHA"],
            "--title",
            f"BeamEarth #{number}",
            "--notes",
            "© OpenStreetMap contributors · https://www.openstreetmap.org/copyright · Terrain attribution in ZIP",
            "--prerelease",
        ],
        check=True,
    )
    status(100)


if __name__ == "__main__":
    export(
        json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text()),
        os.environ["GITHUB_REPOSITORY"],
    )
