#!/usr/bin/env python3
"""Reconcile Gmail bounce notifications and expand bounced recipients to all 10 email permutations.

Reads saved Gmail bounce metadata JSON files, extracts bounced email addresses,
matches each bounced recipient against lead ledgers (funded_400cr_hr_emails.json, etc.),
verifies live DNS MX records per domain (skipping dead domains or remapping known aliases),
excludes already-bounced permutations, and stages remaining permutations in daily waves.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from email_permutation_engine import generate_permutations, parse_full_name, sanitize_domain
from smtp_mx_verifier import AsyncDNSResolver

WORKSPACE_DIR = SCRIPT_DIR.parent.parent
LEADS_DIR = WORKSPACE_DIR / "src/job_search_results/leads_and_startups"
ATTACHMENTS_DIR = Path(r"D:\Projects\gmail_mcp\attachments")

# Known dead/misconfigured domains -> live MX-verified corporate domains
DOMAIN_REMAP: Dict[str, str] = {
    "fpl.tech": "getonecard.app",
    "emergentai.com": "emergent.sh",
}

COVER_LETTER_MAP: Dict[str, str] = {
    "cred.club": "cover_letter_CRED.pdf",
    "emergent.sh": "cover_letter_Emergent.pdf",
    "emergentai.com": "cover_letter_Emergent.pdf",
    "uniphore.com": "cover_letter_Uniphore.pdf",
    "moengage.com": "cover_letter_MoEngage.pdf",
    "fractal.ai": "cover_letter_Fractal_Analytics.pdf",
    "impetus.com": "cover_letter_Impetus_Technologies.pdf",
    "kore.ai": "cover_letter_Koreai.pdf",
    "sirion.ai": "cover_letter_SirionLabs.pdf",
    "darwinbox.com": "cover_letter_Darwinbox.pdf",
    "darwinbox.in": "cover_letter_Darwinbox.pdf",
    "innovaccer.com": "cover_letter_Innovaccer.pdf",
    "inmobi.com": "cover_letter_InMobi.pdf",
    "kukufm.com": "cover_letter_KuKu_FM.pdf",
    "kreditbee.in": "cover_letter_KreditBee.pdf",
    "navi.com": "cover_letter_Navi.pdf",
    "sliceit.com": "cover_letter_Slice.pdf",
    "dhan.co": "cover_letter_Dhan.pdf",
    "juspay.in": "cover_letter_Juspay.pdf",
    "moneyview.in": "cover_letter_Moneyview.pdf",
    "pinelabs.com": "cover_letter_Pine_Labs.pdf",
    "kissht.com": "cover_letter_Kissht.pdf",
    "incred.com": "cover_letter_InCred.pdf",
    "fibe.in": "cover_letter_Fibe.pdf",
    "fpl.tech": "cover_letter_OneCard.pdf",
    "getonecard.app": "cover_letter_OneCard.pdf",
    "porter.in": "cover_letter_Porter.pdf",
}

COMPANY_DISPLAY_BY_DOMAIN: Dict[str, str] = {
    "cred.club": "CRED",
    "emergent.sh": "Emergent",
    "emergentai.com": "Emergent",
    "uniphore.com": "Uniphore",
    "moengage.com": "MoEngage",
    "fractal.ai": "Fractal Analytics",
    "impetus.com": "Impetus Technologies",
    "kore.ai": "Kore.ai",
    "sirion.ai": "SirionLabs",
    "darwinbox.com": "Darwinbox",
    "darwinbox.in": "Darwinbox",
    "innovaccer.com": "Innovaccer",
    "inmobi.com": "InMobi",
    "kukufm.com": "KuKu FM",
    "kreditbee.in": "KreditBee",
    "navi.com": "Navi",
    "sliceit.com": "Slice",
    "dhan.co": "Dhan",
    "juspay.in": "Juspay",
    "moneyview.in": "Moneyview",
    "pinelabs.com": "Pine Labs",
    "kissht.com": "Kissht",
    "incred.com": "InCred",
    "fibe.in": "Fibe",
    "fpl.tech": "OneCard",
    "getonecard.app": "OneCard",
    "porter.in": "Porter",
}


def load_bounces(bounce_files: List[Path]) -> Tuple[Set[str], Dict[str, str]]:
    """Extract unique bounced email addresses and their bounce category."""
    bounced: Set[str] = set()
    reasons: Dict[str, str] = {}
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
            bounced.add(email)
            if "Address not found" in snip:
                reasons[email] = "550_ADDRESS_NOT_FOUND"
            elif "Message blocked" in snip:
                reasons[email] = "550_MESSAGE_BLOCKED"
            elif "Delivery incomplete" in snip or "temporary problem" in snip:
                reasons[email] = "451_TEMP_DELAY"
            else:
                reasons[email] = "DELIVERY_FAILED"
    return bounced, reasons


def build_contact_index() -> Dict[str, Dict[str, Any]]:
    """Index all known contacts by any of their email permutations."""
    email_to_contact: Dict[str, Dict[str, Any]] = {}
    hr_file = LEADS_DIR / "funded_400cr_hr_emails.json"
    if hr_file.exists():
        data = json.loads(hr_file.read_text(encoding="utf-8"))
        for comp in data.get("companies", []):
            dom = sanitize_domain(comp.get("domain", ""))
            comp_name = comp.get("company", "")
            for c in comp.get("contacts", []):
                record = {
                    "name": c.get("name", ""),
                    "first_name": c.get("first_name", ""),
                    "last_name": c.get("last_name", ""),
                    "company": comp_name,
                    "domain": dom,
                    "permutations": [p["email"].lower() for p in c.get("permutations", []) if p.get("email")],
                }
                for em in record["permutations"]:
                    email_to_contact[em] = record
                top = (c.get("top_candidate_email") or "").strip().lower()
                if top:
                    email_to_contact[top] = record
    return email_to_contact


async def check_mx_for_domains(domains: Set[str]) -> Dict[str, bool]:
    """Check DNS MX records for all candidate domains."""
    resolver = AsyncDNSResolver(timeout=5.0)
    results: Dict[str, bool] = {}
    tasks = {d: resolver.get_mx_hosts(d) for d in sorted(domains)}
    mx_lists = await asyncio.gather(*tasks.values(), return_exceptions=True)
    for d, mx in zip(tasks.keys(), mx_lists):
        results[d] = isinstance(mx, list) and len(mx) > 0
    return results


def infer_person_from_email(email: str) -> Tuple[str, str]:
    """Fallback name extraction when email is not in funded_400cr_hr_emails.json."""
    local = email.split("@")[0]
    parts = [p for p in re.split(r"[._]", local) if p.isalpha()]
    if len(parts) >= 2:
        return parts[0].capitalize(), parts[-1].capitalize()
    return local.capitalize(), ""


async def main() -> None:
    parser = argparse.ArgumentParser(description="Reconcile bounces and stage all permutations.")
    parser.add_argument("--bounce-files", nargs="+", required=True, help="Paths to Gmail bounce JSON files")
    parser.add_argument("--wave-size", type=int, default=200, help="Emails per daily wave (default: 200)")
    parser.add_argument(
        "--output",
        default=str(LEADS_DIR / "bounced_all_permutations_staged.json"),
        help="Output JSON path",
    )
    args = parser.parse_args()

    bounced_emails, bounce_reasons = load_bounces([Path(p) for p in args.bounce_files])
    email_index = build_contact_index()

    # Group bounced emails by unique person (contact key)
    bounced_people: Dict[str, Dict[str, Any]] = {}
    unmatched = 0
    for em in sorted(bounced_emails):
        contact = email_index.get(em)
        if contact:
            key = f"{contact['name'].lower()}::{contact['domain']}"
            if key not in bounced_people:
                bounced_people[key] = dict(contact)
                bounced_people[key]["bounced_addrs"] = []
            bounced_people[key]["bounced_addrs"].append(em)
        else:
            unmatched += 1
            dom = em.split("@")[1]
            first, last = infer_person_from_email(em)
            key = f"{first.lower()}_{last.lower()}::{dom}"
            if key not in bounced_people:
                perms = [
                    p["email"].lower()
                    for p in generate_permutations(first, last, dom)
                ] if last else [em]
                bounced_people[key] = {
                    "name": f"{first} {last}".strip(),
                    "first_name": first,
                    "last_name": last,
                    "company": COMPANY_DISPLAY_BY_DOMAIN.get(dom, dom),
                    "domain": dom,
                    "permutations": perms,
                    "bounced_addrs": [],
                }
            bounced_people[key]["bounced_addrs"].append(em)

    # Resolve live domains & check MX
    candidate_domains: Set[str] = set()
    for person in bounced_people.values():
        orig_dom = sanitize_domain(person["domain"])
        target_dom = DOMAIN_REMAP.get(orig_dom, orig_dom)
        candidate_domains.add(target_dom)
        person["target_domain"] = target_dom

    mx_status = await check_mx_for_domains(candidate_domains)

    # Expand to all remaining non-bounced permutations on live MX domains
    staged: List[Dict[str, Any]] = []
    seen_send_emails: Set[str] = set()
    skipped_no_mx: Counter = Counter()
    per_domain_counts: Counter = Counter()

    for person in bounced_people.values():
        dom = person["target_domain"]
        if not mx_status.get(dom, False):
            skipped_no_mx[dom] += 1
            continue

        orig_dom = sanitize_domain(person["domain"])
        first = person.get("first_name") or parse_full_name(person["name"])[0]
        last = person.get("last_name") or parse_full_name(person["name"])[1]

        # Regenerate all 10 permutations on target_domain (handles DOMAIN_REMAP cleanly)
        if dom != orig_dom or not person.get("permutations"):
            perms = [p["email"].lower() for p in generate_permutations(first, last, dom)]
        else:
            perms = person["permutations"]

        comp_display = COMPANY_DISPLAY_BY_DOMAIN.get(dom, person["company"])
        cl_name = COVER_LETTER_MAP.get(dom) or COVER_LETTER_MAP.get(orig_dom)
        cl_path = str(ATTACHMENTS_DIR / cl_name) if cl_name and (ATTACHMENTS_DIR / cl_name).exists() else None
        attachments = [cl_path] if cl_path else []

        for cand_email in perms:
            if cand_email in bounced_emails or cand_email in seen_send_emails:
                continue
            seen_send_emails.add(cand_email)
            per_domain_counts[dom] += 1
            staged.append({
                "to": cand_email,
                "company": comp_display,
                "recipient_name": first.capitalize(),
                "full_name": person["name"],
                "domain": dom,
                "attachments": attachments,
            })

    # Partition into waves
    waves = [
        staged[i : i + args.wave_size]
        for i in range(0, len(staged), args.wave_size)
    ]

    output_payload = {
        "summary": {
            "total_unique_bounced_emails": len(bounced_emails),
            "unique_bounced_people": len(bounced_people),
            "unmatched_in_ledger": unmatched,
            "mx_status": mx_status,
            "skipped_no_mx_people": dict(skipped_no_mx),
            "total_remaining_permutations_staged": len(staged),
            "wave_size": args.wave_size,
            "total_waves": len(waves),
            "per_domain_staged_counts": dict(per_domain_counts.most_common()),
        },
        "waves": [
            {"wave": idx + 1, "count": len(w), "recipients": w}
            for idx, w in enumerate(waves)
        ],
    }

    out_path = Path(args.output)
    out_path.write_text(json.dumps(output_payload, indent=2), encoding="utf-8")
    print(json.dumps(output_payload["summary"], indent=2))
    print(f"\nSaved staged waves to: {out_path}")


if __name__ == "__main__":
    asyncio.run(main())
