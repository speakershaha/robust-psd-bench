"""Audit title/DOI matches using the pinned upstream Crossref client."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

from researchclaw.literature.verify import verify_by_doi

WORKS = {
    "10.1103/PhysRevD.85.122006": "FINDCHIRP: An algorithm for detection of gravitational waves from inspiraling compact binaries",
    "10.1109/ICASSP39728.2021.9415074": "Statistical Properties of a Modified Welch Method That Uses Sample Percentiles",
    "10.1121/10.0042444": "Power spectral density estimation via universal truncated order statistics filtering",
    "10.1093/biomet/asae033": "Debiasing Welch’s method for spectral density estimation",
}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    out = parser.parse_args().output
    out.mkdir(parents=True, exist_ok=False)
    with (out / "crossref.jsonl").open("x", encoding="utf-8") as f:
        for doi, title in WORKS.items():
            item = verify_by_doi(doi, title)
            row = {"utc": datetime.now(timezone.utc).isoformat(), "doi": doi, "expected_title": title,
                   "status": item.status.value if item else "network_unverified",
                   "details": item.details if item else None}
            print(json.dumps(row, ensure_ascii=False), file=f, flush=True)
            print(doi, row["status"], flush=True)
