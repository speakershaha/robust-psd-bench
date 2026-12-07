"""Verify numeric claims and immutable artifact digests against the checkout."""

import hashlib
import json
import math
import re
from pathlib import Path

import yaml


def verify_claims(manifest_path: Path, repo_root: Path) -> dict:
    manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    failures = []
    for item in manifest["artifacts"]:
        path = repo_root / item["path"]
        try:
            if not path.is_file():
                raise ValueError("missing file")
            if (
                "sha256" in item
                and hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]
            ):
                raise ValueError("SHA-256 mismatch")
        except (ValueError, OSError) as exc:
            failures.append({"artifact": item["path"], "error": str(exc)})

    for claim in manifest["claims"]:
        try:
            doc = (repo_root / claim["doc_path"]).read_text(encoding="utf-8")
            matches = list(re.finditer(claim["pattern"], doc, re.MULTILINE))
            if len(matches) != 1:
                raise ValueError(f"Expected one match, found {len(matches)}")
            reported = float(matches[0].group(1).replace("−", "-"))
            value = json.loads(
                (repo_root / claim["artifact_path"]).read_text(encoding="utf-8")
            )
            for part in claim["json_path"].split("."):
                value = value[int(part)] if isinstance(value, list) else value[part]
            if not math.isclose(
                reported, float(value), rel_tol=0.0, abs_tol=claim["abs_tol"]
            ):
                raise ValueError(
                    f"Reported {reported}, artifact {value}, tolerance {claim['abs_tol']}"
                )
        except (OSError, ValueError, KeyError, IndexError, TypeError, re.error) as exc:
            failures.append({"id": claim["id"], "error": str(exc)})
    return {
        "passed": not failures,
        "artifacts": len(manifest["artifacts"]),
        "claims": len(manifest["claims"]),
        "failures": failures,
    }
