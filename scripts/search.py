"""Capture a short ranked list of metadata from ResearchClaw without model calls."""
import argparse
from datetime import datetime, timezone
import json
import logging
from pathlib import Path

from researchclaw.literature import openalex_client

QUERIES = [
    "Welch method sample percentiles spectral estimation",
    "power spectral density estimation universal truncated order statistics filtering",
    "median Welch power spectrum glitches overlapping segments FINDCHIRP",
]


def main(out):
    out.mkdir(parents=True, exist_ok=False)
    logging.basicConfig(filename=out / "provider.log", level=logging.WARNING, encoding="utf-8")
    # This pinned version treats this constant as total attempts, including the first.
    openalex_client._MAX_RETRIES = 1
    counts = []
    for i, q in enumerate(QUERIES):
        papers = openalex_client.search_openalex(q, limit=5, api_key="")
        records = [{"rank": rank, "title": p.title, "authors": [a.name for a in p.authors],
                    "year": p.year, "doi": p.doi, "url": p.url, "id": p.paper_id}
                   for rank, p in enumerate(papers, start=1)]
        entry = {"utc": datetime.now(timezone.utc).isoformat(), "database": "OpenAlex",
                 "query": q, "limit": 5, "results": records}
        (out / f"query-{i+1}.json").write_text(json.dumps(entry, ensure_ascii=False, indent=2),
                                              encoding="utf-8")
        counts.append(len(papers))
        if not papers and (out / "provider.log").stat().st_size:
            break
    print("Returned rows per executed query:", counts)
    if not any(counts):
        raise SystemExit("No live hits verified; inspect provider.log")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    main(parser.parse_args().output)

