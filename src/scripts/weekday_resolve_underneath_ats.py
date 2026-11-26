#!/usr/bin/env python3
"""
Weekday Underneath ATS Career URL Extractor
Resolves exact careersPageLink for all external (fastApply=False) fresher jobs
and categorizes them into their respective subagent search result folders.
"""

import os
import re
import json
import time
import urllib.request
import urllib.error
import argparse
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed

DEFAULT_BUILD_ID = "-0uncBQ8SMEce1yNKfyov"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"

DEFAULT_HARVEST_FILE = os.path.join(
    "src", "job_search_results", "weekday",
    f"weekday_fresher_harvest_{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.json"
)

# Destination folders per workspace rules
WORKDAY_DIR = os.path.join("src", "job_search_results", "workday")
ATS_DIR = os.path.join("src", "job_search_results", "ashby_lever_greenhouse")
EIGHTFOLD_DIR = os.path.join("src", "job_search_results", "eightfold")
AVATURE_DIR = os.path.join("src", "job_search_results", "avature")
SUCCESSFACTORS_DIR = os.path.join("src", "job_search_results", "successfactors")
DIRECT_CO_DIR = os.path.join("src", "job_search_results", "weekday")

def get_jobs_build_id(sample_slug=None):
    target = f"https://jobs.weekday.works/{sample_slug}" if sample_slug else "https://jobs.weekday.works"
    try:
        req = urllib.request.Request(target, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=8) as res:
            html = res.read().decode("utf-8", errors="ignore")
            m = re.search(r'"buildId":"([a-zA-Z0-9_-]+)"', html)
            if m:
                return m.group(1)
    except Exception:
        pass
    return DEFAULT_BUILD_ID

def fetch_job_details(build_id, slug):
    url = f"https://jobs.weekday.works/_next/data/{build_id}/{slug}.json"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=8) as res:
            data = json.loads(res.read().decode("utf-8"))
            return slug, data.get("pageProps", {}).get("jobDetails")
    except Exception:
        return slug, None

def categorize_ats(url):
    u = (url or "").lower()
    if "myworkdayjobs.com" in u:
        return "workday"
    elif "ashbyhq.com" in u or "ashby.com" in u or "lever.co" in u or "greenhouse.io" in u:
        return "ashby_lever_greenhouse"
    elif "eightfold.ai" in u:
        return "eightfold"
    elif "avature.net" in u or "/careers/" in u:
        return "avature"
    elif "successfactors.com" in u or "jobs.sap.com" in u:
        return "successfactors"
    return "company_direct"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default=DEFAULT_HARVEST_FILE, help="Path to weekday harvest JSON")
    args = parser.parse_args()

    harvest_file = args.input
    if not os.path.exists(harvest_file):
        print(f"[!] Harvest file not found: {harvest_file}")
        return

    with open(harvest_file, "r", encoding="utf-8") as f:
        all_jobs = json.load(f)

    external_jobs = [j for j in all_jobs if not j.get("fastApply")]
    print(f"[*] Found {len(external_jobs)} external (fastApply=False) qualified fresher jobs.")

    slugs = []
    slug_map = {}
    for j in external_jobs:
        url = j.get("url") or ""
        slug = url.split("?")[0].rstrip("/").split("/")[-1]
        if slug:
            slugs.append(slug)
            slug_map[slug] = j

    build_id = get_jobs_build_id(slugs[0] if slugs else None)
    print(f"[*] Using jobs.weekday.works BuildId: {build_id}")
    print(f"[*] Concurrently resolving exact underneath career links for {len(slugs)} jobs...")
    start_time = time.time()

    resolved_count = 0
    workday_jobs = []
    ats_jobs = []
    eightfold_jobs = []
    avature_jobs = []
    sf_jobs = []
    direct_jobs = []

    with ThreadPoolExecutor(max_workers=16) as executor:
        future_to_slug = {executor.submit(fetch_job_details, build_id, s): s for s in slugs}
        for future in as_completed(future_to_slug):
            slug, details = future.result()
            if not details:
                continue

            orig_job = slug_map.get(slug, {})
            careers_url = details.get("careersPageLink") or details.get("directJobLink")
            if not careers_url:
                continue

            resolved_count += 1
            ats_type = categorize_ats(careers_url)

            record = {
                "id": slug,
                "title": details.get("jobTitle") or orig_job.get("title"),
                "company": details.get("companyName") or orig_job.get("company"),
                "location": details.get("locationList") or orig_job.get("location"),
                "experience": details.get("minimumExperience") or orig_job.get("experience"),
                "salary": details.get("minimumSalary") or orig_job.get("salary"),
                "weekday_url": orig_job.get("url"),
                "careers_url": careers_url,
                "ats_category": ats_type,
                "skills": details.get("skills") or orig_job.get("skills"),
                "priority_score": orig_job.get("priority_score", 0),
                "postedAt": orig_job.get("postedAt")
            }

            if ats_type == "workday":
                workday_jobs.append(record)
            elif ats_type == "ashby_lever_greenhouse":
                ats_jobs.append(record)
            elif ats_type == "eightfold":
                eightfold_jobs.append(record)
            elif ats_type == "avature":
                avature_jobs.append(record)
            elif ats_type == "successfactors":
                sf_jobs.append(record)
            else:
                direct_jobs.append(record)

    for lst in (workday_jobs, ats_jobs, eightfold_jobs, avature_jobs, sf_jobs, direct_jobs):
        lst.sort(key=lambda x: x.get("priority_score", 0), reverse=True)

    elapsed = time.time() - start_time
    print(f"[+] Successfully resolved {resolved_count}/{len(slugs)} underneath URLs in {elapsed:.2f}s!")
    print(f"    - Ashby / Lever / Greenhouse Jobs: {len(ats_jobs)}")
    print(f"    - Workday Jobs: {len(workday_jobs)}")
    print(f"    - Eightfold Jobs: {len(eightfold_jobs)}")
    print(f"    - Avature Jobs: {len(avature_jobs)}")
    print(f"    - SuccessFactors Jobs: {len(sf_jobs)}")
    print(f"    - Direct Company Career Jobs: {len(direct_jobs)}")

    # Save to designated subfolders per GEMINI.md rules
    for d in (WORKDAY_DIR, ATS_DIR, EIGHTFOLD_DIR, AVATURE_DIR, SUCCESSFACTORS_DIR, DIRECT_CO_DIR):
        os.makedirs(d, exist_ok=True)

    with open(os.path.join(WORKDAY_DIR, "weekday_harvested_workday_jobs.json"), "w", encoding="utf-8") as f:
        json.dump(workday_jobs, f, indent=2)

    with open(os.path.join(ATS_DIR, "weekday_harvested_ats_jobs.json"), "w", encoding="utf-8") as f:
        json.dump(ats_jobs, f, indent=2)

    with open(os.path.join(EIGHTFOLD_DIR, "weekday_harvested_eightfold_jobs.json"), "w", encoding="utf-8") as f:
        json.dump(eightfold_jobs, f, indent=2)

    with open(os.path.join(AVATURE_DIR, "weekday_harvested_avature_jobs.json"), "w", encoding="utf-8") as f:
        json.dump(avature_jobs, f, indent=2)

    with open(os.path.join(SUCCESSFACTORS_DIR, "weekday_harvested_successfactors_jobs.json"), "w", encoding="utf-8") as f:
        json.dump(sf_jobs, f, indent=2)

    with open(os.path.join(DIRECT_CO_DIR, "weekday_external_direct_company_urls.json"), "w", encoding="utf-8") as f:
        json.dump(direct_jobs, f, indent=2)

    print("[+] All resolved underneath URLs saved strictly into designated board subfolders!")

if __name__ == "__main__":
    main()
