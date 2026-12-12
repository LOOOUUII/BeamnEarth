"""Publish the bundled history using the owner's local GitHub CLI login."""

import json
import os
import subprocess
import sys
import time
import urllib.request
import uuid
from pathlib import Path

REPO = "LOOOUUII/BeamnEarth"
os.chdir(Path(__file__).resolve().parent)


def run(*args, body=None):
    return subprocess.check_output(args, input=body, text=True).strip()


def api(path, data=None, method="POST"):
    args = ["gh", "api", f"repos/{REPO}/{path}".rstrip("/")]
    if data is not None:
        args += ["-X", method, "--input", "-"]
    return json.loads(
        run(*args, body=json.dumps(data) if data is not None else None) or "{}"
    )


def publish_site(remote):
    git = [
        "git",
        "-c",
        "credential.helper=",
        "-c",
        "credential.helper=!gh auth git-credential",
    ]
    tree = run("git", "rev-parse", "HEAD:docs")
    parents = []
    if run(*git, "ls-remote", "--heads", remote, "gh-pages"):
        run(*git, "fetch", remote, "refs/heads/gh-pages")
        previous = run("git", "rev-parse", "FETCH_HEAD")
        if run("git", "rev-parse", previous + "^{tree}") == tree:
            return
        parents = ["-p", previous]
    commit = run("git", "commit-tree", tree, *parents, "-m", "Publish BeamEarth editor")
    run(*git, "push", remote, commit + ":refs/heads/gh-pages")


def main():
    if run("gh", "api", "user", "--jq", ".login").lower() != REPO.split("/")[0].lower():
        sys.exit("Bitte mit dem GitHub-Konto LOOOUUII anmelden.")
    remote = "https://github.com/" + REPO + ".git"
    run(
        "git",
        "-c",
        "credential.helper=",
        "-c",
        "credential.helper=!gh auth git-credential",
        "push",
        remote,
        "HEAD:refs/heads/main",
    )
    publish_site(remote)
    url = "https://looouuii.github.io/BeamnEarth/"
    for _ in range(60):
        if any(
            w["path"] == ".github/workflows/map.yml" and w["state"] == "active"
            for w in api("actions/workflows")["workflows"]
        ):
            break
        time.sleep(5)
    else:
        sys.exit("Bitte GitHub Actions aktivieren und erneut starten.")
    title = "BeamEarth " + uuid.uuid4().hex + " "
    issue = api(
        "issues", {"title": title + "0%", "body": Path("route.json").read_text()}
    )
    number = issue["number"]
    print(issue["html_url"], flush=True)
    for _ in range(120):
        status = api(f"issues/{number}")["title"]
        print(status, flush=True)
        if status == title + "Fehler":
            sys.exit("Export fehlgeschlagen. GitHub Actions prüfen.")
        if status == title + "100%":
            break
        time.sleep(10)
    else:
        sys.exit("Zeitlimit für GitHub Actions erreicht.")
    asset = f"https://github.com/{REPO}/releases/download/map-{number}/BeamEarth.zip"
    urllib.request.urlretrieve(asset, "BeamEarth.zip")
    run(sys.executable, "verify.py", "BeamEarth.zip")
    for _ in range(60):
        try:
            with urllib.request.urlopen(url + "cloud.json", timeout=10) as r:
                if json.load(r)["repo"] == REPO:
                    print("Website:", url, "ZIP:", asset)
                    return
        except (OSError, ValueError):
            pass
        time.sleep(5)
    sys.exit("Pages ist noch nicht erreichbar.")


if __name__ == "__main__":
    main()
