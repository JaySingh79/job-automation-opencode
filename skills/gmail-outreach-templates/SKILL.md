---
name: gmail-outreach-templates
description: >-
  Use when creating ready-to-send email drafts or executing bulk outreach for job applications using Gmail MCP with minimal steps, zero scratch scripts, and direct native tools (gmail_bulk_create_drafts and gmail_bulk_send_drafts).
metadata:
  category: workflow
  triggers:
    - outreach template
    - job application template
    - create outreach draft
    - bulk email drafts
    - send outreach drafts
    - gmail bulk send
    - send them all
---

# Gmail Outreach & Job Application Skill (Minimal Steps Protocol)

The official, ultra-minimal operational workflow guide for Antigravity (`agy`) agents to stage and dispatch job application emails using `gmail_mcp`.

> [!IMPORTANT]
> **MINIMAL STEPS & ZERO-SCRATCH DIRECTIVE**:
> 1. **NO SCRATCH SCRIPTS**: Never write ad-hoc Python scripts in `brain/` or `scratch/` to split batches or prepare payloads.
> 2. **NO SCHEMA READS**: Never inspect `mcp/gmail/*.json` files on disk. All parameters are defined below.
> 3. **NO COMPLEX SEND PLANS**: Do not use `gmail_prepare_bulk_send` or `gmail_execute_bulk_send`. Always use the native `gmail_bulk_send_drafts` tool directly.
> 4. **MINIMAL 2-STEP PIPELINE**:
>    - **Step 1 (Stage)**: Call `gmail_bulk_create_drafts` directly with the recipient list.
>    - **Step 2 (Send)**: Call `gmail_bulk_send_drafts` directly with the returned `draft_ids`.

---

## 1. The Two-Step Canonical Pipeline

```
┌────────────────────────────────────────────────────────────────────────┐
│                   Step 1: Stage Drafts in Bulk                         │
│                    (gmail_bulk_create_drafts)                          │
│                                                                        │
│  • Single MCP call creates all drafts at once                          │
│  • Replaces {{company}} and {{recipient_name}} (First Name Only)       │
│  • Auto-merges master resume (template) + company cover letter (args)  │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                       Returns list │ of draft_ids
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                    Step 2: Send Drafts in Bulk                         │
│                     (gmail_bulk_send_drafts)                           │
│                                                                        │
│  • Single MCP call dispatches all drafts in parallel (concurrency: 5)  │
│  • Automatically handles batching, rate-limiting, and error recovery   │
│  • Zero external plans or confirmation strings required                │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Core Operational Rules

1. **Always Use First Name Only**:
   When supplying `recipient_name` to `gmail_bulk_create_drafts`, pass **strictly the recipient's capitalized given name** (e.g. `'Sharth'`, `'Vaibhav'`, `'Reehan'`). Never use full names, degrees (`Dr.`), or surnames in greetings.
2. **Dynamic Cover Letter Merging**:
   - Master Resume (`Resume ML_Vision_9_Nov.pdf`) is attached automatically from the template.
   - Company cover letters are located at `D:\Projects\gmail_mcp\attachments\cover_letter_<Company>.pdf` (or `Resumes/cover_letter/cover_letter_<Company>.pdf`).
   - If a cover letter PDF is missing for a target company, generate it once:
     ```powershell
     uv run --no-project python src/scripts/generate_cover_letter.py "<company>" "<role>"
     ```
3. **Draft First, Send on Confirmation**:
   Always stage drafts via `gmail_bulk_create_drafts` first. When the user confirms (e.g., "send all", "send them all"), immediately call `gmail_bulk_send_drafts`.

---

## 3. Fast Tool Reference & Copy-Paste Schemas

All tools belong to `ServerName: "gmail"`.

### Step 1: `gmail_bulk_create_drafts`
Batch-creates drafts across multiple recipients and companies in a single call.

```json
{
  "ServerName": "gmail",
  "ToolName": "gmail_bulk_create_drafts",
  "Arguments": {
    "template_id": "job_application_data_science",
    "recipients": [
      {
        "to": "sharth.mandan@navi.com",
        "company": "Navi",
        "recipient_name": "Sharth",
        "attachments": [
          "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_Navi.pdf"
        ]
      },
      {
        "to": "vaibhav.singhal@sliceit.com",
        "company": "Slice",
        "recipient_name": "Vaibhav",
        "attachments": [
          "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_Slice.pdf"
        ]
      }
    ]
  }
}
```

*Key Return Fields:*
- `draft_ids`: List of created draft IDs (e.g., `["r4844541731227487441", "r-8848321058088459120", ...]`).

---

### Step 2: `gmail_bulk_send_drafts`
Dispatches all staged drafts directly via Gmail API's native `drafts.send` with built-in concurrency.

```json
{
  "ServerName": "gmail",
  "ToolName": "gmail_bulk_send_drafts",
  "Arguments": {
    "draft_ids": [
      "r4844541731227487441",
      "r-8848321058088459120",
      "r-1167660559915734741"
    ],
    "concurrency": 5,
    "compact": true
  }
}
```

*Parameters:*
- `draft_ids` *(list[str], required)*: Array of Gmail draft IDs to send.
- `concurrency` *(int, optional, default: 5)*: Number of parallel dispatch workers (1–10).
- `compact` *(bool, optional, default: true)*: Returns concise status without exhaustive payload dumps.

---

## 4. Single-Recipient Staging & Sending

For single candidate outreach:

### Staging Single Draft: `gmail_create_draft`
```json
{
  "ServerName": "gmail",
  "ToolName": "gmail_create_draft",
  "Arguments": {
    "to": "recruiter@emergent.sh",
    "template_id": "job_application_data_science",
    "variables": {
      "company": "Emergent",
      "recipient_name": "Mukund"
    },
    "attachments": [
      "D:\\Projects\\gmail_mcp\\attachments\\cover_letter_Emergent.pdf"
    ]
  }
}
```

### Sending Single Draft: `gmail_send_draft`
```json
{
  "ServerName": "gmail",
  "ToolName": "gmail_send_draft",
  "Arguments": {
    "draft_id": "r2565390307410489030"
  }
}
```

---

## 5. Standard Application Template Definition

The active SQLite template `job_application_data_science`:
- **Subject**: `Application for DS/AI/ML Full Time Opportunities at {{company}}`
- **Variables**: `company`, `recipient_name` (defaults to `"Hiring Manager"`)
- **Permanent Attachment**: `D:\Projects\gmail_mcp\attachments\Resume ML_Vision_9_Nov.pdf`
- **Greeting**: `Hello {{recipient_name}},`
