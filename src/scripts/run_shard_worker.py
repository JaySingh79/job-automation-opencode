#!/usr/bin/env python3
"""
Shard worker for parallel subagent execution (5-6 concurrent subagents).
Each subagent runs one disjoint shard in its own isolated Patchright process
with cross-process file locking for shared ledgers and audit logs.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import random
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(r"D:\Projects\PRACTICE\firecrawl_test")
sys.path.insert(0, str(ROOT))

from src.scripts.universal_ats_filler import process_single_job

AUTH_PATH = ROOT / "src" / "submit_permisssions" / "ashby_lever_greenhouse_submit_authority.json"
SHARDS_DIR = ROOT / "src" / "job_search_results" / "ashby_lever_greenhouse" / "shards"
PROGRESS_DIR = ROOT / "src" / "application_progress" / "ashby_lever_greenhouse"
PROGRESS_JSON = PROGRESS_DIR / "2026-11-21-200-progress.json"
AUDIT_JSONL = PROGRESS_DIR / "2026-11-21-200-audit.jsonl"
APPLIED_ATS_PATH = ROOT / "src" / "applied" / "ashby_lever_greenhouse.json"
APPLIED_MASTER_PATH = ROOT / "src" / "applied" / "jobs_applied.json"
LOCK_FILE = PROGRESS_DIR / ".2026-11-21-ledger.lock"

PROGRESS_DIR.mkdir(parents=True, exist_ok=True)
APPLIED_ATS_PATH.parent.mkdir(parents=True, exist_ok=True)


class CrossProcessLock:
    def __init__(self, lock_path: Path, timeout: float = 30.0):
        self.lock_path = lock_path
        self.timeout = timeout
        self.fd: int | None = None

    def __enter__(self):
        deadline = time.time() + self.timeout
        while True:
            try:
                self.fd = os.open(str(self.lock_path), os.O_CREAT | os.O_EXCL | os.O_RDWR)
                return self
            except FileExistsError:
                if time.time() > deadline:
                    # Break stale lock older than timeout
                    try:
                        os.remove(self.lock_path)
                    except OSError:
                        pass
                time.sleep(0.05)

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.fd is not None:
            try:
                os.close(self.fd)
            except OSError:
                pass
        try:
            os.remove(self.lock_path)
        except OSError:
            pass


def verify_authority() -> bool:
    if not AUTH_PATH.exists():
        return False
    try:
        data = json.loads(AUTH_PATH.read_text(encoding="utf-8"))
        return data.get("allow_submit") is True or data.get("allow_submit_yes") is True
    except Exception:
        return False


def count_global_confirmed() -> int:
    if not AUDIT_JSONL.exists():
        return 0
    cnt = 0
    for line in AUDIT_JSONL.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            if json.loads(line).get("submit_status") == "CONFIRMED_APPLIED":
                cnt += 1
        except Exception:
            pass
    return cnt


def record_result(shard_id: int, res: dict[str, Any], company: str, title: str, ats: str, url: str, target: int) -> int:
    with CrossProcessLock(LOCK_FILE):
        with open(AUDIT_JSONL, "a", encoding="utf-8") as f:
            f.write(json.dumps(res) + "\n")

        submit_status = res.get("submit_status", "")
        if submit_status == "CONFIRMED_APPLIED":
            entry = {
                "company": company or ats,
                "role": title or "Software / AI / ML Engineer",
                "url": url,
                "platform": ats,
                "location": res.get("location") or "India",
                "resume": res.get("resume") or "Jay_Resume_GenAI_DS_9_Nov.pdf",
                "status": "applied",
                "date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "verification": res.get("verification", "Confirmed"),
            }
            for p in (APPLIED_ATS_PATH, APPLIED_MASTER_PATH):
                try:
                    data = json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else []
                except Exception:
                    data = []
                if not any(isinstance(d, dict) and d.get("url") == url and d.get("status") == "applied" for d in data):
                    data.append(entry)
                    p.write_text(json.dumps(data, indent=2), encoding="utf-8")

        # Recompute aggregate progress from audit JSONL
        rows = []
        for line in AUDIT_JSONL.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except Exception:
                    pass

        confirmed = sum(1 for r in rows if r.get("submit_status") == "CONFIRMED_APPLIED")
        summary = {
            "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "target": target,
            "summary": {
                "total_processed": len(rows),
                "confirmed_applied": confirmed,
                "submitted_unconfirmed": sum(1 for r in rows if r.get("submit_status") in ("SUBMIT_CLICKED_UNCONFIRMED", "SUBMIT_CLICKED_PENDING")),
                "awaiting_human_captcha": sum(1 for r in rows if r.get("submit_status") == "AWAITING_HUMAN_CAPTCHA"),
                "awaiting_human_otp": sum(1 for r in rows if r.get("submit_status") == "AWAITING_HUMAN_OTP"),
                "skipped_dead": sum(1 for r in rows if r.get("status") == "SKIPPED_DEAD"),
                "errors": sum(1 for r in rows if r.get("status") not in ("SKIPPED_DEAD", "PASS_FILLED_100_PCT") and r.get("submit_status") != "CONFIRMED_APPLIED"),
            },
            "by_ats": {
                a: {
                    "confirmed": sum(1 for r in rows if r.get("ats") == a and r.get("submit_status") == "CONFIRMED_APPLIED"),
                    "total": sum(1 for r in rows if r.get("ats") == a),
                }
                for a in ("ashby", "lever", "greenhouse")
            },
        }
        PROGRESS_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        return confirmed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--shard", type=int, required=True)
    parser.add_argument("--target", type=int, default=200)
    parser.add_argument("--headed", action="store_true")
    parser.add_argument("--min-cool-down", type=float, default=2.0)
    parser.add_argument("--max-cool-down", type=float, default=5.0)
    args = parser.parse_args()

    if not verify_authority():
        print("[ERROR] Missing valid submit authority. Aborting.", flush=True)
        sys.exit(1)

    shard_file = SHARDS_DIR / f"shard_{args.shard}.json"
    if not shard_file.exists():
        print(f"[ERROR] Shard file not found: {shard_file}", flush=True)
        sys.exit(1)

    jobs = json.loads(shard_file.read_text(encoding="utf-8")).get("jobs", [])
    print(f"[Shard {args.shard}] Starting {len(jobs)} jobs (target={args.target})", flush=True)

    for idx, job in enumerate(jobs, start=1):
        if count_global_confirmed() >= args.target:
            print(f"[Shard {args.shard}] Global target {args.target} reached. Stopping.", flush=True)
            break

        ats = job.get("ats") or job.get("platform") or ""
        url = job.get("url") or ""
        title = job.get("title") or ""
        company = job.get("company") or job.get("org") or ""
        if not ats or not url:
            continue

        t0 = time.time()
        try:
            res = process_single_job(ats, url, headless=not args.headed, do_submit=True)
        except Exception as e:
            res = {"status": "WORKER_ERROR", "reason": str(e)[:200], "ats": ats, "url": url}

        res["shard"] = args.shard
        res["company"] = company
        res["title"] = title
        res["elapsed_sec"] = round(time.time() - t0, 2)
        res["timestamp"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        confirmed = record_result(args.shard, res, company, title, ats, url, args.target)
        tag = res.get("submit_status") or res.get("status")
        print(
            f"[S{args.shard} {idx}/{len(jobs)}] [Global {confirmed}/{args.target}] "
            f"[{ats.upper()}] {company} - {title[:32]} -> {tag} ({res['elapsed_sec']}s)",
            flush=True,
        )
        time.sleep(random.uniform(args.min_cool_down, args.max_cool_down))


if __name__ == "__main__":
    main()
