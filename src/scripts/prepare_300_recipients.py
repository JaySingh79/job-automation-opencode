"""
Prepare 300 proportionally distributed HR recipients across all 24 companies in funded_400cr_hr_top3_emails.json.
"""
import json
from pathlib import Path

WORKSPACE_DIR = Path(__file__).resolve().parent.parent.parent
INPUT_FILE = WORKSPACE_DIR / "src/job_search_results/leads_and_startups/funded_400cr_hr_top3_emails.json"
OUTPUT_FILE = WORKSPACE_DIR / "src/job_search_results/leads_and_startups/recipients_300_staged.json"

COVER_LETTERS = {
    "CRED": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_CRED.pdf",
    "Emergent": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_Emergent.pdf",
    "Uniphore": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_Uniphore.pdf",
    "MoEngage": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_MoEngage.pdf",
    "Fractal Analytics": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_Fractal_Analytics.pdf",
    "Impetus Technologies": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_Impetus_Technologies.pdf",
    "Kore.ai": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_Koreai.pdf",
    "Sirion (SirionLabs)": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_SirionLabs.pdf",
    "Darwinbox": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_Darwinbox.pdf",
    "Innovaccer": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_Innovaccer.pdf",
    "InMobi (& Glance)": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_InMobi.pdf",
    "KuKu FM": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_KuKu_FM.pdf",
    "KreditBee": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_KreditBee.pdf",
    "Navi Technologies": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_Navi.pdf",
    "Slice": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_Slice.pdf",
    "Raise Financial (Dhan)": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_Dhan.pdf",
    "Juspay": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_Juspay.pdf",
    "Moneyview": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_Moneyview.pdf",
    "Pine Labs (& Setu)": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_Pine_Labs.pdf",
    "Kissht (Ring)": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_Kissht.pdf",
    "InCred": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_InCred.pdf",
    "Fibe (EarlySalary)": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_Fibe.pdf",
    "OneCard (FPL Tech)": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_OneCard.pdf",
    "Porter": "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_Porter.pdf",
}

COMPANY_DISPLAY = {
    "CRED": "CRED",
    "Emergent": "Emergent",
    "Uniphore": "Uniphore",
    "MoEngage": "MoEngage",
    "Fractal Analytics": "Fractal Analytics",
    "Impetus Technologies": "Impetus Technologies",
    "Kore.ai": "Kore.ai",
    "Sirion (SirionLabs)": "SirionLabs",
    "Darwinbox": "Darwinbox",
    "Innovaccer": "Innovaccer",
    "InMobi (& Glance)": "InMobi",
    "KuKu FM": "KuKu FM",
    "KreditBee": "KreditBee",
    "Navi Technologies": "Navi",
    "Slice": "Slice",
    "Raise Financial (Dhan)": "Dhan",
    "Juspay": "Juspay",
    "Moneyview": "Moneyview",
    "Pine Labs (& Setu)": "Pine Labs",
    "Kissht (Ring)": "Kissht",
    "InCred": "InCred",
    "Fibe (EarlySalary)": "Fibe",
    "OneCard (FPL Tech)": "OneCard",
    "Porter": "Porter",
}

def main():
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    companies = data.get("companies", [])
    print(f"Total companies in file: {len(companies)}")

    # Proportional allocation
    # 24 companies, target 300.
    # Base allocation: up to 14 per company, adjusting for smaller companies.
    recipients = []
    seen_emails = set()

    # Verification & per-domain cap gate (Long-term deliverability safeguard)
    MAX_PER_DOMAIN = 10
    ALLOWED_STATUSES = {"VERIFIED_SMTP", "CONFIRMED_DOMAIN_PATTERN"}
    domain_counts: dict[str, int] = {}

    # Pass 1: Pick up to MAX_PER_DOMAIN verified contacts from each company
    for comp in companies:
        c_raw = comp["company"]
        c_clean = COMPANY_DISPLAY.get(c_raw, c_raw)
        cl_path = COVER_LETTERS.get(c_raw)
        if not cl_path or not Path(cl_path).exists():
            print(f"Warning: Cover letter not found for {c_raw} at {cl_path}")
            continue

        contacts = comp.get("contacts", [])
        picked = 0
        for c in contacts:
            if picked >= MAX_PER_DOMAIN:
                break
            status = c.get("status", "")
            if status and status not in ALLOWED_STATUSES:
                continue
            email = (c.get("verified_email") or c.get("top_candidate_email") or "").strip().lower()
            fname = c.get("first_name", "").strip().capitalize()
            dom = email.split("@")[1] if "@" in email else ""
            if not email or not fname or email in seen_emails:
                continue
            if domain_counts.get(dom, 0) >= MAX_PER_DOMAIN:
                continue

            recipients.append({
                "to": email,
                "company": c_clean,
                "recipient_name": fname,
                "attachments": [cl_path]
            })
            seen_emails.add(email)
            domain_counts[dom] = domain_counts.get(dom, 0) + 1
            picked += 1

    print(f"Pass 1 collected: {len(recipients)} recipients across {len(companies)} companies.")

    # Pass 2: Round-robin fill from remaining contacts until exactly 300
    idx = 0
    while len(recipients) < 300:
        added_in_round = 0
        for comp in companies:
            if len(recipients) >= 300:
                break
            c_raw = comp["company"]
            c_clean = COMPANY_DISPLAY.get(c_raw, c_raw)
            cl_path = COVER_LETTERS.get(c_raw)

            contacts = comp.get("contacts", [])
            for c in contacts:
                email = c.get("top_candidate_email", "").strip().lower()
                fname = c.get("first_name", "").strip().capitalize()
                if email and fname and email not in seen_emails:
                    recipients.append({
                        "to": email,
                        "company": c_clean,
                        "recipient_name": fname,
                        "attachments": [cl_path]
                    })
                    seen_emails.add(email)
                    added_in_round += 1
                    break
        if added_in_round == 0:
            print("No more unique contacts available to add.")
            break

    print(f"Final recipient list: {len(recipients)} recipients.")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(recipients, f, indent=2)

    print(f"Saved to: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
