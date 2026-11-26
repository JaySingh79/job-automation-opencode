---
name: gmail-engineering-talent-search
description: Use when discovering, harvesting, parsing, and verifying technical engineering decision-makers (Lead, Principal, Staff, Engineering Manager, Director, VP, Head, Founding Engineer in Data Science, AI, Machine Learning, and Platform Engineering) and their corporate email permutations for target companies and startups.
category: sourcing
metadata:
  triggers: engineering talent search, ai ml leaders search, technical hiring managers, data science leaders, engineering lead emails, staff engineer search, ai engineer emails
---

# Engineering & AI/ML Talent Sourcing & Email Permutation Skill

A specialized, turnkey workflow for Antigravity (`agy`) agents to reliably discover senior technical engineering decision-makers (Lead, Principal, Staff, Manager, Director, VP, Founding Engineer in AI/ML, Data Science, and Platform), extract verified profile data, generate statistical corporate email permutations, and maintain clean lead ledgers with zero duplicate outreach.

---

## 1. Zero Garbage Script Mandate & Per-Company Quota Protocol

> [!IMPORTANT]
> **MANDATORY QUOTA: AT LEAST 15 LEADS PER TARGET COMPANY**
> For all engineering talent and email finding requests, the quota is strictly **at least 15 qualified leads per company** (e.g., 7 target companies = $\ge 105$ total leads), not 15 across all companies combined.
>
> **STRICT ZERO-WASTE & ANTI-REDUNDANCY RULES**:
> 1. **NO THROW-AWAY AD-HOC SCRIPTS**:
>    Never write ad-hoc Python scripts (`check_leads.py`, `clean_*.py`, `audit_*.py`, etc.) or temporary scratch files in `src/scripts/`. All auditing, filtering, and quota verification are handled natively by `src/scripts/search_engineering_leaders.py`.
> 2. **NO INLINE POWERSHELL QUOTE ESCAPING HELL**:
>    Do not run complex inline `python -c "..."` commands on Windows PowerShell that break with `unterminated string literal` or pipeline errors. Use the canonical CLI arguments.
> 3. **NO BACK-AND-FORTH CODE EDITS**:
>    Never edit script code to add hardcoded dorks for under-performing companies. Use the built-in CLI parameters (`--dork-templates`, `--levels`, `--roles`, `--custom-dorks`) to steer the search dynamically.

---

## 2. Straight, Direct 1-Step Execution Workflow

To find engineering leads, the agent must execute exactly **one canonical CLI command**:

```powershell
uv run --no-project python src/scripts/search_engineering_leaders.py `
  --targets "Navi:navi.com,Slice:sliceit.com,Whatfix:whatfix.com,Emergent:emergent.sh,UnifyApps:unifyapps.com,Rocketlane:rocketlane.com,Porter:porter.in" `
  --min-per-company 15 `
  --output src/job_search_results/leads_and_startups/target_7_startups_ai_ml_leads.json
```

### What the Script Handles Automatically in One Pass:
1. **Parameterized Dorking**: Generates combinations of `({company} x {seniority} x {function} x {templates})` dynamically.
2. **Current Employer Verification (`is_non_current_headline`)**: Filters out former employees and anyone currently working at another company (e.g. `@ JPMC`, `at Walmart`, `at CarWale`).
3. **Geographic Collision Defense**: Disambiguates companies with city/word collisions (e.g. `"Navi Mumbai Airport"` vs `"Navi Technologies"`).
4. **Historical Deduplication**: Scans all JSON files in `src/job_search_results/leads_and_startups/` and ignores any previously harvested URLs or names.
5. **Clean Greeting & 10-Permutation Engine**: Extracts strictly the clean, capitalized given name for greetings (stripping degrees/pronouns) and computes the 10 weighted B2B email permutations.
6. **Idempotent Resume & Quota Enforcement**: If interrupted or re-run, it preserves existing valid leads and queries only for companies that have not yet reached `--min-per-company`.
7. **Built-in Summary**: Reports per-company counts and ledger paths directly upon completion.

---

## 3. Parameterized Dork Engine Options

Control the search dorks directly via CLI arguments without modifying script code:

| Parameter | Type | Description & Example |
| :--- | :--- | :--- |
| `--dork-templates` | String (pipe-delimited) | Templates using `{site}`, `{company}`, `{level}`, `{role}`, and `{location}` placeholders.<br>`'{site} "at {company}" "{level}" -jobs\|{site} "{company}" "Present" "{level}" "{role}" -jobs'` |
| `--levels` | String (comma-delimited) | Seniority levels to search.<br>`--levels "Lead,Tech Lead,Engineering Manager,Principal,Staff,Director,VP,Head,Architect,Founding"` |
| `--roles` | String (comma-delimited) | Functional specialties.<br>`--roles "Data Science,Machine Learning,AI,Engineering,Platform,Software,Backend"` |
| `--locations` | String (comma-delimited) | Location anchors.<br>`--locations "Bengaluru,India"` |
| `--site-filter` | String | Custom site domain scoping.<br>`--site-filter "site:in.linkedin.com/in/"` or `"site:linkedin.com/in/"` |
| `--custom-dorks` | String (pipe-delimited) | Exact dork queries to execute directly, bypassing template expansion.<br>`--custom-dorks 'site:in.linkedin.com/in/ "Whatfix" "Lead" -jobs\|site:in.linkedin.com/in/ "Whatfix" "Manager" -jobs'` |
| `--min-per-company`| Integer | Per-company quota (defaults strictly to `15`). |
| `--output` | String | Output JSON file path under `src/job_search_results/leads_and_startups/`. |

---

## 4. Current Employer & Seniority Verification Gates

### A. Seniority Gate (At or Above Lead)
* **Qualifying Titles**:
  * `Lead Data Scientist`, `Lead AI Engineer`, `Tech Lead`, `Team Lead`
  * `Principal Data Scientist`, `Principal Applied Scientist`, `Principal Engineer`
  * `Staff Engineer`, `Senior Staff Software Engineer`
  * `Engineering Manager`, `Senior Engineering Manager`, `Data Science Manager`
  * `Director of Data Science`, `Director of Engineering`, `Associate Director`
  * `VP of Engineering`, `Vice President - Data Science & AI`, `Head of AI`
  * `Founding Engineer`, `Founding Analytics Engineer`, `Founding AI Engineer`
* **Disqualifying Titles**:
  * Junior, Associate, Intern, SDE-1, SDE-2 (unless explicit Tech Lead ownership is confirmed).
  * Non-technical business/sales roles (e.g., Sales Manager, Relationship Manager, Account Executive).

### B. Current Employer Verification & Headline Analysis
Google SERP often indexes past work experience or past company mentions:
1. **Headline Analysis**: If a candidate's headline mentions `@ <OtherCompany>` or `at <OtherCompany>` where `<OtherCompany>` does not match the target company's aliases, the candidate is discarded.
2. **Ex-Employee Markers**: Exclude profiles with `ex-<company>`, `ex <company>`, `past: <company>`, `formerly <company>`, or `previously at <company>`.
3. **Geographic False Positives**: For Navi, explicitly discard `Navi Mumbai`, `Panvel`, and `Airport` mentions.

---

## 5. First Name Greeting Hygiene & Permutation Rules

1. **First Name Only**: The `first_name` field MUST contain strictly the individual's capitalized given name (e.g., `"Sneha"`, `"Rushabh"`, `"Souradip"`). Never include degrees (`PhD`, `MBA`), middle names, or pronouns in the greeting placeholder.
2. **Corporate Permutations**: Every lead includes the 10 empirical B2B email permutations generated by `src/scripts/email_permutation_engine.py`:
   - `first.last` (47.7%)
   - `flast` (26.8%)
   - `first` (8.1%)
   - `first.l` (3.5%)
   - `firstlast` (2.3%)
   - `first_last` (2.3%)
   - `f.last` (2.1%)
   - `last.first` (1.2%)
   - `firstl` (1.0%)
   - `last` (0.8%)

---

## 6. Output Schema & Storage Discipline

* **Storage Location**: Save output files strictly under `src/job_search_results/leads_and_startups/` (e.g., `target_7_startups_ai_ml_leads.json`, `target_10_ai_leaders.json`). Never store loose files in the root of `src/job_search_results/`.
* **Output Record Schema**:
  ```json
  {
    "company": "Whatfix",
    "domain": "whatfix.com",
    "name": "Souradip Poddar",
    "first_name": "Souradip",
    "title": "Principal Software Development Engineer",
    "linkedin_url": "https://in.linkedin.com/in/souradip-poddar-...",
    "top_candidate_email": "souradip.poddar@whatfix.com",
    "all_permutations": [
      "souradip.poddar@whatfix.com",
      "spoddar@whatfix.com",
      "souradip@whatfix.com",
      "souradip.p@whatfix.com",
      "souradippoddar@whatfix.com",
      "souradip_poddar@whatfix.com",
      "s.poddar@whatfix.com",
      "poddar.souradip@whatfix.com",
      "souradipp@whatfix.com",
      "poddar@whatfix.com"
    ]
  }
  ```
