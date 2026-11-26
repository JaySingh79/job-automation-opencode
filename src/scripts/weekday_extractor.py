#!/usr/bin/env python3
"""
Weekday Fresher Jobs Lightning-Fast Extractor
Utilizes Next.js SSG Data Endpoints (/_next/data/{buildId}/jobs/{path}.json)
Fetches and qualifies hundreds of fresher jobs in seconds.
"""

import os
import re
import json
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE_URL = "https://www.weekday.works"
DEFAULT_BUILD_ID = "kPSg2TKgSCHbj7utG3eud"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"

OUTPUT_DIR = os.path.join("src", "job_search_results", "weekday")
APPLIED_FILE = os.path.join("src", "applied", "weekday.json")

EXCLUDE_TITLE_KEYWORDS = [
    "senior", "sr.", "lead", "principal", "staff", "manager", "head", "director",
    "vp", "architect", "chief", "cto", "expert", "specialist", "partner", "founder",
    "ca articled", "chartered accountant", "sales", "business development", "telesales",
    "telecaller", "operations executive", "recruiter", "talent acquisition", "graphic designer",
    "video editor", "content creator", "accountant", "audit associate", "legal"
]

TECH_KEYWORDS = [
    "software", "sde", "developer", "engineer", "python", "ai", "ml", "machine learning",
    "data", "backend", "full stack", "fullstack", "frontend", "intern", "trainee",
    "graduate", "fresher", "nlp", "computer vision", "analytics", "qa", "test"
]

def get_build_id():
    """Fetch current Next.js buildId from Weekday homepage or return default."""
    try:
        req = urllib.request.Request(
            f"{BASE_URL}/jobs/fresher-jobs",
            headers={"User-Agent": USER_AGENT}
        )
        with urllib.request.urlopen(req, timeout=8) as res:
            html = res.read().decode("utf-8", errors="ignore")
            match = re.search(r'"buildId":"([a-zA-Z0-9_-]+)"', html)
            if match:
                return match.group(1)
    except Exception as e:
        print(f"[!] Warning: Could not detect live buildId ({e}), using fallback: {DEFAULT_BUILD_ID}")
    return DEFAULT_BUILD_ID

def fetch_feed(build_id, path_slug):
    """Fetch JSON data for a specific jobs feed path."""
    url = f"{BASE_URL}/_next/data/{build_id}/jobs/{path_slug}.json"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=10) as res:
            data = json.loads(res.read().decode("utf-8"))
            return data.get("pageProps", {}).get("jobs", [])
    except urllib.error.HTTPError as e:
        if e.code != 404:
            print(f"[!] Error fetching {path_slug}: HTTP {e.code}")
    except Exception as e:
        print(f"[!] Error fetching {path_slug}: {e}")
    return []

def is_qualified(job):
    """Strict evaluation against Fresher / SDE / AI / ML / Python / India criteria."""
    title = (job.get("title") or "").strip().lower()
    snippet = (job.get("snippet") or "").strip().lower()
    skills = [s.lower() for s in (job.get("skills") or [])]
    location = (job.get("location") or "").strip().lower()
    work_model = (job.get("workModel") or "").strip().lower()
    exp_str = (job.get("experience") or "").strip().lower()

    # Title exclusions
    for kw in EXCLUDE_TITLE_KEYWORDS:
        # Avoid false positives like "lead" matching "lead generation" if needed, but here simple matching
        if re.search(rf"\b{re.escape(kw)}\b", title):
            return False, f"Title excluded by keyword: {kw}"

    # Experience filter: Must be <= 2 years
    # Weekday exp examples: "0–1 yrs", "1+ yrs", "1–2 yrs", "0–2 yrs", "1–5 yrs", "2–4 yrs"
    if exp_str:
        # Check for 3+, 4+, 5+
        if re.search(r"[3-9]\+\s*yrs", exp_str):
            return False, f"Experience too high: {exp_str}"
        # If range like 3–6 yrs or 4-8 yrs
        range_match = re.search(r"(\d+)\s*[-–]\s*(\d+)\s*yrs", exp_str)
        if range_match:
            min_exp = int(range_match.group(1))
            if min_exp >= 3:
                return False, f"Min experience >= 3: {exp_str}"

    # Location filter: India or Remote
    is_india = any(loc in location for loc in [
        "india", "bengaluru", "bangalore", "hyderabad", "pune", "delhi", "mumbai",
        "gurgaon", "gurugram", "noida", "chennai", "kolkata", "ahmedabad", "remote"
    ])
    is_remote = "remote" in work_model or "remote" in location
    if not (is_india or is_remote):
        return False, f"Non-India location: {location}"

    # Tech stack / Title relevance
    combined_text = f"{title} {' '.join(skills)} {snippet}"
    has_tech = any(re.search(rf"\b{re.escape(k)}\b", combined_text) for k in TECH_KEYWORDS)
    if not has_tech:
        return False, "Non-tech or unrelated role"

    # Strict language rule: Skip pure Java/C++ if Python is absent
    exclusive_java_cpp = (
        ("java" in combined_text or "c++" in combined_text) and
        not any(t in combined_text for t in ["python", "machine learning", "data", "ai", "javascript", "react"])
    )
    if exclusive_java_cpp:
        return False, "Exclusive Java/C++ without Python/Data"

    # Freshness gate: Skip postings older than 60 days
    posted_at = (job.get("postedAt") or "").strip()
    if posted_at:
        try:
            posted_dt = datetime.fromisoformat(posted_at.replace("Z", "+00:00"))
            age_days = (datetime.now(timezone.utc) - posted_dt).days
            if age_days > 60:
                return False, f"Stale posting ({age_days}d old)"
        except Exception:
            pass

    return True, "Qualified"

def compute_priority_score(job):
    """Score jobs so AI/ML/DS/GenAI/Python roles rank highest."""
    title = (job.get("title") or "").lower()
    skills = " ".join(s.lower() for s in (job.get("skills") or []))
    snippet = (job.get("snippet") or "").lower()
    text = f"{title} {skills} {snippet}"

    score = 0
    if job.get("fastApply"):
        score += 50  # Tier 1 1-click native apply
    high_pri = ["ai", "ml", "machine learning", "deep learning", "data scien", "genai", "generative ai", "llm", "nlp", "computer vision", "pytorch", "tensorflow", "agentic", "langchain", "rag"]
    med_pri = ["python", "data analyst", "analytics", "data engineer", "backend", "fastapi"]
    for kw in high_pri:
        if kw in title:
            score += 30
        elif kw in text:
            score += 12
    for kw in med_pri:
        if kw in title:
            score += 15
        elif kw in text:
            score += 5
    return score

def normalize_url(u):
    return (u or "").split("?")[0].strip().rstrip("/")

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(APPLIED_FILE), exist_ok=True)

    # Load existing applied URLs/IDs
    applied_urls = set()
    if os.path.exists(APPLIED_FILE):
        try:
            with open(APPLIED_FILE, "r", encoding="utf-8") as f:
                applied_data = json.load(f)
                for item in applied_data:
                    if item.get("url"):
                        applied_urls.add(normalize_url(item["url"]))
                    if item.get("job_id"):
                        applied_urls.add(item["job_id"].strip())
        except Exception:
            pass

    print("[*] Starting Weekday Fresher Jobs Extraction...")
    build_id = get_build_id()
    print(f"[*] Using Next.js BuildId: {build_id}")

    # Build targets
    feed_paths = ["fresher-jobs"]
    for i in range(2, 51):
        feed_paths.append(f"fresher-jobs-{i}")

    feed_paths.append("it-fresher-jobs")
    for i in range(2, 26):
        feed_paths.append(f"it-fresher-jobs-{i}")

    targeted = [
        "python-developer-fresher-jobs",
        "data-analyst-fresher-jobs",
        "data-science-fresher-jobs",
        "machine-learning-fresher-jobs",
        "ai-ml-fresher-jobs",
        "software-engineer-fresher-jobs",
        "backend-developer-fresher-jobs",
        "remote-fresher-jobs",
        "internship-jobs"
    ]
    for cat in targeted:
        feed_paths.append(cat)
        for i in range(2, 11):
            feed_paths.append(f"{cat}-{i}")

    print(f"[*] Querying {len(feed_paths)} feed paths concurrently...")
    raw_jobs = []
    start_time = time.time()

    with ThreadPoolExecutor(max_workers=16) as executor:
        future_to_path = {executor.submit(fetch_feed, build_id, p): p for p in feed_paths}
        for future in as_completed(future_to_path):
            jobs = future.result()
            if jobs:
                raw_jobs.extend(jobs)

    elapsed = time.time() - start_time
    print(f"[+] Harvested {len(raw_jobs)} raw job records in {elapsed:.2f}s")

    # Deduplicate by ID
    unique_jobs = {}
    for j in raw_jobs:
        job_id = j.get("id") or normalize_url(j.get("url"))
        if job_id and job_id not in unique_jobs:
            unique_jobs[job_id] = j

    print(f"[+] Deduplicated to {len(unique_jobs)} distinct jobs.")

    # Filter qualified fresher jobs
    qualified_jobs = []
    skipped_reasons = {}

    for job in unique_jobs.values():
        job_url = job.get("url") or ""
        clean_url = normalize_url(job_url)
        jid = (job.get("id") or "").strip()
        if not clean_url:
            continue
        if clean_url in applied_urls or jid in applied_urls:
            skipped_reasons["Already applied"] = skipped_reasons.get("Already applied", 0) + 1
            continue

        ok, reason = is_qualified(job)
        if ok:
            job["apply_url"] = f"{clean_url}?tab=application"
            job["priority_score"] = compute_priority_score(job)
            qualified_jobs.append(job)
        else:
            skipped_reasons[reason] = skipped_reasons.get(reason, 0) + 1

    # Sort by priority_score descending (AI/ML/DS + fastApply first)
    qualified_jobs.sort(key=lambda x: x.get("priority_score", 0), reverse=True)
    fast_apply_jobs = [j for j in qualified_jobs if j.get("fastApply")]
    external_jobs = [j for j in qualified_jobs if not j.get("fastApply")]

    print(f"[+] Total Qualified Fresher Jobs: {len(qualified_jobs)} (fastApply={len(fast_apply_jobs)}, external={len(external_jobs)})")
    print(f"[*] Filter summary: {dict(list(skipped_reasons.items())[:8])}")

    # Save master list & fastApply list
    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    master_file = os.path.join(OUTPUT_DIR, f"weekday_fresher_harvest_{date_str}.json")
    with open(master_file, "w", encoding="utf-8") as f:
        json.dump(qualified_jobs, f, indent=2)
    print(f"[+] Saved master qualified jobs to: {master_file}")

    fast_file = os.path.join(OUTPUT_DIR, f"weekday_fast_apply_queue_{date_str}.json")
    with open(fast_file, "w", encoding="utf-8") as f:
        json.dump(fast_apply_jobs, f, indent=2)
    print(f"[+] Saved fastApply queue to: {fast_file}")

    # Split into 5 balanced batches (5-agent concurrency limit)
    num_batches = 5
    batches = [[] for _ in range(num_batches)]
    for idx, job in enumerate(qualified_jobs):
        batches[idx % num_batches].append(job)

    for i in range(num_batches):
        batch_file = os.path.join(OUTPUT_DIR, f"weekday_queue_batch{i+1}.json")
        with open(batch_file, "w", encoding="utf-8") as f:
            json.dump(batches[i], f, indent=2)
        print(f"[+] Batch {i+1}: {len(batches[i])} jobs -> {batch_file}")

    # Save summary manifest
    manifest = {
        "harvest_date": date_str,
        "build_id": build_id,
        "total_harvested": len(raw_jobs),
        "total_unique": len(unique_jobs),
        "total_qualified": len(qualified_jobs),
        "fast_apply_count": len(fast_apply_jobs),
        "external_count": len(external_jobs),
        "batch_counts": [len(b) for b in batches],
        "generated_at": datetime.now(timezone.utc).isoformat()
    }
    manifest_file = os.path.join(OUTPUT_DIR, "manifest.json")
    with open(manifest_file, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print("[+] Extraction and batch partitioning complete!")

if __name__ == "__main__":
    main()
