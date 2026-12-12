"""One isolated process per local export so regions never leak between jobs."""

import json, sys
from germany import activate

if __name__ == "__main__":
    data = json.load(sys.stdin)
    activate(data)
    from build import build

    result = build(
        data,
        sys.argv[1],
        lambda value: print(json.dumps(dict(progress=value)), flush=True),
    )
    print(json.dumps(dict(result=result)))
