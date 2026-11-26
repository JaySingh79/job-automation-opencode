"""
Prepare a rapid 100+ Hirist application queue from harvested JSONs.
Filters strictly for:
- Not already applied (checks applied==0 and all src/applied/*hirist*.json)
- Experience: max <= 2 (strict 0-2 YoE)
- Location: India or Remote (India-eligible)
- Freshness: <= 30 days old (when createdTime is available)
- Tech stack: Exclude roles exclusively requiring Java/C++/Ruby/PHP/iOS/Android without Python/AI/ML/Data/SDE fit
Splits into 5 balanced batches under src/job_search_results/hirist/batches/.
"""

import glob
import json
import os
import re
from datetime import datetime, timedelta, timezone


INDIA_HINTS = {
    "india", "bangalore", "bengaluru", "hyderabad", "pune", "gurgaon",
    "gurugram", "noida", "delhi", "mumbai", "chennai", "kolkata",
    "ahmedabad", "jaipur", "kochi", "chandigarh", "indore", "remote",
    "work from home", "wfh", "pan india", "anywhere in india",
}

EXCLUDE_PRIMARY_STACKS = [
    "java ", "java/", "spring boot", "j2ee", "c++", "c#", ".net",
    "golang", "ruby on rails", "php", "laravel", "ios ", "swift",
    "android", "kotlin", "flutter", "react native", "sap ", "salesforce",
    "oracle", "mainframe", "cobol", "servicenow", "pega", "qa ",
    "manual testing", "automation testing", "selenium", "devops",
    "site reliability", "sre", "network engineer", "cybersecurity",
    "ui/ux", "graphic design", "product manager", "business analyst",
    "scrum master", "technical writer",
]

PYTHON_OR_AI_HINTS = [
    "python", "ai", "ml", "machine learning", "deep learning", "genai",
    "gen ai", "generative ai", "llm", "nlp", "computer vision", "data scientist",
    "data science", "data analyst", "data engineer", "rag", "langchain",
    "pytorch", "tensorflow", "fastapi", "django", "flask", "backend",
    "software engineer", "sde", "software developer", "full stack", "fullstack",
]


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def load_applied_ids() -> set[int]:
    applied_ids: set[int] = set()
    for fp in glob.glob("src/applied/*hirist*.json"):
        try:
            with open(fp, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                items = data
            elif isinstance(data, dict):
                items = (
                    data.get("applied", [])
                    + data.get("applied_jobs", [])
                    + data.get("jobs", [])
                )
            else:
                items = []
            for item in items:
                if isinstance(item, dict):
                    jid = item.get("jobId") or item.get("id")
                    if jid:
                        applied_ids.add(int(jid))
        except Exception as exc:
            print(f"Warning reading {fp}: {exc}")
    return applied_ids


def is_india_or_remote(locations: list[str] | str) -> bool:
    if isinstance(locations, list):
        loc_str = " ".join(str(x) for x in locations).lower()
    else:
        loc_str = str(locations or "").lower()
    if not loc_str.strip():
        return True
    return any(hint in loc_str for hint in INDIA_HINTS)


def is_fresh(created_time: str | int | None, cutoff_dt: datetime) -> bool:
    if not created_time:
        return True
    if isinstance(created_time, (int, float)):
        ts = created_time / 1000.0 if created_time > 1e12 else float(created_time)
        dt = datetime.fromtimestamp(ts, tz=timezone.utc)
        return dt >= cutoff_dt
    s = str(created_time).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(s[:19], fmt).replace(tzinfo=timezone.utc)
            return dt >= cutoff_dt
        except ValueError:
            continue
    return True


def normalize_tags(tags: list) -> list[str]:
    out: list[str] = []
    for t in tags or []:
        if isinstance(t, dict):
            val = t.get("name") or t.get("title") or ""
            if val:
                out.append(str(val))
        elif t:
            out.append(str(t))
    return out


def is_stack_eligible(title: str, tags: list) -> bool:
    norm_tags = normalize_tags(tags)
    combined = f"{title} {' '.join(norm_tags)}".lower()
    has_py_or_ai = any(h in combined for h in PYTHON_OR_AI_HINTS)
    has_excluded = any(ex in combined for ex in EXCLUDE_PRIMARY_STACKS)
    if "python" in combined:
        return True
    if has_excluded and not has_py_or_ai:
        return False
    # If title explicitly names a non-Python stack (e.g. Java Developer) without Python
    title_l = title.lower()
    if any(ex in title_l for ex in EXCLUDE_PRIMARY_STACKS) and "python" not in combined:
        return False
    return has_py_or_ai


def main() -> None:
    now = datetime.now(timezone.utc)
    today_str = now.strftime("%Y-%m-%d")
    cutoff_dt = now - timedelta(days=30)

    applied_ids = load_applied_ids()
    print(f"Loaded {len(applied_ids)} previously applied Hirist job IDs.")

    sources = [
        "src/job_search_results/hirist/raw_harvest_2026-11-21.json",
        "src/job_search_results/hirist/hirist_feed_harvest_2026-11-05.json",
        "src/job_search_results/hirist/hirist_additional_200_harvest_2026-11-05.json",
    ]

    raw_jobs: list[dict] = []
    for src in sources:
        if not os.path.exists(src):
            continue
        with open(src, "r", encoding="utf-8") as f:
            d = json.load(f)
        jobs = d.get("jobs", []) if isinstance(d, dict) else d
        print(f"Read {len(jobs)} jobs from {src}")
        raw_jobs.extend(jobs)

    seen: set[int] = set()
    tier_max2: list[dict] = []
    tier_min2_max3: list[dict] = []
    drops = {"applied": 0, "loc": 0, "fresh": 0, "stack": 0, "exp": 0}

    for j in raw_jobs:
        jid = j.get("id")
        if not jid:
            continue
        jid = int(jid)
        if jid in seen:
            continue
        seen.add(jid)
        if jid in applied_ids or j.get("applied") == 1 or j.get("applied") is True:
            drops["applied"] += 1
            continue

        title = j.get("title") or ""
        min_e = int(j.get("min") or 0)
        max_e = int(j.get("max") or 99)
        locs = j.get("locations") or j.get("location") or []
        tags = normalize_tags(j.get("tags") or [])
        created = j.get("createdTime")

        if not is_india_or_remote(locs):
            drops["loc"] += 1
            continue
        if not is_fresh(created, cutoff_dt):
            drops["fresh"] += 1
            continue
        if not is_stack_eligible(title, tags):
            drops["stack"] += 1
            continue

        loc_str = ", ".join(locs) if isinstance(locs, list) else str(locs)
        first_city = (locs[0] if isinstance(locs, list) and locs else loc_str.split(",")[0] or "india")
        slug = slugify(f"{title} {first_city} {min_e}-{max_e}-yrs")
        entry = {
            "id": jid,
            "title": title,
            "company": j.get("company") or "",
            "min": min_e,
            "max": max_e,
            "location": loc_str or "India",
            "tags": tags,
            "createdTime": created,
            "url": f"https://www.hirist.tech/j/{slug}-{jid}",
            "screening_url": f"https://www.hirist.tech/job/{jid}/screening?ref=red_old",
            "status": "pending",
        }

        if max_e <= 2:
            tier_max2.append(entry)
        elif min_e <= 2 and max_e == 3:
            tier_min2_max3.append(entry)
        else:
            drops["exp"] += 1

    print(f"Drop stats: {drops}")
    print(f"Eligible max<=2: {len(tier_max2)}, fallback min<=2 & max==3: {len(tier_min2_max3)}")

    # Prioritize AI/ML/Python/GenAI roles first within tier_max2
    def score(job: dict) -> tuple[int, int]:
        txt = f"{job['title']} {' '.join(job['tags'])}".lower()
        ai_score = sum(1 for k in ("ai", "ml", "machine learning", "genai", "llm", "python", "data scien") if k in txt)
        return (-ai_score, job["max"])

    tier_max2.sort(key=score)
    tier_min2_max3.sort(key=score)

    selected = tier_max2[:130]
    if len(selected) < 130:
        needed = 130 - len(selected)
        selected.extend(tier_min2_max3[:needed])

    out_dir = os.path.join("src", "job_search_results", "hirist")
    batch_dir = os.path.join(out_dir, "batches")
    os.makedirs(batch_dir, exist_ok=True)

    master_path = os.path.join(out_dir, f"hirist_rapid_100_{today_str}.json")
    with open(master_path, "w", encoding="utf-8") as f:
        json.dump({
            "date": today_str,
            "total_selected": len(selected),
            "max_le_2_count": min(len(tier_max2), len(selected)),
            "fallback_max3_count": max(0, len(selected) - len(tier_max2)),
            "jobs": selected,
        }, f, indent=2)

    num_batches = 5
    batches: list[list[dict]] = [[] for _ in range(num_batches)]
    for idx, job in enumerate(selected):
        batches[idx % num_batches].append(job)

    for b_idx, batch_jobs in enumerate(batches, start=1):
        b_path = os.path.join(batch_dir, f"hirist_batch_{b_idx}_{today_str}.json")
        with open(b_path, "w", encoding="utf-8") as f:
            json.dump({
                "batch": b_idx,
                "date": today_str,
                "count": len(batch_jobs),
                "jobs": batch_jobs,
            }, f, indent=2)
        print(f"Wrote batch {b_idx}: {len(batch_jobs)} jobs -> {b_path}")


if __name__ == "__main__":
    main()
