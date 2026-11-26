import os
import json
import argparse
from datetime import datetime

APPLIED_PATH = os.path.join("src", "applied", "weekday.json")
PROGRESS_PATH = os.path.join("src", "application_progress", "weekday", "weekday_progress.json")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Path to JSON or Playwright result file")
    args = parser.parse_args()

    os.makedirs(os.path.dirname(APPLIED_PATH), exist_ok=True)
    os.makedirs(os.path.dirname(PROGRESS_PATH), exist_ok=True)

    existing_applied = []
    if os.path.exists(APPLIED_PATH):
        try:
            with open(APPLIED_PATH, "r", encoding="utf-8") as f:
                existing_applied = json.load(f)
        except Exception:
            existing_applied = []

    existing_ids = {x.get("job_id") for x in existing_applied if x.get("job_id")}

    with open(args.input, "r", encoding="utf-8") as f:
        content = f.read().strip()

    if content.startswith("["):
        items = json.loads(content)
    else:
        lines = content.splitlines()
        json_lines = []
        capture = False
        for line in lines:
            if line.startswith("### Result"):
                capture = True
                continue
            if capture and line.startswith("### Ran Playwright code"):
                break
            if capture:
                json_lines.append(line)
        raw_json_str = "\n".join(json_lines).strip()
        if raw_json_str.startswith('"') and raw_json_str.endswith('"'):
            items = json.loads(json.loads(raw_json_str))
        else:
            items = json.loads(raw_json_str)

    new_applied = 0
    for it in items:
        if it.get("status") in ["applied", "submitted_unconfirmed"]:
            if it.get("job_id") not in existing_ids:
                existing_applied.append({
                    "job_id": it["job_id"],
                    "title": it["title"],
                    "company": it["company"],
                    "url": it["url"],
                    "applied_at": it.get("timestamp") or datetime.now().isoformat(),
                    "status": it["status"],
                    "details": it.get("details"),
                    "worker": it.get("worker")
                })
                existing_ids.add(it["job_id"])
                new_applied += 1

    with open(APPLIED_PATH, "w", encoding="utf-8") as f:
        json.dump(existing_applied, f, indent=2)

    with open(PROGRESS_PATH, "w", encoding="utf-8") as f:
        json.dump({
            "last_sprint": datetime.now().isoformat(),
            "total_applied": len(existing_applied),
            "sprint_results": items
        }, f, indent=2)

    print(f"[+] Successfully recorded {new_applied} new applications!")
    print(f"[+] Total applications in persistent ledger {APPLIED_PATH}: {len(existing_applied)}")

if __name__ == "__main__":
    main()
