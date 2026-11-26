#!/usr/bin/env python3
"""
Build a fresh, live-verified, deduplicated queue of India-only fresher (0-2 YoE)
AI/ML/DS (Tier 1) + SDE/Backend (Tier 2) jobs across Ashby, Lever, and Greenhouse.

Outputs:
  - src/job_search_results/ashby_lever_greenhouse/2026-11-21-india-fresher-queue.json
  - src/job_search_results/ashby_lever_greenhouse/shards/shard_{1..N}.json
"""
from __future__ import annotations

import argparse
import json
import re
import ssl
import sys
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(r"D:\Projects\PRACTICE\firecrawl_test")
sys.path.insert(0, str(ROOT / "src" / "scripts"))

from harvest_fresh_300_ats import (
    BLOCK_GEO,
    INDIA_CITIES,
    classify_title,
    fetch_json,
    load_applied_set,
)
from board_api_harvest_v2 import EXTRA_ORGS

OUT_DIR = ROOT / "src" / "job_search_results" / "ashby_lever_greenhouse"
SHARDS_DIR = OUT_DIR / "shards"
OUT_QUEUE = OUT_DIR / "2026-11-21-india-fresher-queue.json"

LEVEL_2_PLUS = re.compile(
    r"(?:\b(?:ii|iii|iv|v|2|3|4|5)\b|sde[-\s]*(?:2|3|ii|iii)|level\s*(?:2|3|ii|iii))",
    re.I,
)

EXCL_NOISE = re.compile(
    r"(?:ai trainers network|hr intern|recruitment coordinator|salesforce|netsuite|alteryx|"
    r"fluent oms|fluent commerce|workday extend|cobol|ruby|ror\b|\.net\b|php\b|java\b|"
    r"success manager|delivery manager|program manager|project coordinator|product manager|"
    r"business analyst|aerodynamics|hardware engineering|robot teleoperator|interview coordination|"
    r"sdr intern|founder.?s office|developer advocate|program advisor|salsify|datastage|"
    r"quality control specialist|actimize|shopify|rust\b|golang|go developer|ios\b|android\b)",
    re.I,
)


def is_india_only_location(loc_str: str) -> bool:
    if not loc_str:
        return False
    l = loc_str.lower()
    has_india = any(city in l for city in INDIA_CITIES)
    if not has_india:
        return False
    # Reject multi-country non-India unless India is explicitly present without US/UK-only markers
    if any(m in l for m in ["us only", "uk only", "canada only", "eu only"]):
        return False
    return True


def is_fresher_title(title: str) -> tuple[str | None, str | None, int]:
    t_clean, cat = classify_title(title)
    if not t_clean:
        return None, None, 99
    if LEVEL_2_PLUS.search(t_clean) or EXCL_NOISE.search(t_clean):
        return None, None, 99
    tier = 1 if cat in ("GenAI_LLM", "Machine_Learning", "ML_Vision", "Data_Science") else 2
    return t_clean, cat, tier


def load_all_applied_and_audited() -> set[str]:
    applied = load_applied_set()
    audit_files = [
        ROOT / "src/application_progress/ashby_lever_greenhouse/2026-11-06-200-submit-audit.jsonl",
        ROOT / "src/application_progress/ashby_lever_greenhouse/2026-11-07-fast-submit-audit.jsonl",
        ROOT / "src/application_progress/ashby_lever_greenhouse/universal_ats_submit_audit.jsonl",
        ROOT / "src/application_progress/ashby_lever_greenhouse/2026-11-21-200-audit.jsonl",
    ]
    for af in audit_files:
        if af.exists():
            for line in af.read_text(encoding="utf-8", errors="replace").splitlines():
                if not line.strip():
                    continue
                try:
                    rec = json.loads(line)
                    u = (rec.get("url") or "").strip().lower().rstrip("/")
                    st = rec.get("status", "")
                    sub = rec.get("submit_status", "")
                    if u and (
                        sub in ("CONFIRMED_APPLIED", "SUBMIT_CLICKED_PENDING", "AWAITING_HUMAN_CAPTCHA")
                        or (sub == "SUBMIT_CLICKED_UNCONFIRMED" and "2026-11-21" not in str(af))
                        or st == "SKIPPED_DEAD"
                        or (st == "VALIDATION_INCOMPLETE" and any(x in u for x in ("stripe.com", "rubrik.com", "/stripe/", "/rubrik/", "/nasdaq/", "/turing/", "/waymo/", "/okta/")))
                        or (sub == "SUBMIT_CLICKED_UNCONFIRMED" and any(x in u for x in ("rubrik", "okta", "waymo")))
                    ):
                        applied.add(u)
                except Exception:
                    pass
    return applied


def collect_known_orgs() -> dict[str, set[str]]:
    orgs: dict[str, set[str]] = {"ashby": set(), "lever": set(), "greenhouse": set()}
    for p, lst in EXTRA_ORGS.items():
        orgs[p].update(o.lower() for o in lst)

    for extra_name in ("2026-11-21-extra-orgs.json", "2026-11-21-probed-orgs.json", "2026-11-21-more-orgs.json", "2026-11-21-web-orgs.json"):
        extra_fp = OUT_DIR / extra_name
        if extra_fp.exists():
            try:
                ed = json.loads(extra_fp.read_text(encoding="utf-8"))
                src_dict = ed.get("orgs", ed) if isinstance(ed, dict) else {}
                if isinstance(src_dict, dict):
                    for p, lst in src_dict.items():
                        if p in orgs and isinstance(lst, list):
                            orgs[p].update(o.lower() for o in lst)
            except Exception:
                pass

    # Mine org slugs from existing ashby_lever_greenhouse search result files
    for fp in OUT_DIR.glob("*.json"):
        try:
            data = json.loads(fp.read_text(encoding="utf-8", errors="replace"))
            items = data.get("jobs", data) if isinstance(data, dict) else data
            if not isinstance(items, list):
                continue
            for it in items:
                if not isinstance(it, dict):
                    continue
                u = it.get("url") or ""
                if m := re.search(r"jobs\.ashbyhq\.com/([A-Za-z0-9_.-]+)", u, re.I):
                    orgs["ashby"].add(m.group(1).lower())
                elif m := re.search(r"(?:jobs\.)?lever\.co/([A-Za-z0-9_.-]+)", u, re.I):
                    orgs["lever"].add(m.group(1).lower())
                elif m := re.search(r"(?:job-boards\.|boards\.)?greenhouse\.io/([A-Za-z0-9_-]+)", u, re.I):
                    orgs["greenhouse"].add(m.group(1).lower())
        except Exception:
            pass

    # Auto-discover org slugs from live public GitHub job feeds (zero manual edits)
    feed_urls = [
        "https://raw.githubusercontent.com/SimplifyJobs/Summer2025-Internships/dev/.github/scripts/listings.json",
        "https://raw.githubusercontent.com/SimplifyJobs/New-Grad-Positions/dev/.github/scripts/listings.json",
        "https://raw.githubusercontent.com/vanshb03/New-Grad-2026/main/.github/scripts/listings.json",
    ]
    ctx = ssl.create_default_context()
    for fu in feed_urls:
        try:
            req = urllib.request.Request(fu, headers={"User-Agent": "Mozilla/5.0"})
            raw = urllib.request.urlopen(req, timeout=8, context=ctx).read().decode("utf-8", "ignore")
            for m in re.finditer(r"jobs\.ashbyhq\.com/([A-Za-z0-9_.-]+)", raw, re.I):
                orgs["ashby"].add(m.group(1).lower())
            for m in re.finditer(r"(?:jobs\.)?lever\.co/([A-Za-z0-9_.-]+)", raw, re.I):
                orgs["lever"].add(m.group(1).lower())
            for m in re.finditer(r"(?:job-boards\.|boards\.)?greenhouse\.io/([A-Za-z0-9_-]+)", raw, re.I):
                orgs["greenhouse"].add(m.group(1).lower())
        except Exception:
            pass

    # Persist merged orgs back to 2026-11-21-web-orgs.json automatically
    try:
        web_orgs_fp = OUT_DIR / "2026-11-21-web-orgs.json"
        web_orgs_fp.write_text(
            json.dumps({"orgs": {k: sorted(v) for k, v in orgs.items()}}, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass
    return orgs


def harvest_org_india(platform: str, org: str, applied: set[str]) -> list[dict]:
    out = []
    try:
        if platform == "lever":
            data = fetch_json(f"https://api.lever.co/v0/postings/{org}?mode=json") or []
            for j in data:
                if not isinstance(j, dict):
                    continue
                title = j.get("text") or ""
                t_clean, cat, tier = is_fresher_title(title)
                if not t_clean:
                    continue
                cats = j.get("categories") or {}
                loc = cats.get("location") or ""
                if not is_india_only_location(loc):
                    continue
                u = j.get("hostedUrl") or f"https://jobs.lever.co/{org}/{j.get('id')}"
                if u.strip().lower().rstrip("/") in applied:
                    continue
                out.append({
                    "platform": "lever", "ats": "lever", "org": org, "company": org,
                    "title": t_clean, "category": cat, "tier": tier, "location": loc,
                    "url": u, "id": j.get("id"),
                })
        elif platform == "ashby":
            data = fetch_json(f"https://api.ashbyhq.com/posting-api/job-board/{org}") or {}
            for j in data.get("jobs") or []:
                title = j.get("title") or ""
                t_clean, cat, tier = is_fresher_title(title)
                if not t_clean:
                    continue
                locs = [j.get("location") or ""] + [
                    (s.get("location") or "") for s in (j.get("secondaryLocations") or [])
                ]
                india_loc = next((l for l in locs if is_india_only_location(l)), None)
                if not india_loc:
                    continue
                ident = j.get("id")
                u = f"https://jobs.ashbyhq.com/{org}/{ident}"
                if u.strip().lower().rstrip("/") in applied:
                    continue
                out.append({
                    "platform": "ashby", "ats": "ashby", "org": org, "company": org,
                    "title": t_clean, "category": cat, "tier": tier, "location": india_loc,
                    "url": u, "id": ident,
                })
        elif platform == "greenhouse":
            data = fetch_json(f"https://boards-api.greenhouse.io/v1/boards/{org}/jobs") or {}
            for j in data.get("jobs") or []:
                title = j.get("title") or ""
                t_clean, cat, tier = is_fresher_title(title)
                if not t_clean:
                    continue
                loc = (j.get("location") or {}).get("name") if isinstance(j.get("location"), dict) else (j.get("location") or "")
                if not is_india_only_location(loc):
                    continue
                u = j.get("absolute_url") or f"https://job-boards.greenhouse.io/{org}/jobs/{j.get('id')}"
                if u.strip().lower().rstrip("/") in applied:
                    continue
                out.append({
                    "platform": "greenhouse", "ats": "greenhouse", "org": org, "company": org,
                    "title": t_clean, "category": cat, "tier": tier, "location": loc,
                    "url": u, "id": j.get("id"),
                })
    except Exception:
        pass
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--shards", type=int, default=6)
    parser.add_argument("--dry-run-stats", action="store_true")
    args = parser.parse_args()

    applied = load_all_applied_and_audited()
    orgs = collect_known_orgs()
    print(f"Applied/audited exclusion URLs: {len(applied)}", flush=True)
    print(f"Discovered orgs: ashby={len(orgs['ashby'])}, lever={len(orgs['lever'])}, greenhouse={len(orgs['greenhouse'])}", flush=True)

    tasks = [(p, o) for p, oset in orgs.items() for o in sorted(oset)]
    seen_urls: set[str] = set()
    jobs: list[dict] = []

    with ThreadPoolExecutor(max_workers=16) as ex:
        futs = {ex.submit(harvest_org_india, p, o, applied): (p, o) for p, o in tasks}
        for fut in as_completed(futs):
            for item in fut.result():
                u_norm = item["url"].strip().lower().rstrip("/")
                if u_norm not in seen_urls:
                    seen_urls.add(u_norm)
                    jobs.append(item)

    # Sort Tier 1 (AI/ML/DS) first, then Tier 2 (SDE), then platform
    jobs.sort(key=lambda x: (x["tier"], x["platform"], x["org"], x["title"].lower()))

    print(f"Live India-only fresher eligible jobs: {len(jobs)}", flush=True)
    print("  By platform:", dict(Counter(j["platform"] for j in jobs)), flush=True)
    print("  By tier:", dict(Counter(f"Tier{j['tier']}_{j['category']}" for j in jobs)), flush=True)

    if args.dry_run_stats:
        return

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SHARDS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_QUEUE.write_text(json.dumps({"date": "2026-11-21", "count": len(jobs), "jobs": jobs}, indent=2), encoding="utf-8")

    # Round-robin shard by platform so every shard gets a balanced mix without hitting one ATS at once
    shards: list[list[dict]] = [[] for _ in range(args.shards)]
    for idx, job in enumerate(jobs):
        shards[idx % args.shards].append(job)

    for i, shard_jobs in enumerate(shards, start=1):
        sp = SHARDS_DIR / f"shard_{i}.json"
        sp.write_text(json.dumps({"shard": i, "count": len(shard_jobs), "jobs": shard_jobs}, indent=2), encoding="utf-8")
        print(f"  Wrote {sp.name}: {len(shard_jobs)} jobs", flush=True)


if __name__ == "__main__":
    main()
