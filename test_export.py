"""Generate and validate the full demo. Mock only remote writes."""

from unittest.mock import patch
from pathlib import Path
import os
from cloud_export import export
from build import build
from verify import verify

if __name__ == "__main__":
    repo = "LOOOUUII/BeamnEarth"
    owner = dict(login="LOOOUUII")
    event = dict(
        action="opened",
        sender=owner,
        repository=dict(full_name=repo),
        issue=dict(
            user=owner,
            number=12,
            title="BeamEarth " + "a" * 32 + " 0%",
            body=Path("route.json").read_text(),
        ),
    )
    with (
        patch.dict(os.environ, GITHUB_SHA="test"),
        patch("cloud_export.subprocess.run") as gh,
    ):
        export(event, repo)
        assert gh.call_args_list[-2].args[0][1:3] == ["release", "create"]
        assert gh.call_args.args[0][-2].endswith("100%")
        print("validated", gh.call_count, "CLI calls without network writes")
