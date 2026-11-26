import json
from pathlib import Path

file_path = Path("src/job_search_results/leads_and_startups/funded_startups_400cr_oct2026.json")
with open(file_path, encoding="utf-8") as f:
    data = json.load(f)

companies = data.get("indian_startups_and_unicorns", [])
print(f"Total companies in indian_startups_and_unicorns: {len(companies)}")

master_path = Path("src/job_search_results/leads_and_startups/target_14_startups_hr_master.json")
master_companies = set()
if master_path.exists():
    with open(master_path, encoding="utf-8") as f:
        master_data = json.load(f)
    for c in master_data:
        master_companies.add(c["company"].lower().strip())

print(f"Already harvested companies in master: {master_companies}")

overlap = []
new_cos = []
for c in companies:
    name = c["name"]
    matched = False
    for m in master_companies:
        if m in name.lower() or name.lower() in m:
            matched = True
            break
    if matched:
        overlap.append(name)
    else:
        new_cos.append(name)

print(f"\nAlready covered ({len(overlap)}): {overlap}")
print(f"New to cover ({len(new_cos)}): {len(new_cos)} companies")
