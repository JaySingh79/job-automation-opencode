---
name: autonomous-job-apply
description: Autonomous end-to-end job application skill for arbitrary job links (Workday, Avature, Eightfold, Ashby, Greenhouse, Lever, Paradox Olivia, Oracle Cloud HCM, Phenom). Automatically checks for existing accounts, retrieves verification codes/OTPs silently via Gmail IMAP without pestering the user, fills forms using human emulation, and submits with verified authority.
---

# Autonomous End-to-End Job Application Skill (`autonomous-job-apply`)

Use this skill whenever arbitrary job links (individual or batched) are provided to apply end-to-end.
**Rule #1: NEVER pester the user for email verification codes/OTPs.** Always fetch them automatically via the IMAP listener.
**Rule #2: Always check for existing candidate accounts** on enterprise MNC portals (Siemens Avature, Workday, Oracle Cloud, Eightfold) before falling back to fresh registration.

---

## 1. Candidate Credentials & Authoritative Data

- **Candidate Name**: Jay Singh
- **Email**: `jays.iitkgp@gmail.com`
- **Phone**: `+918651274328` (National: `8651274328`)
- **Education**: Indian Institute of Technology Kharagpur, Bachelor of Technology (2021–2026)
- **Work History Prose**: Always read `work_ex_details.md`
- **Candidate Pitch & Journey**: `src/knowledge_source/submission_pitch.md`
- **Screening & Preferences**: `user_profile.json`
- **Resumes** (Select by JD fit):
  - GenAI / LLM / RAG / General DS: `Resumes/Jay_Resume_GenAI_DS_9_Nov.pdf`
  - Computer Vision / Multimodal / Perception: `Resumes/Resume ML_Vision_9_Nov.pdf`
  - Reinforcement Learning / Decision / Robotics / Systems: `Resumes/Resume ML_Vision_RL_PPO_9_Nov.pdf`

### Known Portal Passwords
- **Workday Standard**: `Jay_Zoom@1234`
- **Standard Enterprise Fallback**: `Jay_Insta@1029` or `Jay_Zoom@1234`
- **Avature / Password Criteria**: Compliant 20-character phrase (e.g. `JaySingh_IITKGP_2026!`)

---

## 2. Automated IMAP OTP / Verification Code Retrieval (Zero Pestering)

Whenever any job portal triggers an email OTP, magic code, or security code:
1. Trigger the verification code on the portal.
2. Run the automated IMAP listener via Python:
   ```bash
   uv run --no-project python -c "
   import sys, time
   sys.path.insert(0, 'src/scripts')
   from otp_listener import fetch_latest_otp
   code = fetch_latest_otp(sender_filter='', min_date_epoch=time.time() - 180, max_wait_seconds=45)
   print('FETCHED_OTP:' + code)
   "
   ```
3. Extract `FETCHED_OTP:<code\>` and input it directly into the portal's code inputs (`#code`, single-digit boxes `input[name*="code"]`, etc.).
4. **DO NOT ask the user for the code.** The IMAP listener connects directly to `imap.gmail.com:993` using `GMAIL_APP_PASSWORD`.

---

## 3. Platform-Specific Account & Collision Protocols

### A. Siemens / Avature (`jobs.siemens.com`, `jobs.<company>.com/Careers/...`)
1. Start at `ApplicationMethods?folderId=<id>` or `Register?folderId=<id>`.
2. Check for existing account:
   - If Avature shows `"There's an existing record with that email."`, click **"Login with a code"** (`#loginWithCode`).
   - Enter `jays.iitkgp@gmail.com` and submit.
   - Run IMAP listener -> get 6-digit code -> enter into `#code`.
3. Fill 4-step wizard:
   - Step 1: Login / Registration
   - Step 2: Profile info (IIT Kharagpur, work experience from `work_ex_details.md`, upload resume)
   - Step 3: Global questions
   - Step 4: Country questions (India questions)
4. Submit with full authority -> verify confirmation -> record in `src/applied/avature.json` & `src/applied/jobs_applied.json`.

### B. Workday (`*.myworkdayjobs.com`)
1. Click Apply -> Apply Manually.
2. Sign in with `jays.iitkgp@gmail.com` / `Jay_Zoom@1234`.
3. If account not found: click "Create Account" -> register with `Jay_Zoom@1234` -> proceed.
4. If Workday requires email verification: run IMAP listener to retrieve the code.
5. Complete My Information -> My Experience -> Questions -> Disclosures -> Review.
6. Submit -> verify `Application Received` -> save screenshot -> record in `src/applied/workday.json`.

### C. Qualcomm / Eightfold PCS (`careers.<co>.com/careers/apply?pid=...`)
1. Navigate to `/careers/apply?pid=<pid>&domain=<co>.com`.
2. Enter `jays.iitkgp@gmail.com` -> click Continue.
3. Modal displays 6 single-digit OTP boxes.
4. Run IMAP listener:
   ```bash
   uv run --no-project python -c "
   import sys, time
   sys.path.insert(0, 'src/scripts')
   from otp_listener import fetch_latest_otp
   code = fetch_latest_otp(sender_filter='qualcomm', min_date_epoch=time.time() - 180, max_wait_seconds=45)
   print('FETCHED_OTP:' + code)
   "
   ```
5. Fill the 6 boxes sequentially (`input:nth-child(1)` .. `input:nth-child(6)`).
6. Fill remaining fields -> Submit -> verify confirmation.

### D. Oracle Cloud HCM / Taleo (`*.oraclecloud.com`, `*.taleo.net`)
1. Click Apply -> Check for existing account.
2. Sign in with `jays.iitkgp@gmail.com` / `Jay_Zoom@1234`.
3. If new, register -> handle email verification code via IMAP listener.
4. Upload resume -> parse details -> submit.

### E. Ashby (`jobs.ashbyhq.com/<org>/<slug>`)
1. Single scrolling page.
2. Fill personal info, upload resume, complete custom questions (CTC, notice period).
3. Generate reCAPTCHA Enterprise token -> Submit -> verify confirmation header `Success`.
4. Record in `src/applied/ashby.json`.

### F. Paradox / Olivia Conversational (`olivia.paradox.ai`)
1. Opens interactive AI chat assistant.
2. Answer candidate prompts sequentially:
   - Name: `Jay Singh`
   - Email: `jays.iitkgp@gmail.com`
   - Phone: `8651274328`
   - Location: `Bengaluru, India`
   - Resume: Upload via file attachment trigger
   - Experience / Screening: Answer accurately from `work_ex_details.md`.
3. Confirm final submission in chat stream.

---

## 4. Anti-Bot & Stealth Discipline (Mandatory)
1. **Scroll 4 Times**: Smooth scrolls (25%, 50%, 75%, 100%) on every page/step.
2. **Top-to-Bottom Order**: Fill form values strictly in natural visual order.
3. **Randomized Delays**: 800ms - 2200ms between inputs, 60ms - 180ms keystroke jitter.
4. **Single Tab Per Worker**: Always finish one job before opening the next.

---

## 5. Ledger Commitments
After every successful submission, immediately append the record with timestamp and verification proof to:
1. `src/applied/<platform>.json` (e.g. `ashby.json`, `workday.json`, `avature.json`, `eightfold.json`)
2. `src/applied/jobs_applied.json`
