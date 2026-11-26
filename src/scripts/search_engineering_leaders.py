"""Canonical Engineering & AI/ML Talent Search and Email Permutation Script.

Supports fully parameterized dork construction, deduplication against prior harvests,
current employer verification, and weighted 10-permutation email generation.

Usage:
    uv run --no-project python src/scripts/search_engineering_leaders.py \\
        --targets "Navi:navi.com,Slice:sliceit.com,Whatfix:whatfix.com,Emergent:emergent.sh,UnifyApps:unifyapps.com,Rocketlane:rocketlane.com,Porter:porter.in" \\
        --min-per-company 15 \\
        --output src/job_search_results/leads_and_startups/target_7_startups_ai_ml_leads_wave2.json
"""

import argparse
import itertools
import json
import os
import re
import sys
import time
from pathlib import Path

# Add script directory to sys.path
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from serpapi_search import run_search
from email_permutation_engine import generate_permutations, parse_full_name

# Default dork generation templates
DEFAULT_TEMPLATES = [
    '{site} "at {company}" "{level}" -jobs',
    '{site} "{company}" "Present" "{level}" -jobs',
    '{site} "{company}" "{level}" "{role}" -jobs',
    '{site} "{company}" "{level} {role}" -jobs',
    '{site} "{company}" "{level}" "{location}" -jobs',
    '{site} "{company}" "{level}" -jobs',
]

DEFAULT_LEVELS = [
    "Lead",
    "Tech Lead",
    "Engineering Manager",
    "Principal",
    "Staff",
    "Director",
    "Head",
    "VP",
    "Architect",
    "Founding",
]

DEFAULT_ROLES = [
    "Data Science",
    "Machine Learning",
    "AI",
    "Engineering",
    "Platform",
    "Software",
    "Backend",
]

DEFAULT_LOCATIONS = [
    "Bengaluru",
    "India",
    "",
]

DEFAULT_ALIASES = {
    "navi": ["Navi Technologies", "Navi Finserve"],
    "slice": ["Garagepreneurs", "sliceit"],
    "whatfix": ["Whatfix Inc"],
    "emergent": ["emergent.sh", "Emergent YC S24"],
    "unifyapps": ["Unify Apps"],
    "rocketlane": ["Rocketlane Inc"],
    "porter": ["Resfeber Labs", "The Porter"],
}

DEFAULT_LEAD_KEYWORDS = [
    "lead", "principal", "staff", "manager", "head", "director", "vp",
    "vice president", "founding", "chief", "architect", "avp", "founder",
    "cto", "co-founder", "forward deployed"
]

DEFAULT_TECH_KEYWORDS = [
    "data science", "data scientist", "machine learning", "ml", "ai",
    "artificial intelligence", "deep learning", "nlp", "vision", "data",
    "engineering", "platform", "systems", "analytics", "software", "tech",
    "infrastructure", "backend", "full stack", "cloud"
]

KNOWN_NON_CURRENT_EMPLOYERS = [
    "walmart", "harness", "carwale", "synopsys", "persistent",
    "jiostar", "incomm", "razorpay", "werize", "arcesium",
    "factors", "epsilon", "applied", "cleartax", "ssn", "bureau",
    "google", "amazon", "microsoft", "meta", "flipkart", "swiggy", "zomato"
]

def construct_dorks(
    comp_name: str,
    comp_key: str,
    templates: list[str] = None,
    levels: list[str] = None,
    roles: list[str] = None,
    locations: list[str] = None,
    site_filter: str = None,
    custom_dorks: list[str] = None,
    alias_map: dict = None
) -> list[str]:
    """Construct a clean, deduplicated list of search dorks parameterized by inputs."""
    if custom_dorks:
        return [d.strip() for d in custom_dorks if d.strip()]

    templates = templates or DEFAULT_TEMPLATES
    levels = levels or DEFAULT_LEVELS
    roles = roles or DEFAULT_ROLES
    locations = locations or DEFAULT_LOCATIONS

    # Use global linkedin filter for remote/US/early-stage like emergent, otherwise regional
    if not site_filter:
        site_filter = "site:linkedin.com/in/" if comp_key == "emergent" else "site:in.linkedin.com/in/"

    alias_map = alias_map or DEFAULT_ALIASES
    company_variations = [comp_name]
    if comp_key in alias_map:
        company_variations.extend(alias_map[comp_key])

    dorks = []
    seen = set()

    for tmpl in templates:
        for comp in company_variations:
            for lvl in levels:
                # If template doesn't need role or location, generate directly
                has_role = "{role}" in tmpl
                has_loc = "{location}" in tmpl

                role_pool = roles if has_role else [""]
                loc_pool = locations if has_loc else [""]

                for r in role_pool:
                    for loc in loc_pool:
                        query = tmpl.format(
                            site=site_filter,
                            company=comp,
                            level=lvl,
                            role=r,
                            location=loc
                        )
                        # Clean multiple spaces or empty quoted strings like '""'
                        query = re.sub(r'""\s*', '', query)
                        query = re.sub(r'\s+', ' ', query).strip()
                        if query not in seen:
                            seen.add(query)
                            dorks.append(query)

    return dorks

def is_non_current_headline(title: str, comp_name: str, comp_key: str, alias_map: dict = None) -> bool:
    """Check if the headline explicitly indicates current employment at another company."""
    alias_map = alias_map or DEFAULT_ALIASES
    title_lower = title.lower()

    # Disambiguation for Navi vs Navi Mumbai
    if comp_key == "navi":
        if "navi mumbai" in title_lower or "airport" in title_lower:
            return True

    aliases = [comp_name.lower(), comp_key]
    if comp_key in alias_map:
        aliases.extend([a.lower() for a in alias_map[comp_key]])

    # Check for "at <other>" or "@ <other>"
    m = re.search(r'(?:at|@)\s+([A-Za-z0-9\s&.,-]+)', title)
    if m:
        other_co = m.group(1).strip().lower()
        other_co = re.split(r'[|,–—]', other_co)[0].strip()
        # If other_co does NOT contain any alias of the company
        if not any(a in other_co for a in aliases):
            generic_words = {"engineering", "tech", "india", "bengaluru", "bangalore", "chennai", "ai", "ml", "data", "work", "home", "stealth"}
            if other_co not in generic_words and len(other_co) >= 2:
                return True

    # Check for "ex-" or "formerly" or "past:"
    if any(f"ex-{a}" in title_lower or f"ex {a}" in title_lower or f"past: {a}" in title_lower for a in aliases):
        return True

    return False

def load_existing_dedup_records(base_dir: Path, exclude_file: str = ""):
    """Load all existing LinkedIn URLs and person names to guarantee zero duplication."""
    existing_urls = set()
    existing_names = set()
    if not base_dir.exists():
        return existing_urls, existing_names

    for fpath in base_dir.glob("*.json"):
        if fpath.name.startswith("raw_") or (exclude_file and fpath.name == exclude_file):
            continue
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                cdata = json.load(f)
                if isinstance(cdata, list):
                    for item in cdata:
                        url = item.get("linkedin_url") or item.get("linkedin") or ""
                        if url:
                            existing_urls.add(url.strip().lower())
                        name = item.get("name") or ""
                        if name:
                            existing_names.add(name.strip().lower())
        except Exception:
            pass

    return existing_urls, existing_names

def clean_person_name(full_title: str) -> str:
    """Extract clean person name from SERP headline string with pronoun and degree stripping."""
    title_clean = re.sub(r"\(.*?\)", "", full_title).strip()
    parts = re.split(r"[-|–—:]", title_clean)
    candidate_name = parts[0].strip()

    reject_tokens = [
        "jobs", "top ", "hiring", "careers", "linkedin", "whatfix", "navi",
        "slice", "porter", "emergent", "unifyapps", "rocketlane", "director",
        "manager", "lead", "head", "engineer", "scientist", "review", "salary",
        "fellow", "intern"
    ]
    if any(k in candidate_name.lower() for k in reject_tokens):
        return ""

    candidate_name = re.sub(r",?\s*(phd|mba|pmp|iit.*|ca|cfa)$", "", candidate_name, flags=re.IGNORECASE).strip()

    words = candidate_name.split()
    if len(words) < 2 or len(words) > 4:
        return ""
    return candidate_name

def extract_clean_designation(full_title: str, company: str) -> str:
    """Extract clean readable designation."""
    parts = re.split(r"[-|–—:]", full_title)
    if len(parts) > 1:
        desig = parts[1].strip()
        desig = desig.split("...")[0].strip()
        return desig
    return f"Engineering / AI Leader at {company}"

def search_engineering_decision_makers(
    targets: list[tuple[str, str]],
    output_path: Path,
    min_per_company: int = 15,
    lead_keywords: list[str] = None,
    tech_keywords: list[str] = None,
    dork_templates: list[str] = None,
    levels: list[str] = None,
    roles: list[str] = None,
    locations: list[str] = None,
    site_filter: str = None,
    custom_dorks: list[str] = None,
    company_aliases: dict = None
):
    """Execute search across targeted companies and compile verified leads satisfying per-company quota."""
    lead_kw = [k.lower() for k in (lead_keywords or DEFAULT_LEAD_KEYWORDS)]
    tech_kw = [k.lower() for k in (tech_keywords or DEFAULT_TECH_KEYWORDS)]

    leads_dir = output_path.parent
    existing_urls, existing_names = load_existing_dedup_records(leads_dir, output_path.name)
    print(f"Loaded {len(existing_urls)} existing URLs & {len(existing_names)} existing names for deduplication.")

    collected = []
    seen_urls = set(existing_urls)
    seen_names = set(existing_names)

    # Preserve already collected valid records if output exists
    if output_path.exists():
        try:
            with open(output_path, "r", encoding="utf-8") as f:
                prev_records = json.load(f)
                if isinstance(prev_records, list):
                    for rec in prev_records:
                        url = (rec.get("linkedin_url") or rec.get("linkedin") or "").strip()
                        name = (rec.get("name") or "").strip()
                        if url:
                            seen_urls.add(url.lower())
                        if name:
                            seen_names.add(name.lower())
                        collected.append(rec)
                    print(f"Preserved {len(collected)} already collected records from {output_path.name}")
        except Exception as e:
            print(f"Could not load previous output: {e}")

    for comp_name, comp_domain in targets:
        comp_key = comp_name.strip().lower()
        domain = comp_domain or f"{comp_key}.com"

        comp_leads = sum(1 for item in collected if item.get("company", "").strip().lower() == comp_key)
        print(f"\n================ Target: {comp_name} ({domain}) [Quota: {min_per_company}] (Existing: {comp_leads}) ================")
        if comp_leads >= min_per_company:
            print(f"  [>>>] Company {comp_name} already has {comp_leads} leads (>= {min_per_company}). Skipping search!")
            continue

        # Parameterized dork construction
        dorks = construct_dorks(
            comp_name=comp_name,
            comp_key=comp_key,
            templates=dork_templates,
            levels=levels,
            roles=roles,
            locations=locations,
            site_filter=site_filter,
            custom_dorks=custom_dorks,
            alias_map=company_aliases
        )
        print(f"  Generated {len(dorks)} parameterized search dorks for {comp_name}.")

        for query in dorks:
            if comp_leads >= min_per_company:
                print(f"  [>>>] Reached target quota of {min_per_company} leads for {comp_name}!")
                break

            print(f"  [Dork] {query}")
            raw_json = None
            for attempt in range(2):
                try:
                    raw_json = run_search(query, num_pages=1, gl="in", hl="en")
                    data = json.loads(raw_json)
                    break
                except Exception as e:
                    if attempt == 0:
                        time.sleep(1.2)
                    else:
                        print(f"    [!] Search error after retry: {e}")
                        data = {"response": []}

            results = data.get("response", [])
            for item in results:
                if comp_leads >= min_per_company:
                    break

                link = (item.get("link") or "").strip()
                if not link or "linkedin.com/in/" not in link or link.lower() in seen_urls:
                    continue

                title = (item.get("title") or "").strip()
                snippet = (item.get("snippet") or "").strip()
                name = clean_person_name(title)
                if not name or name.lower() in seen_names:
                    continue

                combined_text = (title + " " + snippet).lower()

                # Exclude former employees & explicit other company headlines
                if any(k in combined_text for k in [
                    f"ex-{comp_key}", f"ex {comp_key}", f"ex-{comp_name.lower()}",
                    f"past: {comp_key}", f"past · {comp_key}", f"former {comp_key}",
                    f"formerly {comp_key}", f"previously at {comp_key}"
                ]):
                    continue

                if is_non_current_headline(title, comp_name, comp_key, company_aliases):
                    continue

                if comp_key == "emergent":
                    emergent_lead_kw = lead_kw + ["engineer", "developer", "founding", "builder", "creator", "member", "fellow"]
                    has_lead = any(k in combined_text for k in emergent_lead_kw)
                else:
                    has_lead = any(k in combined_text for k in lead_kw)
                has_tech = any(k in combined_text for k in tech_kw)
                if not (has_lead and has_tech):
                    continue

                # Register as seen
                seen_urls.add(link.lower())
                seen_names.add(name.lower())

                # Parse name and generate 10 permutations
                first, last = parse_full_name(name)
                permutations = generate_permutations(first, last, domain)
                designation = extract_clean_designation(title, comp_name)

                entry = {
                    "company": comp_name,
                    "domain": domain,
                    "name": name,
                    "first_name": first.capitalize(),
                    "title": designation,
                    "linkedin_url": link,
                    "top_candidate_email": permutations[0]["email"] if isinstance(permutations[0], dict) else permutations[0],
                    "all_permutations": [p["email"] if isinstance(p, dict) else p for p in permutations]
                }
                collected.append(entry)
                comp_leads += 1
                print(f"    [{comp_leads}/{min_per_company}] Found: {name} ({first.capitalize()}) | {designation[:40]} | {entry['top_candidate_email']}")

            time.sleep(0.4)

        print(f"  Summary for {comp_name}: {comp_leads} leads verified.")

    print(f"\n=======================================================")
    print(f"Total verified leads across all companies: {len(collected)}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(collected, f, indent=2)

    print(f"Successfully saved output to: {output_path}")
    return collected

def main():
    parser = argparse.ArgumentParser(description="Discover Lead+ Engineering & AI/ML Talent with Parameterized Dork Construction.")
    parser.add_argument(
        "--targets",
        type=str,
        required=True,
        help="Comma-separated Company:Domain pairs (e.g. 'Navi:navi.com,Slice:sliceit.com')"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="src/job_search_results/leads_and_startups/target_7_startups_ai_ml_leads_wave2.json",
        help="Output JSON file path"
    )
    parser.add_argument(
        "--min-per-company",
        type=int,
        default=15,
        help="Target minimum number of qualified leads per company (default: 15)"
    )
    parser.add_argument(
        "--dork-templates",
        type=str,
        default=None,
        help="Pipe-separated dork templates with {site}, {company}, {level}, {role}, {location} placeholders"
    )
    parser.add_argument(
        "--levels",
        type=str,
        default=None,
        help="Comma-separated seniority levels (e.g. 'Lead,Tech Lead,Principal,Staff,Manager')"
    )
    parser.add_argument(
        "--roles",
        type=str,
        default=None,
        help="Comma-separated functional roles (e.g. 'Data Science,AI,Engineering,Backend')"
    )
    parser.add_argument(
        "--locations",
        type=str,
        default=None,
        help="Comma-separated locations (e.g. 'Bengaluru,India')"
    )
    parser.add_argument(
        "--site-filter",
        type=str,
        default=None,
        help="Custom site filter (e.g. 'site:in.linkedin.com/in/' or 'site:linkedin.com/in/')"
    )
    parser.add_argument(
        "--custom-dorks",
        type=str,
        default=None,
        help="Pipe-separated direct custom dorks to execute without template expansion"
    )

    args = parser.parse_args()

    target_pairs = []
    for item in args.targets.split(","):
        item = item.strip()
        if not item:
            continue
        if ":" in item:
            co, dom = item.split(":", 1)
            target_pairs.append((co.strip(), dom.strip()))
        else:
            target_pairs.append((item.strip(), f"{item.strip().lower()}.com"))

    templates = [t.strip() for t in args.dork_templates.split("|")] if args.dork_templates else None
    levels = [lvl.strip() for lvl in args.levels.split(",")] if args.levels else None
    roles = [r.strip() for r in args.roles.split(",")] if args.roles else None
    locations = [loc.strip() for loc in args.locations.split(",")] if args.locations else None
    custom_dorks = [cd.strip() for cd in args.custom_dorks.split("|")] if args.custom_dorks else None

    search_engineering_decision_makers(
        targets=target_pairs,
        output_path=Path(args.output),
        min_per_company=args.min_per_company,
        dork_templates=templates,
        levels=levels,
        roles=roles,
        locations=locations,
        site_filter=args.site_filter,
        custom_dorks=custom_dorks
    )

if __name__ == "__main__":
    main()
