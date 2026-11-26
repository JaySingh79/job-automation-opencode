"""
Filter the top 3 most probable corporate email permutations for each HR professional
from funded_400cr_hr_emails.json into a dedicated output JSON and CSV.
"""
import csv
import json
import time
from pathlib import Path

WORKSPACE_DIR = Path(__file__).resolve().parent.parent.parent
INPUT_FILE = WORKSPACE_DIR / "src/job_search_results/leads_and_startups/funded_400cr_hr_emails.json"
OUTPUT_JSON = WORKSPACE_DIR / "src/job_search_results/leads_and_startups/funded_400cr_hr_top3_emails.json"
OUTPUT_CSV = WORKSPACE_DIR / "src/contacts/funded_400cr_hr_top3_contacts.csv"


def main():
    if not INPUT_FILE.exists():
        print(f"Error: Input file {INPUT_FILE} does not exist.")
        return

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    raw_companies = data.get("companies", [])
    filtered_companies = []
    csv_rows = []

    total_contacts = 0
    total_emails = 0

    for comp in raw_companies:
        c_name = comp.get("company", "")
        domain = comp.get("domain", "")
        contacts = comp.get("contacts", [])

        if not contacts:
            continue

        filtered_contacts = []
        for contact in contacts:
            raw_perms = contact.get("permutations", [])
            # Sort permutations by empirical weight descending (if not already sorted)
            sorted_perms = sorted(raw_perms, key=lambda x: x.get("weight", 0), reverse=True)
            top_3 = sorted_perms[:3]

            top_3_emails = [p.get("email", "") for p in top_3]

            new_contact = {
                "name": contact.get("name", ""),
                "first_name": contact.get("first_name", ""),
                "last_name": contact.get("last_name", ""),
                "title": contact.get("title", ""),
                "linkedin_url": contact.get("linkedin_url", ""),
                "top_candidate_email": contact.get("top_candidate_email", "") or (top_3_emails[0] if top_3_emails else ""),
                "top_3_emails": top_3_emails,
                "permutations": top_3,
            }
            filtered_contacts.append(new_contact)
            total_contacts += 1
            total_emails += len(top_3)

            # CSV representation
            e1 = top_3[0] if len(top_3) > 0 else {}
            e2 = top_3[1] if len(top_3) > 1 else {}
            e3 = top_3[2] if len(top_3) > 2 else {}

            csv_rows.append([
                c_name,
                domain,
                contact.get("name", ""),
                contact.get("first_name", ""),
                contact.get("last_name", ""),
                contact.get("title", ""),
                contact.get("linkedin_url", ""),
                e1.get("pattern_name", ""),
                e1.get("email", ""),
                e2.get("pattern_name", ""),
                e2.get("email", ""),
                e3.get("pattern_name", ""),
                e3.get("email", ""),
            ])

        comp_dict = {
            "company": c_name,
            "domain": domain,
            "search_term": comp.get("search_term", c_name),
            "target_reached": comp.get("target_reached", False),
            "contacts_count": len(filtered_contacts),
            "total_emails": len(filtered_contacts) * 3,
            "contacts": filtered_contacts,
        }
        filtered_companies.append(comp_dict)

    # 1. Write JSON
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump({
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "source_file": "funded_400cr_hr_emails.json",
            "filter_criteria": "Top 3 highest probability empirical corporate permutations per contact",
            "total_companies": len(filtered_companies),
            "total_contacts": total_contacts,
            "total_candidate_emails": total_emails,
            "companies": filtered_companies,
        }, f, indent=2)

    # 2. Write CSV
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "Company", "Domain", "Name", "First Name", "Last Name", "Title", "LinkedIn URL",
            "Email_1_Pattern", "Email_1", "Email_2_Pattern", "Email_2", "Email_3_Pattern", "Email_3"
        ])
        writer.writerows(csv_rows)

    print(f"Processed {len(filtered_companies)} companies.")
    print(f"Total contacts: {total_contacts}")
    print(f"Total top-3 candidate emails: {total_emails}")
    print(f"Saved JSON to: {OUTPUT_JSON}")
    print(f"Saved CSV to: {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
