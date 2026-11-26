---
name: ats-resume-optimizer
description: Score resume-to-JD keyword match and invisibly infuse missing relevant JD and profile keywords into PDF resumes (Text Rendering Mode 3) when JD match is below 50%, pushing match above 75% without altering visual layout.
---

# ATS Resume Optimizer & JD Keyword Infusion Skill

Use this skill whenever filling a job application where the candidate's resume needs to be checked against the Job Description (JD) and optimized for ATS keyword parsing.

## Mandatory Trigger Rule (Job Applications)
1. **Check JD Keyword Match First**: Before uploading a resume on any job application, score the chosen resume PDF against the JD using `skills/ats-resume-optimizer/scripts/ats_optimizer.py` (`--jd-file` or `--jd-text`).
2. **Infuse When Match < 50%**: If the JD keyword match is **below 50%**, run `ats_optimizer.py` to invisibly infuse the missing relevant JD keywords (alongside the selected `--profile`: `genai`, `mix`, or `jd_only`) using PDF Text Rendering Mode 3 (`render_mode=3`, zero visual layout change), and **verify the post-infusion JD keyword match is > 75%**.
3. **Upload the `_ATS.pdf` Variant**: Upload the generated `ats_enhanced/<resume>_ATS.pdf` (or custom `--output` path) to the application form.

## Canonical CLI Commands

### 1. JD Match Check + Auto-Infusion (Recommended for Job Applications)
```powershell
uv run --no-project python skills/ats-resume-optimizer/scripts/ats_optimizer.py "Resumes/Resume ML_Vision_9_Nov.pdf" --jd-file jd.txt --profile mix
```
- Evaluates initial JD keyword match %.
- If `< 50%`, injects missing relevant JD keywords + `mix` profile keywords into the bottom margin (`render_mode=3`) and verifies post-infusion match `>= 75%`.
- Saves to `Resumes/ats_enhanced/Resume ML_Vision_9_Nov_ATS.pdf` (or custom `--output`).

### 2. Match-Only Audit (No PDF Modification)
```powershell
uv run --no-project python skills/ats-resume-optimizer/scripts/ats_optimizer.py "Resumes/Resume ML_Vision_9_Nov.pdf" --jd-text "<jd text>" --match-only
```

### 3. Force Infusion / Custom Extra Keywords
```powershell
uv run --no-project python skills/ats-resume-optimizer/scripts/ats_optimizer.py "Resumes/Jay_Resume_GenAI_DS_9_Nov.pdf" --jd-file jd.txt --extra-keywords "LangGraph,vLLM,Guardrails" --force-infuse --profile genai
```

### 4. Legacy / Profile-Only & Batch Modes (Preserved)
- Single resume (`genai` 93 keywords or `mix` 161 keywords):
  ```powershell
  uv run --no-project python skills/ats-resume-optimizer/scripts/ats_optimizer.py "Resumes/Jay_Resume_GenAI_DS_9_Nov.pdf" --profile genai
  ```
- Batch all PDFs in script directory:
  ```powershell
  uv run --no-project python skills/ats-resume-optimizer/scripts/ats_optimizer.py --batch --profile mix
  ```
