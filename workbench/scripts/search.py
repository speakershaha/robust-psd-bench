"""Run bounded metadata queries. Retain every response, including empty or failed attempts."""
import argparse
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import urllib.parse
import urllib.request

import arxiv
from researchclaw.literature import arxiv_client, openalex_client


def search(source, query):
    if source == "crossref":
        params = urllib.parse.urlencode({"query.bibliographic": query, "rows": 5,
                                        "select": "title,author,DOI,URL,published"})
        req = urllib.request.Request("https://api.crossref.org/works?" + params,
                                     headers={"User-Agent": "ResearchExplorer/1.0"})
        with urllib.request.urlopen(req, timeout=20) as res:
            items = json.load(res)["message"]["items"]
        return [{"title": w.get("title", [""])[0], "doi": w.get("DOI"), "url": w.get("URL"),
                 "year": w.get("published", {}).get("date-parts", [[None]])[0][0],
                 "authors": [" ".join(a.get(k, "") for k in ("given", "family")).strip()
                             or a.get("name", "") for a in w.get("author", [])]} for w in items]
    if source == "arxiv":
        papers = arxiv_client.search_arxiv(query, limit=5)
    else:
        papers = openalex_client.search_openalex(query, limit=5, api_key="")
    return [{"title": p.title, "authors": [a.name for a in p.authors], "year": p.year,
             "doi": p.doi, "url": p.url, "id": p.paper_id} for p in papers]


def main(out, queries, sources):
    if not 1 <= len(queries) <= 10:
        raise ValueError("Supply 1–10 query groups")
    out.mkdir(parents=True, exist_ok=False)
    log = out / "provider.log"
    logging.basicConfig(filename=log, level=logging.WARNING, encoding="utf-8")
    openalex_client._MAX_RETRIES = 1  # total attempts in the pinned client
    arxiv_client._client = arxiv.Client(page_size=5, delay_seconds=3.1, num_retries=0)
    total = 0
    for source in dict.fromkeys(sources):
        for i, group in enumerate(queries, 1):
            query = group[source]
            start_bytes = log.stat().st_size
            rows = []
            error = None
            try:
                rows = search(source, query)
            except (OSError, ValueError) as exc:
                error = f"{type(exc).__name__}: {exc}"
            for rank, row in enumerate(rows, 1):
                row["rank"] = rank
            entry = {"utc": datetime.now(timezone.utc).isoformat(), "database": source, "query": query,
                     "limit": 5, "error": error, "results": rows}
            (out / f"{source}-{i}.json").write_text(json.dumps(entry, ensure_ascii=False, indent=2),
                                                     encoding="utf-8")
            total += len(rows)
            print(source, i, len(rows), error or "", flush=True)
            if error or (not rows and log.stat().st_size > start_bytes):
                break
    if not total:
        raise SystemExit("No live hits verified; inspect provider.log")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--queries", type=Path, default=Path("workbench/config/queries.json"))
    parser.add_argument("--sources", nargs="+", choices=["openalex", "arxiv", "crossref"],
                        default=["openalex", "arxiv", "crossref"])
    args = parser.parse_args()
    main(args.output, json.loads(args.queries.read_text(encoding="utf-8")), args.sources)

