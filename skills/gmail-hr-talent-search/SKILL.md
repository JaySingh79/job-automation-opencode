---
name: gmail-hr-talent-search
description: Use when discovering, harvesting, parsing, and verifying HR, Talent Acquisition, Recruiter, and hiring leadership contacts and their corporate email permutations for target companies and startups.
category: sourcing
metadata:
  triggers: hr search, talent acquisition search, recruiter emails, email permutations, lead generation, talent sourcing
---

# HR & Talent Acquisition Lead Generation & Email Permutation Skill

A specialized workflow guide for Antigravity (`agy`) agents to reliably discover hiring decision-makers (HR, Talent Acquisition, Recruiters, Founders), extract verified profile data, generate statistical corporate email permutations, and validate mailboxes using MX and SMTP handshakes.

---

## 1. Architectural Pipeline

```
┌────────────────────────────────────────────────────────┐
│            1. Targeted SERP Dorking                    │
│ (SerpApi / Google Search with company disambiguation)  │
│                                                        │
│  Queries:                                              │
│   • site:in.linkedin.com/in/ "<Company>" "Talent"      │
│   • Negative keywords (-jobs -careers)                 │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│           2. Profile Parsing & Sanitation              │
│                                                        │
│  Extract: First Name, Last Name, Designation, Profile  │
│  Filter: Non-person listings, degrees, pronouns        │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│         3. Statistical Permutation Engine              │
│ (src/scripts/email_permutation_engine.py)              │
│                                                        │
│  Generates Top 10 empirical corporate permutations:    │
│  first.last, flast, first, first.l, firstlast, etc.    │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│         4. MX & SMTP Handshake Validation              │
│ (src/scripts/smtp_mx_verifier.py)                      │
│                                                        │
│  • DNS MX Record Resolution & Caching                  │
│  • Catch-all Canary Probe Detection                    │
│  • Non-destructive RCPT TO Handshake (250 OK)          │
│  • IP Reputation / Spamhaus Detection (550 5.7.1)      │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│            5. Structured Storage & Ledgers             │
│                                                        │
│  • Leads: src/job_search_results/leads_and_startups/   │
│  • Contacts: src/contacts/<company>_contacts.json      │
└────────────────────────────────────────────────────────┘
```

---

## 2. Hard-Won Field Knowledge: SERP Pitfalls & Traps

### A. The Parenthetical OR Fallback Trap
* **The Failure**: Combining `site:in.linkedin.com/in/` with quoted company names and nested parentheses (e.g. `("Talent Acquisition" OR "Technical Recruiter" OR "HR")`) often triggers Google's parser error. Google silently drops the `site:` operator and falls back to generic web definitions (e.g. Cambridge Dictionary, Wikipedia).
* **The Fix**: Keep search expressions clean and flat. Run focused single-concept searches:
  ```text
  site:in.linkedin.com/in/ "<Company>" "Talent Acquisition" -jobs
  site:in.linkedin.com/in/ "<Company>" "Technical Recruiter" -jobs
  site:in.linkedin.com/in/ "<Company>" "HRBP" -jobs
  ```

### B. The `/in/` Path vs Subdomain Restriction
* **The Failure**: Google's `site:` operator natively operates on hostnames (`in.linkedin.com`), not path components (`/in/`). Attempting complex combinations like `site:in.linkedin.com inurl:/in/` alongside strict quotes frequently leads to 0 results.
* **The Fix**: Use `site:in.linkedin.com/in/ "<Company>" "<Role>"` directly, and always add `-jobs -careers` to eliminate job aggregation pages and company directories.

### C. Startup Name Disambiguation Protocol
Common startup names collide with generic English dictionary words or large legacy corporations. Always disambiguate queries using official parent entities, headquarters cities, or founder names:

| Target Company | Collision Risk | Disambiguated Query Target |
|:---|:---|:---|
| **Navi** | "Navi Mumbai", "Navis Shipping" | `"Navi Technologies"` OR `"Navi"` `"Bengaluru"` |
| **Slice** | Pizza, kitchenware, slice app | `"sliceit"` OR `"Garagepreneurs"` OR `"slice"` `"Bangalore"` |
| **Porter** | Beer, airlines, generic porter | `"The Porter"` OR `"Resfeber Labs"` OR `"Porter"` `"Smartr"` |
| **Even** | Generic English adverb "even" | `"Even Healthcare"` OR `"Even"` `"Hospital Talent"` |
| **Emergent** | "Emergent BioSolutions" | `"emergent.sh"` OR `"Emergent"` `"YC S24"` OR `"Mukund Jha"` |
| **UnifyApps** | Young startup (2024) | `"UnifyApps"` (include founders: Pavitar Singh, Abhishek Singh, Sudhir Yadav) |
| **Mintifi** | Generic fintech search | `"Mintifi"` OR `"Mintifi Finserve"` |
| **Qure.ai** | Dot in `.ai` breaks some regexes | `"Qure.ai"` OR `"Qure ai"` OR `"Qure AI Technologies"` |

---

## 3. Name Parsing & Profile Sanitation Rules

When extracting names and designations from LinkedIn SERP snippets:
1. **Title Stripping**: Split on delimiters `[-|–—:]` and extract the left-hand name.
2. **Exclude Non-Personal Results**: Filter out strings containing `jobs`, `hiring`, `careers`, `top`, `directory`, `team`.
3. **Strip Modifiers & Pronouns**: Clean out gender pronouns `(She/Her)`, `(He/Him)` and certification suffixes like `, SHRM-CP`, `, PMP`, `, MBA`.
4. **Length & Word Validation**: A valid contact name must have between 2 and 4 words. Single-word handles or 5+ word taglines are rejected.

---

## 4. Statistical Corporate Email Permutation Engine

Corporate email conventions follow heavy empirical skew. The engine in [`src/scripts/email_permutation_engine.py`](file:///D:/Projects/PRACTICE/firecrawl_test/src/scripts/email_permutation_engine.py) ranks permutations by global B2B frequency:

| Rank | Pattern | Template | Statistical Weight |
|:---|:---|:---|:---|
| **1** | `first.last` | `{first}.{last}@{domain}` | **47.7%** |
| **2** | `flast` | `{f}{last}@{domain}` | **26.8%** |
| **3** | `first` | `{first}@{domain}` | **8.1%** |
| **4** | `first.l` | `{first}.{l}@{domain}` | **3.5%** |
| **5** | `firstlast` | `{first}{last}@{domain}` | **2.3%** |
| **6** | `first_last` | `{first}_{last}@{domain}` | **2.3%** |
| **7** | `f.last` | `{f}.{last}@{domain}` | **2.1%** |
| **8** | `last.first` | `{last}.{first}@{domain}` | **1.2%** |
| **9** | `firstl` | `{first}{l}@{domain}` | **1.0%** |
| **10** | `last` | `{last}@{domain}` | **0.8%** |

### Dynamic Domain Pattern Learning
When querying multiple employees at the same company:
- Once an employee's email format is confirmed (via MX verification or prior email reception), pass `preferred_pattern` to `generate_permutations()`.
- The engine dynamically prioritizes that exact pattern to Rank 1 for all other employees of that company domain.

---

## 5. Mailbox Validation (MX & SMTP Protocol)

Using [`src/scripts/smtp_mx_verifier.py`](file:///D:/Projects/PRACTICE/firecrawl_test/src/scripts/smtp_mx_verifier.py):

1. **Catch-All Canary Check**:
   Before validating individual emails, probe a nonexistent mailbox:
   `canary_probe_<random_hex>@domain`
   - If the server accepts it with `250 OK`, the domain is a catch-all. Individual SMTP validation cannot confirm existence; fall back to the top statistical permutation.
2. **Polite SMTP Handshake**:
   - `HELO / EHLO`
   - `MAIL FROM: <verify@domain>`
   - `RCPT TO: <candidate@domain>`
   - Inspect response:
     - `250 2.1.5 Recipient OK`: Mailbox verified.
     - `550 5.1.1 User unknown`: Mailbox does not exist; try next permutation.
     - `550 5.7.1 Service unavailable / Client host blocked`: IP reputation block (Spamhaus PBL on Microsoft 365 / residential IPs). **Do not treat as missing user**; flag as `IP_BLOCKED` and keep the top statistical permutation.
   - `RSET` and `QUIT` (never send data).

---

## 6. Execution Commands & CLI Tools

### Sourcing & Harvesting Script
```powershell
uv run --no-project python src/scripts/consolidate_50_new_hr.py
```

### Direct Bulk Permutation Verification
```powershell
uv run --no-project python src/scripts/bulk_email_verifier.py \
  --input src/job_search_results/leads_and_startups/target_14_startups_hr.json \
  --output src/contacts/verified_hr_contacts.json \
  --verify-smtp
```

### Single Employee Verification
```powershell
uv run --no-project python src/scripts/smtp_mx_verifier.py "diya.kamava@navi.com"
```

---

## 7. Storage & Ledger Rules

- **Raw Search Dumps & Lead Queues**: Save exclusively under `src/job_search_results/leads_and_startups/` (e.g. `target_14_startups_hr_wave2.json`, `target_14_startups_hr_master.json`).
- **Verified Contacts**: Save in `src/contacts/<company>_contacts.json` or `src/contacts/hr_talent_verified.json`.
- **Deduplication Mandate**: Always check existing names in `target_14_startups_hr*.json` before appending new contacts to avoid duplicate outreach.
