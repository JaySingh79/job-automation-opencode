# Corporate Email Generation & Validation Guide

A standalone, deterministic step-by-step execution guide for agents to discover contacts, generate statistical email permutations, and verify mailbox existence without reading unnecessary files or wasting tokens.

---

## 1. Quick Command Reference (Run Blindly)

Always run via `uv` virtual environment using `uv run --no-project python`:

```powershell
# 1. Harvest & Consolidate Contacts with all 10 permutations:
uv run --no-project python src/scripts/consolidate_50_new_hr.py

# 2. Bulk Verify Mailboxes via DNS MX + SMTP Handshake:
uv run --no-project python src/scripts/bulk_email_verifier.py `
  --input src/job_search_results/leads_and_startups/target_14_startups_hr.json `
  --output src/contacts/verified_hr_contacts.json `
  --verify-smtp

# 3. Verify a Single Candidate Email:
uv run --no-project python src/scripts/smtp_mx_verifier.py "diya.kamava@navi.com"
```

---

## 2. Step-by-Step Execution Workflow

```
┌────────────────────────────────────────────────────────┐
│ Step 1: Disambiguate Company Name & Target Domain      │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ Step 2: Query LinkedIn via SerpApi (Strict SERP Rules) │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ Step 3: Parse & Sanitize Contact Names                 │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ Step 4: Generate Statistical Permutations (Top 10)     │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ Step 5: Execute MX Resolution & Canary Probe           │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ Step 6: Non-Destructive SMTP Handshake & Cache Pattern │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ Step 7: Export Staged Output to Ledgers                │
└────────────────────────────────────────────────────────┘
```

---

## 3. Step 1: Company Disambiguation Protocol

Startup names often collide with English dictionary words, airlines, or legacy corporations. Always map the input company name to its unambiguous corporate identifier before querying:

| Input Company | Official Domain | Disambiguated Search Entity |
|:---|:---|:---|
| **Navi** | `navi.com` | `"Navi Technologies"` OR `"Navi" "Bengaluru"` |
| **Slice** | `sliceit.com` | `"sliceit"` OR `"Garagepreneurs"` OR `"slice" "Bangalore"` |
| **Porter** | `porter.in` | `"The Porter"` OR `"Resfeber Labs"` OR `"Porter" "Smartr"` |
| **Even** | `even.in` | `"Even Healthcare"` OR `"Even" "Hospital Talent"` |
| **Emergent** | `emergent.sh` | `"emergent.sh"` OR `"Emergent" "YC S24"` OR `"Mukund Jha"` |
| **UnifyApps** | `unifyapps.com` | `"UnifyApps"` (Search founders: Pavitar Singh, Abhishek Singh, Sudhir Yadav) |
| **Mintifi** | `mintifi.com` | `"Mintifi"` OR `"Mintifi Finserve"` |
| **Qure.ai** | `qure.ai` | `"Qure.ai"` OR `"Qure ai"` OR `"Qure AI Technologies"` |
| **Whatfix** | `whatfix.com` | `"Whatfix"` |
| **Perfios** | `perfios.com` | `"Perfios"` OR `"Perfios Software Solutions"` |
| **Rocketlane** | `rocketlane.com` | `"Rocketlane"` |
| **MoEngage** | `moengage.com` | `"MoEngage"` |
| **Jumbotail** | `jumbotail.com` | `"Jumbotail"` |
| **Pixxel** | `pixxel.space` | `"Pixxel"` |

---

## 4. Step 2: Targeted SERP Dorking Rules (Strict Negative Constraints)

When querying Google via SerpApi (`src/scripts/serpapi_search.py`):

### Mandatory Rules
1. **Keep Queries Flat and Single-Concept**:
   ```text
   site:in.linkedin.com/in/ "<Disambiguated Company>" "Talent Acquisition" -jobs
   site:in.linkedin.com/in/ "<Disambiguated Company>" "Technical Recruiter" -jobs
   site:in.linkedin.com/in/ "<Disambiguated Company>" "HRBP" -jobs
   ```
2. **Always Include Negative Keywords**: Always append `-jobs -careers -internships` to prevent aggregator directories and job postings from polluting personal profile yields.

### FORBIDDEN Behaviors (Zero-Tolerance Pitfalls)
- **NO Parenthetical OR Expressions**: NEVER write `("Talent" OR "Recruiter" OR "HR")` behind `site:in.linkedin.com/in/`. Google's parser frequently drops the `site:` operator when handling nested boolean parentheses, falling back to generic dictionary entries.
- **NO `inurl:/in/` Combinations**: NEVER use `site:in.linkedin.com inurl:/in/` with quotes. Google ignores path prefixes in `site:` operators and invalidates the query.

---

## 5. Step 3: Profile Parsing & Sanitation

From raw SERP snippet titles (e.g. `Name - Designation @ Company | LinkedIn`):

1. **Title Splitting**: Split on `[-|–—:]` and take the first token (`parts[0].strip()`).
2. **Exclusion Gate**: If the candidate name contains any of `["jobs", "hiring", "recruitment", "careers", "linkedin", "india", "top "]`, discard immediately.
3. **Pronoun & Degree Stripping**: Strip `(She/Her)`, `(He/Him)`, `, SHRM-CP`, `, PMP`, `, MBA`.
4. **Token Count Validation**: Name must have between **2 and 4 words**. Reject single-word handles or 5+ word taglines.

---

## 6. Step 4: Statistical Email Permutations Generation

Call [`src/scripts/email_permutation_engine.py`](file:///D:/Projects/PRACTICE/firecrawl_test/src/scripts/email_permutation_engine.py):

```python
from email_permutation_engine import generate_permutations, parse_full_name

first, last = parse_full_name("Diya Kamava")
permutations = generate_permutations(first, last, "navi.com", preferred_pattern=None)
# Returns top 10 permutations with empirical weights
```

### Top 10 Permutations by Empirical Distribution
1. `first.last` (`{first}.{last}@{domain}`) — **47.7%**
2. `flast` (`{f}{last}@{domain}`) — **26.8%**
3. `first` (`{first}@{domain}`) — **8.1%**
4. `first.l` (`{first}.{l}@{domain}`) — **3.5%**
5. `firstlast` (`{first}{last}@{domain}`) — **2.3%**
6. `first_last` (`{first}_{last}@{domain}`) — **2.3%**
7. `f.last` (`{f}.{last}@{domain}`) — **2.1%**
8. `last.first` (`{last}.{first}@{domain}`) — **1.2%**
9. `firstl` (`{first}{l}@{domain}`) — **1.0%**
10. `last` (`{last}@{domain}`) — **0.8%**

---

## 7. Step 5 & 6: MX & SMTP Validation Logic

Executed automatically by [`src/scripts/bulk_email_verifier.py`](file:///D:/Projects/PRACTICE/firecrawl_test/src/scripts/bulk_email_verifier.py):

1. **DNS MX Record Check**: Resolves DNS `MX` via `dns.asyncresolver`. If none exist, flags `NO_MX_RECORDS`.
2. **Catch-All Canary Check**: Probes `canary_probe_<16_random_hex>@domain`.
   - If response is `250 OK`, domain is an **Accept-All** server. Flag as `PATTERN_INFERRED_CATCH_ALL` and use Rank 1 statistical pattern. Do not run individual probes.
3. **IP Block Detection**: If response is `550 5.7.1 Service unavailable / Client host blocked` (Spamhaus PBL on Microsoft 365 / residential IPs):
   - Flag as `PATTERN_INFERRED_IP_BLOCKED`.
   - **Do not mark as user unknown**. Keep Rank 1 statistical pattern.
4. **Live SMTP Handshake**:
   - Sends: `HELO validator.local` $\rightarrow$ `MAIL FROM: <verify@validator.local>` $\rightarrow$ `RCPT TO: <candidate@domain>`.
   - If `250 2.1.5 Recipient OK` $\rightarrow$ mark `VERIFIED_SMTP`.
   - If `550 5.1.1 User unknown` $\rightarrow$ iterate to next permutation.
   - Always terminates with `RSET` and `QUIT`. **Never sends email body (`DATA`)**.
5. **Domain Pattern Learning**:
   - The moment one employee's pattern is verified on domain `example.com`, that pattern is cached in memory.
   - For all subsequent colleagues at `example.com`, that verified pattern is promoted to Rank 1, cutting network calls by $>80\%$.

---

## 8. Step 7: Storage & Ledger Locations

- **Raw Search Dumps & Candidate Batches**:
  `src/job_search_results/leads_and_startups/target_<N>_startups_hr.json`
- **Verified Contacts**:
  `src/contacts/<company>_contacts.json` or `src/contacts/verified_hr_contacts.json`
- **Zero Duplication**:
  Always check against existing names in `target_14_startups_hr*.json` before adding contacts.
- **Strict Hygiene**:
  Never read or edit `.env` or `runs/`.
