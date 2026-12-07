"""Fetch pinned HTTPS recordings or perform an entirely offline integrity check."""

import argparse
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

import yaml

from robust_psd.real_data import recording_path, verify_bytes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    for entry in yaml.safe_load(args.manifest.read_bytes())["recordings"]:
        path = recording_path(args.out, entry)
        if path.exists() or args.verify_only:
            verify_bytes(entry, path.read_bytes())
        else:
            if not entry["url"].startswith("https://"):
                raise ValueError("Expected HTTPS recording URL")
            with urlopen(entry["url"], timeout=60) as response:
                if not response.url.startswith("https://"):
                    raise ValueError("Expected HTTPS response")
                data = response.read(entry["bytes"] + 1)
            verify_bytes(entry, data)
            path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
                temporary.write(data)
            Path(temporary.name).replace(path)
        print(f"Verified {path.name} {entry['sha256']}")


if __name__ == "__main__":
    main()
