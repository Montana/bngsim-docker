"""Download BioNetGen's Linux release and check it against its sha256.

Used by images/Dockerfile.bngsim and images/Dockerfile.bionetgen:
fetch-bionetgen.py VERSION SHA256 OUT.
Tried five times: GitHub's release downloads fail now and then (an expired
link, HTTP 618, stopped one build).
"""

import hashlib
import sys
import time
import urllib.request


def main(version: str, sha256: str, out: str) -> None:
    url = (
        "https://github.com/RuleWorld/bionetgen/releases/download/"
        f"BioNetGen-{version}/BioNetGen-{version}-linux.tar.gz"
    )
    for n in range(1, 6):
        try:
            data = urllib.request.urlopen(url, timeout=300).read()
            break
        except OSError as e:
            print(f"BioNetGen download failed (try {n} of 5): {e}", flush=True)
            if n == 5:
                raise
            time.sleep(10 * n)
    if hashlib.sha256(data).hexdigest() != sha256:
        raise SystemExit("BioNetGen sha256 does not match")
    with open(out, "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main(*sys.argv[1:4])
