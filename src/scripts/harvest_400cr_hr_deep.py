"""
Deep Harvest & Permutation Engine for 54 Funded Indian Startups & Unicorns.
Extracts up to 50 unique HR/Talent Acquisition professionals per company,
generates 10 empirical corporate permutations per person, and saves progress
incrementally with resume support.
"""
import argparse
import csv
import json
import os
import random
import re
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
WORKSPACE_DIR = SCRIPT_DIR.parent.parent
sys.path.insert(0, str(SCRIPT_DIR))

import email_permutation_engine
import serpapi_search

# Paths
DOMAIN_MAP_FILE = WORKSPACE_DIR / "src/job_search_results/leads_and_startups/company_domain_map_400cr.json"
MASTER_14_FILE = WORKSPACE_DIR / "src/job_search_results/leads_and_startups/target_14_startups_hr_master.json"
CHECKPOINT_FILE = WORKSPACE_DIR / "src/application_progress/ashby_lever_greenhouse/funded_400cr_hr_checkpoint.json"
OUTPUT_JSON = WORKSPACE_DIR / "src/job_search_results/leads_and_startups/funded_400cr_hr_emails.json"
OUTPUT_CSV = WORKSPACE_DIR / "src/contacts/funded_400cr_hr_primary_contacts.csv"
SUMMARY_FILE = WORKSPACE_DIR / "src/application_progress/ashby_lever_greenhouse/funded_400cr_hr_summary.json"

HR_KEYWORDS = {
    "talent", "recruiter", "recruiting", "recruitment", "hr", "hrbp",
    "human resources", "human resource", "people", "staffing", "sourcer", "sourcing",
    "hiring", "headhunter", "talent acquisition", "people partner", "talent partner"
}

REJECT_NAME_TOKENS = {
    "jobs", "top ", "hiring", "careers", "linkedin", "review", "salary",
    "fellow", "intern", "interview", "openings", "solutions", "services",
    "technologies", "private", "limited", "company", "india", "pvt", "ltd"
}

REJECT_TITLE_TOKENS = {
    "intern", "internship", "trainee", "student", "aspirant", "ex-", "former"
}

# High-density LinkedIn dorks across diverse HR & talent verticals
QUERY_TEMPLATES = [
    'site:linkedin.com/in/ "{term}" "Talent Acquisition"',
    'site:linkedin.com/in/ "{term}" "Technical Recruiter"',
    'site:linkedin.com/in/ "{term}" "HRBP"',
    'site:linkedin.com/in/ "{term}" "Recruiter"',
    'site:linkedin.com/in/ "{term}" "Human Resources"',
    'site:linkedin.com/in/ "{term}" "People Operations"',
    'site:linkedin.com/in/ "{term}" "Talent Partner"',
    'site:linkedin.com/in/ "{term}" "Head of HR"',
    'site:linkedin.com/in/ "{term}" "People & Culture"',
    'site:linkedin.com/in/ "{term}" "Campus Hiring"',
    'site:linkedin.com/in/ "{term}" "Talent Lead"',
    'site:linkedin.com/in/ "{term}" "Talent Specialist"',
]


def clean_name_token(token: str) -> str:
    return re.sub(r"[^A-Za-z'-]", "", token).strip()


def parse_person_name(headline: str) -> Optional[Tuple[str, str, str]]:
    """Extract (full_name, first_name, last_name) from SERP headline."""
    cleaned = re.sub(r"\(.*?\)", "", headline).strip()
    parts = re.split(r"[-|–—:]", cleaned)
    if not parts:
        return None
    raw_name = parts[0].strip()

    raw_lower = raw_name.lower()
    if any(tok in raw_lower for tok in REJECT_NAME_TOKENS):
        return None

    raw_name = re.sub(r",?\s*(phd|mba|pmp|ca|cfa|shrm.*|hr|phr|sphr)$", "", raw_name, flags=re.IGNORECASE).strip()
    raw_name = re.sub(r"^(dr\.|ca\.|mr\.|ms\.|mrs\.)\s+", "", raw_name, flags=re.IGNORECASE).strip()

    tokens = [clean_name_token(t) for t in raw_name.split() if t]
    tokens = [t for t in tokens if len(t) >= 2]

    if len(tokens) < 2 or len(tokens) > 4:
        return None

    first_name = tokens[0].capitalize()
    last_name = tokens[-1].capitalize()
    full_name = f"{first_name} {last_name}"
    return full_name, first_name, last_name


def extract_designation(headline: str, company: str) -> str:
    """Extract clean designation from headline."""
    parts = re.split(r"[-|–—:]", headline)
    if len(parts) > 1:
        desig = parts[1].strip()
        desig = desig.split("...")[0].strip()
        desig = re.sub(rf"(?:at|@)\s+{re.escape(company)}.*", "", desig, flags=re.IGNORECASE).strip()
        desig = re.sub(r"[|–—].*", "", desig).strip()
        if desig:
            return desig
    return f"Talent Acquisition / HR at {company}"


def is_hr_relevant(title: str, snippet: str) -> bool:
    """Check if profile is HR/Recruitment/People related and not an intern."""
    text = (title + " " + snippet).lower()
    if not any(k in text for k in HR_KEYWORDS):
        return False
    title_lower = title.lower()
    if any(tok in title_lower for tok in REJECT_TITLE_TOKENS):
        return False
    return True


def is_non_current_employee(headline: str, snippet: str, search_term: str) -> bool:
    """Check if person has moved on to another company."""
    combined = (headline + " " + snippet).lower()
    term_lower = search_term.lower()

    if re.search(rf"\b(?:ex|former|past)[-\s]+{re.escape(term_lower)}\b", combined):
        return True

    m = re.search(r'(?:at|@)\s+([A-Za-z0-9\s&.,-]+)', headline)
    if m:
        other = m.group(1).strip().lower()
        other = re.split(r'[|,–—]', other)[0].strip()
        if other and term_lower not in other and len(other) >= 3:
            generic = {"india", "bengaluru", "bangalore", "mumbai", "delhi", "gurugram", "remote", "stealth"}
            if other not in generic:
                return True

    return False


def canonicalize_linkedin_url(url: str) -> str:
    """Strip query parameters and standardize LinkedIn profile URL."""
    url = url.split("?")[0].strip()
    url = re.sub(r"^http://", "https://", url)
    return url.rstrip("/")


def load_master_contacts() -> Dict[str, List[dict]]:
    """Load pre-existing verified HR contacts from target_14_startups_hr_master.json."""
    if not MASTER_14_FILE.exists():
        return {}
    try:
        with open(MASTER_14_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        by_company: Dict[str, List[dict]] = {}
        for c in data:
            comp = c.get("company", "").strip()
            if not comp:
                continue
            if comp not in by_company:
                by_company[comp] = []
            by_company[comp].append(c)
        return by_company
    except Exception as e:
        print(f"Warning: Could not read master 14 file: {e}")
        return {}


def load_checkpoint() -> Dict[str, dict]:
    """Load incremental checkpoint file, pruning empty placeholders."""
    if not CHECKPOINT_FILE.exists():
        return {}
    try:
        with open(CHECKPOINT_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        # Filter out failed 0-contact entries so they can be re-harvested
        pruned = {k: v for k, v in data.items() if v.get("contacts_count", 0) > 0}
        return pruned
    except Exception as e:
        print(f"Warning: Failed to load checkpoint: {e}")
        return {}


def save_checkpoint(checkpoint: Dict[str, dict]):
    """Save checkpoint atomically."""
    CHECKPOINT_FILE.parent.mkdir(parents=True, exist_ok=True)
    temp_file = CHECKPOINT_FILE.with_suffix(".tmp")
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(checkpoint, f, indent=2)
    os.replace(temp_file, CHECKPOINT_FILE)


def harvest_company_hr(
    company_name: str,
    domain: str,
    search_term: str,
    target_count: int = 50,
    existing_contacts: Optional[List[dict]] = None,
    checkpoint_contacts: Optional[List[dict]] = None,
    delay: float = 1.2,
) -> dict:
    """Harvest up to target_count unique HR contacts for a single company."""
    print(f"\n=======================================================", flush=True)
    print(f" Harvesting: {company_name} | Domain: {domain} | Target: {target_count}", flush=True)
    print(f"=======================================================", flush=True)

    contacts_by_url: Dict[str, dict] = {}

    # Seed with existing contacts from checkpoint first, then master
    seed_pool = []
    if checkpoint_contacts:
        seed_pool.extend(checkpoint_contacts)
    if existing_contacts:
        seed_pool.extend(existing_contacts)

    for ec in seed_pool:
        url = canonicalize_linkedin_url(ec.get("linkedin_url", ""))
        name = ec.get("name", "")
        first = ec.get("first_name", "")
        last = ec.get("last_name", "")
        if not first or not last:
            parsed = parse_person_name(name)
            if parsed:
                _, first, last = parsed

        if url and first and last and url not in contacts_by_url:
            perms = ec.get("all_permutations") or ec.get("permutations")
            if not perms:
                perms = email_permutation_engine.generate_permutations(first, last, domain)

            contacts_by_url[url] = {
                "name": name,
                "first_name": first,
                "last_name": last,
                "title": ec.get("title", f"Talent Acquisition at {company_name}"),
                "linkedin_url": url,
                "top_candidate_email": perms[0]["email"] if perms else f"{first.lower()}.{last.lower()}@{domain}",
                "permutations": perms,
            }

    print(f"  Pre-loaded {len(contacts_by_url)} verified contacts.", flush=True)

    if len(contacts_by_url) >= target_count:
        print(f"  Target already met ({len(contacts_by_url)} >= {target_count}).", flush=True)
        return {
            "company": company_name,
            "domain": domain,
            "search_term": search_term,
            "target_reached": True,
            "contacts_count": len(contacts_by_url),
            "total_emails": len(contacts_by_url) * 10,
            "contacts": list(contacts_by_url.values())[:target_count],
        }

    # Execute search templates with 1-page efficiency (1 credit = 10 items)
    for tmpl in QUERY_TEMPLATES:
        if len(contacts_by_url) >= target_count:
            break

        query = tmpl.format(term=search_term)
        print(f"  Query: {query}", flush=True)
        try:
            items = serpapi_search.run_search_items(query, num_pages=1)
        except Exception as e:
            print(f"    SERP API Error: {e}", flush=True)
            if "429" in str(e) or "out of searches" in str(e).lower():
                print("    QUOTA LIMIT HIT! Aborting search loop gracefully.", flush=True)
                break
            items = []

        new_in_query = 0
        for it in items:
            link = it.get("link", "")
            if "linkedin.com/in/" not in link:
                continue

            url = canonicalize_linkedin_url(link)
            if url in contacts_by_url:
                continue

            title = it.get("title", "")
            snippet = it.get("snippet", "")

            if not is_hr_relevant(title, snippet):
                continue
            if is_non_current_employee(title, snippet, search_term):
                continue

            parsed = parse_person_name(title)
            if not parsed:
                continue
            full_name, first_name, last_name = parsed
            designation = extract_designation(title, search_term)

            perms = email_permutation_engine.generate_permutations(first_name, last_name, domain)
            top_email = perms[0]["email"] if perms else f"{first_name.lower()}.{last_name.lower()}@{domain}"

            contacts_by_url[url] = {
                "name": full_name,
                "first_name": first_name,
                "last_name": last_name,
                "title": designation,
                "linkedin_url": url,
                "top_candidate_email": top_email,
                "permutations": perms,
            }
            new_in_query += 1

            if len(contacts_by_url) >= target_count:
                break

        print(f"    Yielded {new_in_query} new valid contacts (Total: {len(contacts_by_url)}/{target_count})", flush=True)
        time.sleep(delay + random.uniform(0.2, 0.6))

    final_contacts = list(contacts_by_url.values())[:target_count]
    reached = len(final_contacts) >= target_count
    print(f"  Completed {company_name}: Final Yield = {len(final_contacts)} contacts, {len(final_contacts) * 10} emails.", flush=True)

    return {
        "company": company_name,
        "domain": domain,
        "search_term": search_term,
        "target_reached": reached,
        "contacts_count": len(final_contacts),
        "total_emails": len(final_contacts) * 10,
        "contacts": final_contacts,
    }


def export_master_files(checkpoint: Dict[str, dict]):
    """Consolidate checkpoint data and write master JSON, CSV, and summary."""
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY_FILE.parent.mkdir(parents=True, exist_ok=True)

    master_list = [c for c in checkpoint.values() if c.get("contacts_count", 0) > 0]
    total_contacts = sum(c.get("contacts_count", 0) for c in master_list)
    total_emails = sum(c.get("total_emails", 0) for c in master_list)

    # 1. Master JSON
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump({
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "total_companies": len(master_list),
            "total_contacts": total_contacts,
            "total_email_permutations": total_emails,
            "companies": master_list,
        }, f, indent=2)
    print(f"\nSaved Master JSON to: {OUTPUT_JSON}", flush=True)

    # 2. Master Flat CSV
    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Company", "Domain", "Name", "First Name", "Last Name", "Title", "LinkedIn URL", "Primary Candidate Email", "Total Permutations"])
        for comp in master_list:
            c_name = comp.get("company", "")
            domain = comp.get("domain", "")
            for c in comp.get("contacts", []):
                writer.writerow([
                    c_name,
                    domain,
                    c.get("name", ""),
                    c.get("first_name", ""),
                    c.get("last_name", ""),
                    c.get("title", ""),
                    c.get("linkedin_url", ""),
                    c.get("top_candidate_email", ""),
                    len(c.get("permutations", [])),
                ])
    print(f"Saved Master CSV to: {OUTPUT_CSV}", flush=True)

    # 3. Summary Report
    summary = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "companies_processed": len(master_list),
        "total_contacts": total_contacts,
        "total_candidate_emails": total_emails,
        "companies": [
            {
                "company": c.get("company"),
                "domain": c.get("domain"),
                "contacts": c.get("contacts_count"),
                "emails": c.get("total_emails"),
                "target_reached": c.get("target_reached"),
            }
            for c in master_list
        ]
    }
    with open(SUMMARY_FILE, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(f"Saved Summary to: {SUMMARY_FILE}", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Harvest 50 HR contacts per company for 54 Indian Startups")
    parser.add_argument("--batch", type=str, default="all", help="Batch number (1 to 5, or 'all')")
    parser.add_argument("--company", type=str, default=None, help="Specific company name to harvest")
    parser.add_argument("--target", type=int, default=50, help="Target HR contacts per company (default: 50)")
    parser.add_argument("--delay", type=float, default=1.2, help="Delay between SERP queries in seconds")
    parser.add_argument("--force", action="store_true", help="Force re-harvest even if in checkpoint")
    parser.add_argument("--targets", type=str, default=None, help="Optional comma-separated Company:Domain pairs")
    parser.add_argument("--output", type=str, default=None, help="Optional custom output JSON path")
    parser.add_argument("--site-filter", type=str, default="site:in.linkedin.com/in/", help="LinkedIn site filter (default: site:in.linkedin.com/in/)")
    args = parser.parse_args()

    if args.site_filter:
        global QUERY_TEMPLATES
        QUERY_TEMPLATES = [q.replace("site:linkedin.com/in/", args.site_filter) for q in QUERY_TEMPLATES]

    if args.targets:
        custom_results = []
        for item in args.targets.split(","):
            item = item.strip()
            if not item:
                continue
            if ":" in item:
                co, dom = item.split(":", 1)
                comp_name, domain = co.strip(), dom.strip()
            else:
                comp_name, domain = item.strip(), f"{item.strip().lower()}.com"
            res = harvest_company_hr(
                company_name=comp_name,
                domain=domain,
                search_term=comp_name,
                target_count=args.target,
                delay=args.delay,
            )
            custom_results.append(res)
        out_path = Path(args.output) if args.output else OUTPUT_JSON
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(custom_results, f, indent=2)
        print(f"Saved custom HR harvest to: {out_path}", flush=True)
        return

    with open(DOMAIN_MAP_FILE, "r", encoding="utf-8") as f:
        domain_map = json.load(f)

    all_companies = list(domain_map.keys())
    print(f"Total companies in registry: {len(all_companies)}", flush=True)

    if args.company:
        targets = [c for c in all_companies if c.lower() == args.company.lower()]
        if not targets:
            print(f"Company '{args.company}' not found in registry.", flush=True)
            return
    elif args.batch == "all":
        targets = all_companies
    else:
        b_idx = int(args.batch)
        batch_size = 11
        start = (b_idx - 1) * batch_size
        end = min(start + batch_size, len(all_companies))
        targets = all_companies[start:end]
        print(f"Selected Batch {b_idx}: Companies {start} to {end} ({len(targets)} companies)", flush=True)

    print(f"Target companies for this run: {targets}", flush=True)

    master_contacts = load_master_contacts()
    checkpoint = load_checkpoint()

    for idx, comp_name in enumerate(targets, 1):
        comp_info = domain_map[comp_name]
        domain = comp_info["domain"]
        search_term = comp_info["search_term"]

        # Check if company already reached target in checkpoint
        existing_cp = checkpoint.get(comp_name)
        if not args.force and existing_cp and existing_cp.get("contacts_count", 0) >= args.target:
            print(f"[{idx}/{len(targets)}] {comp_name} already reached target ({existing_cp['contacts_count']}/{args.target}). Skipping.", flush=True)
            continue

        existing_master = master_contacts.get(comp_name)
        existing_cp_contacts = existing_cp.get("contacts") if existing_cp else None

        result = harvest_company_hr(
            company_name=comp_name,
            domain=domain,
            search_term=search_term,
            target_count=args.target,
            existing_contacts=existing_master,
            checkpoint_contacts=existing_cp_contacts,
            delay=args.delay,
        )

        checkpoint[comp_name] = result
        save_checkpoint(checkpoint)
        print(f"  [Checkpoint Updated] Total active companies in checkpoint: {len(checkpoint)}", flush=True)

    export_master_files(checkpoint)


if __name__ == "__main__":
    main()
