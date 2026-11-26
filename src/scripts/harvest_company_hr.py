#!/usr/bin/env python3
"""Harvest HR and Talent Acquisition contacts for 14 target Indian startups via SerpApi."""

from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, os.path.dirname(__file__))
from serpapi_search import run_search

TARGETS = [
    {"company": "Navi", "domain": "navi.com", "query": 'site:in.linkedin.com/in/ "Navi" ("Talent Acquisition" OR "Technical Recruiter" OR "HR")'},
    {"company": "Perfios", "domain": "perfios.com", "query": 'site:in.linkedin.com/in/ "Perfios" ("Talent Acquisition" OR "Technical Recruiter" OR "HR")'},
    {"company": "Slice", "domain": "sliceit.com", "query": 'site:in.linkedin.com/in/ "Slice" ("Talent Acquisition" OR "Technical Recruiter" OR "HR") -pizza'},
    {"company": "Whatfix", "domain": "whatfix.com", "query": 'site:in.linkedin.com/in/ "Whatfix" ("Talent Acquisition" OR "Technical Recruiter" OR "People")'},
    {"company": "Emergent", "domain": "emergent.sh", "query": 'site:in.linkedin.com/in/ "Emergent" ("Talent Acquisition" OR "Recruiter" OR "HR")'},
    {"company": "UnifyApps", "domain": "unifyapps.com", "query": 'site:in.linkedin.com/in/ "UnifyApps" ("Talent Acquisition" OR "Recruiter" OR "HR" OR "People")'},
    {"company": "Rocketlane", "domain": "rocketlane.com", "query": 'site:in.linkedin.com/in/ "Rocketlane" ("Talent Acquisition" OR "Recruiter" OR "People")'},
    {"company": "MoEngage", "domain": "moengage.com", "query": 'site:in.linkedin.com/in/ "MoEngage" ("Talent Acquisition" OR "Recruiter" OR "HR")'},
    {"company": "Mintifi", "domain": "mintifi.com", "query": 'site:in.linkedin.com/in/ "Mintifi" ("Talent Acquisition" OR "Recruiter" OR "HR")'},
    {"company": "Porter", "domain": "porter.in", "query": 'site:in.linkedin.com/in/ "Porter" ("Talent Acquisition" OR "Technical Recruiter" OR "HR")'},
    {"company": "Jumbotail", "domain": "jumbotail.com", "query": 'site:in.linkedin.com/in/ "Jumbotail" ("Talent Acquisition" OR "Recruiter" OR "HR")'},
    {"company": "Qure.ai", "domain": "qure.ai", "query": 'site:in.linkedin.com/in/ "Qure.ai" ("Talent Acquisition" OR "Recruiter" OR "HR" OR "People")'},
    {"company": "Even", "domain": "even.in", "query": 'site:in.linkedin.com/in/ "Even Healthcare" OR "Even" ("Talent Acquisition" OR "Technical Recruiter" OR "HR")'},
    {"company": "Pixxel", "domain": "pixxel.space", "query": 'site:in.linkedin.com/in/ "Pixxel" ("Talent Acquisition" OR "Recruiter" OR "HR" OR "People")'},
]

def clean_name_from_title(title: str) -> str:
    # Typical formats: "Name - Title at Company | LinkedIn", "Name - Headline..."
    split_parts = re.split(r"[-|–—:]", title)
    name = split_parts[0].strip()
    # Exclude non-person results
    if any(k in name.lower() for k in ["jobs", "top ", "hiring", "recruitment", "careers", "linkedin"]):
        return ""
    words = name.split()
    if len(words) < 2 or len(words) > 4:
        return ""
    return name

def main():
    all_results = []
    print(f"[*] Starting HR/Talent search across {len(TARGETS)} companies...")

    for t in TARGETS:
        cname = t["company"]
        dom = t["domain"]
        query = t["query"]
        print(f"\n[+] Searching for {cname} ({dom})...")

        raw = run_search(query, num_pages=1, gl="in", hl="en")
        try:
            data = json.loads(raw)
            items = data.get("response", [])
            valid_company_leads = []
            for item in items:
                link = item.get("link", "")
                if "linkedin.com/in/" not in link:
                    continue

                full_title = item.get("title", "")
                name = clean_name_from_title(full_title)
                if not name:
                    continue

                snippet = item.get("snippet", "")
                headline = full_title
                if " - " in full_title:
                    headline = full_title.split(" - ", 1)[1].split(" | ")[0]

                valid_company_leads.append({
                    "company": cname,
                    "domain": dom,
                    "name": name,
                    "title": headline,
                    "linkedin_url": link,
                    "snippet": snippet[:180]
                })

            print(f"    Found {len(valid_company_leads)} HR leads for {cname}")
            all_results.extend(valid_company_leads[:5])  # Keep top 3-5 per company
        except Exception as e:
            print(f"    Error parsing {cname}: {e}")

        time.sleep(1.0)

    out_file = Path("src/job_search_results/leads_and_startups/target_14_startups_hr.json")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2)

    print(f"\n[✓] Done! Saved total {len(all_results)} HR/Talent leads to {out_file}")

if __name__ == "__main__":
    main()
