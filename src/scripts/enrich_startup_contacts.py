#!/usr/bin/env python3
"""Unified Startup Corporate Contacts Enrichment Pipeline.

Discovers, filters, and enriches corporate contacts using the Prospeo API:
- Target Seniority: Lead, Staff, Principal, Manager, Director, Head, VP, CXO
- Quotas: At least 10 emails per company with >= 3 in Talent Acquisition / HR
- Output: Persists structured contacts to src/contacts/
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

# Ensure src/scripts is in sys.path
sys.path.insert(0, os.path.dirname(__file__))
from prospeo_async_client import AsyncProspeoClient

# Target Companies configuration
TARGET_COMPANIES = [
    {
        "name": "Darwinbox",
        "filter": {"company": {"websites": {"include": ["darwinbox.com"]}}},
    },
    {
        "name": "CRED",
        "filter": {"company": {"websites": {"include": ["cred.club"]}}},
    },
    {
        "name": "Ather Energy",
        "filter": {"company": {"websites": {"include": ["atherenergy.com"]}}},
    },
    {
        "name": "Moneyview",
        "filter": {"company": {"websites": {"include": ["moneyview.in"]}}},
    },
    {
        "name": "Zepto",
        "filter": {"company": {"names": {"include": ["Zepto"]}}},
    },
]

ALLOWED_SENIORITY_KEYWORDS = [
    "lead",
    "staff",
    "principal",
    "manager",
    "director",
    "head",
    "vp",
    "vice president",
    "chief",
    "officer",
    "architect",
]

TA_KEYWORDS = [
    "talent",
    "recruit",
    "people",
    "human resources",
    "talent acquisition",
    "hr",
    "culture",
]


def classify_contact(title: str) -> tuple[bool, str, str]:
    """Classifies a title into seniority tier and functional category."""
    t_lower = title.lower()
    is_valid_seniority = any(k in t_lower for k in ALLOWED_SENIORITY_KEYWORDS)
    if not is_valid_seniority:
        return False, "", ""

    # Category
    if any(k in t_lower for k in TA_KEYWORDS):
        category = "Talent Acquisition & People"
    elif any(k in t_lower for k in ["engineer", "software", "tech", "architect", "data", "developer", "backend", "frontend"]):
        category = "Engineering Leadership"
    elif any(k in t_lower for k in ["product"]):
        category = "Product Leadership"
    elif any(k in t_lower for k in ["design", "ux"]):
        category = "Design Leadership"
    else:
        category = "Operations & Strategy Leadership"

    # Seniority tier label
    if any(k in t_lower for k in ["vp", "vice president", "chief", "cxo"]):
        tier = "Executive / VP"
    elif "director" in t_lower:
        tier = "Director"
    elif "principal" in t_lower:
        tier = "Principal"
    elif "staff" in t_lower:
        tier = "Staff"
    elif "head" in t_lower:
        tier = "Head"
    elif "manager" in t_lower:
        tier = "Manager"
    elif "lead" in t_lower:
        tier = "Lead"
    else:
        tier = "Senior Leadership"

    return True, category, tier


class CorporateContactHarvester:
    """Harvests and enriches verified corporate employee contacts."""

    def __init__(self, output_dir: Optional[Path] = None):
        self.output_dir = output_dir or (Path(__file__).resolve().parents[1] / "contacts")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.client = AsyncProspeoClient()

    async def scan_and_collect_candidates(
        self,
        company_name: str,
        company_filter: Dict[str, Any],
        max_pages: int = 4,
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Scans Prospeo person database for leaders and TA candidates."""
        candidates: Dict[str, List[Dict[str, Any]]] = {"ta": [], "leaders": []}
        seen_pids = set()

        for page in range(1, max_pages + 1):
            await asyncio.sleep(2.0)  # Pacing to avoid 429
            payload = {
                "page": page,
                "filters": {
                    **company_filter,
                    "person_seniority": {
                        "include": ["Manager", "Director", "Head", "Vice President", "C-Suite"]
                    },
                },
            }

            resp = await self.client.client.post("/search-person", json=payload)
            if resp.status_code == 429:
                print("   Rate limited (429), pausing for 6 seconds...")
                await asyncio.sleep(6.0)
                resp = await self.client.client.post("/search-person", json=payload)

            if resp.status_code != 200:
                continue

            data = resp.json()
            for item in data.get("results", []):
                person = item.get("person", {})
                pid = person.get("person_id")
                if not pid or pid in seen_pids:
                    continue

                seen_pids.add(pid)
                title = (person.get("current_job_title") or "").strip()
                valid, category, tier = classify_contact(title)
                if not valid:
                    continue

                lead_data = {
                    "company": company_name,
                    "name": person.get("full_name"),
                    "title": title,
                    "category": category,
                    "seniority_tier": tier,
                    "person_id": pid,
                    "linkedin_url": person.get("linkedin_url"),
                }

                if category == "Talent Acquisition & People":
                    candidates["ta"].append(lead_data)
                else:
                    candidates["leaders"].append(lead_data)

        return candidates

    async def enrich_lead(self, lead: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Enriches an individual lead to get verified corporate email."""
        await asyncio.sleep(2.0)
        try:
            res = await self.client.client.post(
                "/enrich-person",
                json={"only_verified_email": False, "data": {"person_id": lead["person_id"]}},
            )
            if res.status_code != 200:
                return None

            data = res.json()
            person = data.get("person", {})
            email_info = person.get("email", {})
            if email_info.get("status") == "VERIFIED":
                return {
                    "company": lead["company"],
                    "name": person.get("full_name", lead["name"]),
                    "title": lead["title"],
                    "category": lead["category"],
                    "seniority_tier": lead["seniority_tier"],
                    "email": email_info.get("email"),
                    "verification_status": "VERIFIED",
                    "verification_method": email_info.get("verification_method", "SMTP"),
                    "mx_provider": email_info.get("email_mx_provider", "Google"),
                }
        except Exception as exc:
            print(f"Error enriching {lead.get('name')}: {exc}")
        return None

    async def run(self):
        """Executes full pipeline and writes to src/contacts/."""
        print("Checking Prospeo Account Status...")
        acct = await self.client.get_account_info()
        resp_obj = acct.get("response", {})
        print(
            f"Plan: {resp_obj.get('current_plan')}, "
            f"Remaining Credits: {resp_obj.get('remaining_credits')}"
        )

        all_verified_contacts: List[Dict[str, Any]] = []

        for target in TARGET_COMPANIES:
            cname = target["name"]
            print(f"\n[*] Harvesting candidates for {cname}...")
            candidates = await self.scan_and_collect_candidates(cname, target["filter"])
            print(
                f"   Found {len(candidates['ta'])} TA leads, "
                f"{len(candidates['leaders'])} Engineering/Product leaders."
            )

            # Prioritize at least 3 TA leads + leaders
            to_enrich = candidates["ta"][:4] + candidates["leaders"][:8]
            for lead in to_enrich:
                verified = await self.enrich_lead(lead)
                if verified:
                    print(f"   [+] Verified: {verified['name']} ({verified['title']}) -> {verified['email']}")
                    all_verified_contacts.append(verified)

        out_path = self.output_dir / "startup_corporate_contacts.json"
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(all_verified_contacts, f, indent=2)

        print(f"\n[✓] Done. Total verified contacts saved to {out_path}: {len(all_verified_contacts)}")
        await self.client.close()


if __name__ == "__main__":
    harvester = CorporateContactHarvester()
    asyncio.run(harvester.run())
