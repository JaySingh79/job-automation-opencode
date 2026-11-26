#!/usr/bin/env python3
"""Post-send bounce auditor and domain pattern registry updater.

Reads Gmail DSN bounce metadata JSONs, classifies bounce codes
(550_ADDRESS_NOT_FOUND, 550_MESSAGE_BLOCKED, 451_TEMP_DELAY, NXDOMAIN),
updates src/contacts/domain_patterns.json with confirmed bad/dead domains,
and prints a concise per-domain deliverability report.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

WORKSPACE_DIR = Path(__file__).resolve().parent.parent.parent
CONTACTS_DIR = WORKSPACE_DIR / "src/contacts"
PATTERNS_FILE = CONTACTS_DIR / "domain_patterns.json"


def load_domain_patterns() -> Dict[str, Any]:
    if PATTERNS_FILE.exists():
        return json.loads(PATTERNS_FILE.read_text(encoding="utf-8"))
    return {"updated_at": None, "domains": {}}


def audit_bounces(bounce_files: List[Path]) -> Dict[str, Any]:
    by_domain: Dict[str, Counter] = defaultdict(Counter)
    bounced_addresses: Dict[str, str] = {}

    for bf in bounce_files:
        if not bf.exists():
            continue
        data = json.loads(bf.read_text(encoding="utf-8"))
        for r in data.get("results", []):
            snip = r.get("snippet", "")
            m = re.search(
                r"(?:to|groups:|recipient[s]?:)\s*([a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)",
                snip,
                re.I,
            )
            if not m:
                m = re.search(r"([a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)", snip)
            if not m:
                continue
            email = m.group(1).lower().rstrip(".")
            dom = email.split("@")[1]
            if "Address not found" in snip:
                code = "550_ADDRESS_NOT_FOUND"
            elif "Message blocked" in snip:
                code = "550_MESSAGE_BLOCKED"
            elif "Delivery incomplete" in snip or "temporary problem" in snip:
                code = "451_TEMP_DELAY"
            else:
                code = "DELIVERY_FAILED"
            bounced_addresses[email] = code
            by_domain[dom][code] += 1

    registry = load_domain_patterns()
    domains_map = registry.setdefault("domains", {})
    for dom, counts in by_domain.items():
        entry = domains_map.setdefault(dom, {"bounced_total": 0, "bounce_breakdown": {}, "verified_pattern": None})
        entry["bounced_total"] = sum(counts.values())
        entry["bounce_breakdown"] = dict(counts)
        entry["last_audited_at"] = datetime.now(timezone.utc).isoformat()

    registry["updated_at"] = datetime.now(timezone.utc).isoformat()
    CONTACTS_DIR.mkdir(parents=True, exist_ok=True)
    PATTERNS_FILE.write_text(json.dumps(registry, indent=2), encoding="utf-8")

    return {
        "total_bounced_addresses": len(bounced_addresses),
        "domains_audited": len(by_domain),
        "patterns_file": str(PATTERNS_FILE),
        "by_domain": {d: dict(c) for d, c in sorted(by_domain.items(), key=lambda x: -sum(x[1].values()))},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit Gmail bounces and update domain_patterns.json.")
    parser.add_argument("--bounce-files", nargs="+", required=True, help="Paths to Gmail bounce JSON files")
    args = parser.parse_args()
    report = audit_bounces([Path(p) for p in args.bounce_files])
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
