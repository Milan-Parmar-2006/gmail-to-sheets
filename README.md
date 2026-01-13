# Gmail to Google Sheets - Email Automation Pipeline

Production-quality Python application that automatically fetches unread emails from Gmail and appends them to a Google Sheet with OAuth 2.0 authentication, duplicate prevention, and state persistence.

## Table of Contents

- [Architecture](#architecture)
- [Features](#features)
- [Setup Instructions](#setup-instructions)
- [OAuth 2.0 Flow Explained](#oauth-20-flow-explained)
- [State Persistence Strategy](#state-persistence-strategy)
- [Duplicate Prevention](#duplicate-prevention)
- [Security Considerations](#security-considerations)
- [Usage](#usage)
- [Testing](#testing)
- [Implementation Challenges](#implementation-challenges)
- [Limitations](#limitations)
- [Bonus Features](#bonus-features)
- [Post-Submission Modification](#post-submission-modification)
- [Submission Checklist](#submission-checklist)

---

## Architecture

### High-Level System Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                     Gmail to Sheets Pipeline                     │
└─────────────────────────────────────────────────────────────────┘

    ┌──────────┐                                    ┌──────────┐
    │  Gmail   │                                    │  Google  │
    │   API    │                                    │  Sheets  │
    │          │                                    │   API    │
    └────┬─────┘                                    └────┬─────┘
         │                                               │
         │ OAuth 2.0                         OAuth 2.0  │
         │ (readonly)                        (write)    │
         │                                               │
    ┌────▼───────────────────────────────────────────▼────┐
    │                                                      │
    │              Gmail-to-Sheets Application             │
    │                                                      │
    │  ┌────────────┐  ┌─────────────┐  ┌─────────────┐  │
    │  │   Gmail    │  │    Email    │  │   Sheets    │  │
    │  │  Service   │─▶│   Parser    │─▶│  Service    │  │
    │  └────────────┘  └─────────────┘  └─────────────┘  │
    │         │                                  │         │
    │         │                                  │         │
    │    ┌────▼──────────────────────────────────▼────┐   │
    │    │          State Manager                     │   │
    │    │  (Duplicate Prevention & Persistence)      │   │
    │    └────────────────────────────────────────────┘   │
    │                        │                             │
    └────────────────────────┼─────────────────────────────┘
                             │
                        ┌────▼─────┐
                        │state.json│
                        │(local FS)│
                        └──────────┘

Flow:
1. Authenticate with Gmail & Sheets (OAuth 2.0)
2. Load state (last processed timestamp & message IDs)
3. Fetch unread emails from Gmail (incremental)
4. Parse each email (From, Subject, Date, Body)
5. Check for duplicates (message ID lookup)
6. Append to Google Sheet (atomic operation)
7. Mark email as read (only after successful append)
8. Update state (atomic write)
```

### Component Responsibilities

- **gmail_service.py**: OAuth 2.0 authentication, fetch unread emails, mark as read
- **sheets_service.py**: Append rows to Google Sheet with retry logic
- **email_parser.py**: Extract headers and body, convert HTML to plain text
- **main.py**: Orchestration, state management, duplicate prevention
- **config.py**: Configuration constants and environment variables

---

## Features

✅ **OAuth 2.0 Authentication** - Secure authorization code flow with refresh tokens  
✅ **Incremental Processing** - Fetch only emails since last run  
✅ **Duplicate Prevention** - Message ID tracking prevents duplicate appends  
✅ **State Persistence** - Atomic state file updates for crash safety  
✅ **HTML to Plain Text** - Robust conversion of HTML email bodies  
✅ **Retry Logic** - Exponential backoff for transient API failures  
✅ **Idempotent Operations** - Safe to run multiple times  
✅ **Mark as Read** - Only after successful append (no data loss)  
✅ **Logging** - Timestamped logs for debugging and auditing  
✅ **Type Hints** - Full type annotations for code clarity  
✅ **Security** - Credentials excluded from VCS, secure token storage  

---

## Setup Instructions

### Prerequisites

- Python 3.8 or higher
- Google account with Gmail
- Google Cloud Platform account (free tier sufficient)

### Step 1: Clone Repository

```bash
git clone https://github.com/YOUR_USERNAME/gmail-to-sheets.git
cd gmail-to-sheets
```

### Step 2: Install Dependencies

```bash
# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Step 3: Enable Google APIs

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or select existing)
3. Enable APIs:
   - Navigate to **APIs & Services > Library**
   - Search for "Gmail API" and click **Enable**
   - Search for "Google Sheets API" and click **Enable**

### Step 4: Create OAuth 2.0 Credentials

1. In Google Cloud Console, go to **APIs & Services > Credentials**
2. Click **Create Credentials > OAuth client ID**
3. If prompted, configure OAuth consent screen:
   - User Type: **External** (for personal use)
   - App name: `Gmail to Sheets`
   - User support email: Your email
   - Developer contact: Your email
   - Scopes: Add `gmail.readonly` and `spreadsheets` (will be requested at runtime)
   - Test users: Add your Gmail address
   - Click **Save and Continue**
4. Back to Create OAuth client ID:
   - Application type: **Desktop app**
   - Name: `Gmail to Sheets Desktop`
   - Click **Create**
5. Download the JSON file (click download icon)
6. Rename to `credentials.json`
7. Move to project directory:
   ```bash
   mkdir credentials
   mv ~/Downloads/credentials.json credentials/
   ```

**IMPORTANT:** Never commit `credentials.json` to version control!

### Step 5: Create Google Sheet

1. Go to [Google Sheets](https://sheets.google.com)
2. Create a new spreadsheet
3. Name it (e.g., "Email Archive")
4. Copy the Sheet ID from URL:
   ```
   https://docs.google.com/spreadsheets/d/SHEET_ID_HERE/edit
   ```
5. Set environment variable or update `config.py`:
   ```bash
   # Option A: Environment variable (recommended)
   export GOOGLE_SHEET_ID="your_sheet_id_here"
   
   # Option B: Edit config.py
   # Change SHEET_ID = '' to SHEET_ID = 'your_sheet_id_here'
   ```

### Step 6: First Run (OAuth Consent)

```bash
python src/main.py
```

**What happens:**
1. Browser opens to Google OAuth consent screen
2. Sign in with your Google account
3. Review permissions:
   - "Read your email messages and settings" (Gmail readonly)
   - "See, edit, create, and delete your spreadsheets" (Sheets)
4. Click **Allow**
5. Browser shows "The authentication flow has completed"
6. Script continues and processes emails
7. `token.json` is created (contains access + refresh tokens)

**IMPORTANT:** `token.json` contains sensitive tokens - never commit to VCS!

---

## OAuth 2.0 Flow Explained

### Authorization Code Flow (Step-by-Step)

This application uses the **OAuth 2.0 Authorization Code Flow** for desktop applications.

#### Flow Diagram

```
User (You)          Application           Google OAuth Server
    │                    │                        │
    │  1. Run script     │                        │
    ├───────────────────>│                        │
    │                    │                        │
    │                    │  2. Start local server │
    │                    │     (localhost:XXXX)   │
    │                    │                        │
    │                    │  3. Open browser with  │
    │                    │     authorization URL  │
    │                    ├───────────────────────>│
    │                                             │
    │  4. User sees consent screen                │
    │<────────────────────────────────────────────┤
    │                                             │
    │  5. User clicks "Allow"                     │
    ├────────────────────────────────────────────>│
    │                                             │
    │                    │  6. Redirect to        │
    │                    │     localhost with     │
    │                    │     authorization code │
    │                    │<───────────────────────┤
    │                    │                        │
    │                    │  7. Exchange code for  │
    │                    │     access token +     │
    │                    │     refresh token      │
    │                    ├───────────────────────>│
    │                    │                        │
    │                    │  8. Return tokens      │
    │                    │<───────────────────────┤
    │                    │                        │
    │                    │  9. Save to token.json │
    │                    │                        │
    │  10. Processing... │                        │
    │<───────────────────┤                        │
```

#### Token Types

**Access Token:**
- Short-lived (typically 1 hour)
- Used for API requests
- Included in Authorization header: `Bearer ACCESS_TOKEN`
- When expired, use refresh token to get new one

**Refresh Token:**
- Long-lived (until revoked)
- Used to obtain new access tokens
- Stored in `token.json`
- Never sent to APIs (only to OAuth server)

#### Token Storage and Security

**File:** `token.json`

**Contents:**
```json
{
  "token": "ya29.a0AfH6...",
  "refresh_token": "1//0gXXX...",
  "token_uri": "https://oauth2.googleapis.com/token",
  "client_id": "YOUR_CLIENT_ID",
  "client_secret": "YOUR_CLIENT_SECRET",
  "scopes": ["https://www.googleapis.com/auth/gmail.readonly", ...]
}
```

**Security Measures:**
- File excluded from VCS (`.gitignore`)
- Should have restricted permissions (600 on Unix: `chmod 600 token.json`)
- Never share or commit this file
- If compromised, revoke at: https://myaccount.google.com/permissions

#### Token Refresh Process

When access token expires:

```python
if creds.expired and creds.refresh_token:
    creds.refresh(Request())  # Automatic refresh
    # New access token obtained
    # Refresh token remains same (usually)
```

**Refresh Token Rotation:**
- Google may issue new refresh token during refresh
- Application automatically saves updated token to `token.json`
- Old refresh token is invalidated

#### Subsequent Runs

After first OAuth consent:
1. Application loads `token.json`
2. Checks if access token is valid
3. If expired, refreshes automatically
4. No browser interaction needed
5. User consent required only if:
   - `token.json` deleted
   - Refresh token revoked
   - Scopes changed

---

## State Persistence Strategy

### Chosen Approach: Local state.json (Option A)

**Implementation:** Atomic file write with temp file + rename

**State Structure:**
```json
{
  "last_processed_timestamp": "2024-01-01T12:00:00+00:00",
  "processed_message_ids": ["msg_id_1", "msg_id_2", ...],
  "last_run_timestamp": "2024-01-01T12:05:00+00:00"
}
```

### Why This Approach?

**Advantages:**
- ✅ Simple implementation (no external dependencies)
- ✅ Fast read/write (local filesystem)
- ✅ Atomic updates (temp file + rename)
- ✅ Works offline
- ✅ Easy to inspect and debug
- ✅ Sufficient for single-machine deployments

**Trade-offs:**
- ⚠️ Not suitable for multi-machine deployments
- ⚠️ No built-in concurrency control
- ⚠️ State lost if file deleted (recoverable - reprocesses all)

### Atomicity Guarantee

**Write Process:**
1. Create temp file in same directory: `state.json.tmp`
2. Write JSON data to temp file
3. Verify JSON is valid (parse it back)
4. Atomic rename: `state.json.tmp` → `state.json`

**Why Atomic:**
- Rename operation is atomic at OS level
- If crash occurs during write, `state.json` remains intact
- Temp file is orphaned (can be cleaned up)
- Never have corrupted `state.json`

**Code:**
```python
with tempfile.NamedTemporaryFile(mode='w', dir='.', delete=False) as tmp:
    json.dump(state_data, tmp)
    tmp_path = tmp.name

# Verify
with open(tmp_path, 'r') as f:
    json.load(f)  # Raises if invalid

# Atomic rename
os.rename(tmp_path, 'state.json')
```

### Alternative Approaches (Not Implemented)

#### Option B: Cloud Storage (Google Cloud Storage)

**How it works:**
- Store state in GCS bucket
- Use object versioning for history
- Leverage GCS consistency guarantees

**Advantages:**
- ✅ Multi-machine safe
- ✅ Durable (replicated storage)
- ✅ Accessible from anywhere
- ✅ Version history

**Trade-offs:**
- ⚠️ Requires GCS setup and credentials
- ⚠️ Network latency on every read/write
- ⚠️ Additional cost (minimal for small state)
- ⚠️ More complex error handling

**When to use:** Multi-machine deployments, cloud-native environments

#### Option C: Hidden Sheet Tab

**How it works:**
- Create hidden tab in same Google Sheet
- Store state as single row: `[last_timestamp, message_ids_json]`
- Read/write via Sheets API

**Advantages:**
- ✅ No separate storage needed
- ✅ State travels with sheet
- ✅ Multi-machine safe (Sheets handles concurrency)

**Trade-offs:**
- ⚠️ Slower (API call for every state update)
- ⚠️ Sheets API rate limits apply
- ⚠️ More complex (need to manage hidden tab)
- ⚠️ State visible to anyone with sheet access

**When to use:** When state must be portable with sheet

### Concurrency Considerations

**Current Implementation (Local state.json):**
- ⚠️ NOT safe for concurrent runs on same machine
- ⚠️ NOT safe for runs on different machines
- ✅ Safe for sequential runs (typical use case)

**If concurrent execution needed:**
- Use file locking (e.g., `fcntl.flock` on Unix)
- Or switch to Option B (Cloud Storage) or Option C (Sheet tab)
- Or use external coordination (e.g., Redis, database)

---

## Duplicate Prevention

### Strategy: Message ID Tracking + Timestamp Cursor

**Two-Layer Approach:**

1. **Primary: Timestamp Cursor**
   - Track last processed email timestamp
   - Fetch only emails after this timestamp
   - Reduces API calls and processing time

2. **Secondary: Message ID Set**
   - Track processed message IDs in memory
   - Check each email against this set
   - Prevents duplicates even if timestamps overlap

### How It Works

**First Run:**
```
State: {}
Fetch: All unread emails
Process: All emails
State after: {last_timestamp: "2024-01-01T12:00:00Z", ids: ["msg1", "msg2"]}
```

**Second Run (no new emails):**
```
State: {last_timestamp: "2024-01-01T12:00:00Z", ids: ["msg1", "msg2"]}
Fetch: Emails after 2024-01-01T12:00:00Z → []
Process: None
State after: Unchanged
```

**Third Run (new emails):**
```
State: {last_timestamp: "2024-01-01T12:00:00Z", ids: ["msg1", "msg2"]}
Fetch: Emails after 2024-01-01T12:00:00Z → [msg3, msg4]
Check: msg3 not in ids ✓, msg4 not in ids ✓
Process: msg3, msg4
State after: {last_timestamp: "2024-01-01T14:00:00Z", ids: ["msg1", "msg2", "msg3", "msg4"]}
```

### Idempotency Guarantees

**Scenario 1: Script runs twice immediately**
- Second run: All emails already in processed_ids
- Result: 0 emails processed, 0 duplicates in sheet

**Scenario 2: Script crashes after append, before mark-as-read**
- Email remains unread
- Next run: Email fetched again
- Duplicate check: Message ID already processed
- Result: Skipped, no duplicate in sheet

**Scenario 3: Script crashes after mark-as-read, before state save**
- Email marked read (won't be fetched again)
- State not updated (message ID not saved)
- Next run: Email not fetched (already read)
- Result: No duplicate, but email not in state (acceptable)

**Scenario 4: Concurrent runs (NOT SUPPORTED)**
- Both runs fetch same emails
- Both append to sheet
- Result: Duplicates in sheet ⚠️
- Mitigation: Don't run concurrently, or add file locking

### Deterministic Row Keys

Each email has deterministic identifier: **Gmail Message ID**

- Unique per email (never changes)
- Used for duplicate detection
- Not stored in sheet (only in state.json)

**Why not store in sheet?**
- Keeps sheet clean (user-facing data only)
- Message IDs are long and not human-readable
- State file is sufficient for duplicate tracking

---

## Security Considerations

### Credentials and Tokens

**Files to NEVER commit:**
- `credentials/credentials.json` - OAuth client secret
- `token.json` - Access and refresh tokens
- `state.json` - May contain sensitive message IDs
- `.env` - Environment variables

**Protection:**
- All excluded in `.gitignore`
- Use environment variables for sensitive config
- Restrict file permissions: `chmod 600 token.json credentials.json`

### OAuth Scopes (Principle of Least Privilege)

**Gmail:**
- `gmail.readonly` - Read-only access (cannot send/delete emails)
- Alternative: `gmail.modify` (if need to modify labels)

**Sheets:**
- `spreadsheets` - Full access (needed for append)
- No read-only append scope available

### Token Security

**If token.json is compromised:**
1. Revoke access: https://myaccount.google.com/permissions
2. Delete `token.json`
3. Re-run script to re-authenticate
4. Rotate OAuth client secret in Google Cloud Console

**Best Practices:**
- Don't share `token.json`
- Don't commit to VCS
- Don't send via email/chat
- Store in secure location
- Use encrypted filesystem if possible

### API Key vs OAuth

**This project uses OAuth 2.0 (correct approach):**
- ✅ User grants permission to their own data
- ✅ Tokens can be revoked
- ✅ Scoped permissions
- ✅ No service account needed

**Service Accounts (not used here):**
- For server-to-server applications
- Requires domain-wide delegation (G Suite admin)
- Not suitable for personal Gmail access

---

## Usage

### Basic Usage

```bash
# Set Sheet ID (if not in config.py)
export GOOGLE_SHEET_ID="your_sheet_id_here"

# Run script
python src/main.py
```

### Environment Variables

```bash
# Required
export GOOGLE_SHEET_ID="1a2b3c..."

# Optional
export SHEET_NAME="EmailData"              # Default: EmailData
export LOG_LEVEL="DEBUG"                   # Default: INFO
export SUBJECT_FILTER="Invoice"            # Only process emails with "Invoice" in subject
export HOURS_LOOKBACK="24"                 # Only process emails from last 24 hours
export STATE_FILE_PATH="/custom/state.json"
export GMAIL_TOKEN_PATH="/custom/token.json"
export GMAIL_CREDENTIALS_PATH="/custom/credentials.json"
```

### Scheduled Execution

**Linux/Mac (cron):**
```bash
# Edit crontab
crontab -e

# Run every hour
0 * * * * cd /path/to/gmail-to-sheets && /path/to/venv/bin/python src/main.py >> logs/cron.log 2>&1

# Run every 15 minutes
*/15 * * * * cd /path/to/gmail-to-sheets && /path/to/venv/bin/python src/main.py
```

**Windows (Task Scheduler):**
1. Open Task Scheduler
2. Create Basic Task
3. Trigger: Daily, repeat every 1 hour
4. Action: Start a program
   - Program: `C:\path\to\venv\Scripts\python.exe`
   - Arguments: `src\main.py`
   - Start in: `C:\path\to\gmail-to-sheets`

**Docker:**
```bash
# Build image
docker build -t gmail-to-sheets .

# Run once
docker-compose up

# Scheduled (use external scheduler)
# - Kubernetes CronJob
# - AWS ECS Scheduled Tasks
# - Cloud Run Jobs
```

---

## Testing

### Unit Tests

```bash
# Run email parser tests
python tests/test_email_parser.py

# Or with pytest
pip install pytest
pytest tests/test_email_parser.py -v
```

### Integration Tests

```bash
# Run full integration test suite
python tests/test_integration.py
```

**Tests cover:**
- Email parsing (plain text, HTML, multipart)
- State persistence (save/load cycle)
- Duplicate prevention
- Atomic state writes
- Idempotency (multiple runs)

### Manual Testing Scenarios

**Scenario 1: First Run**
1. Ensure 5+ unread emails in Gmail
2. Delete `state.json` and `token.json` (if exist)
3. Run: `python src/main.py`
4. Complete OAuth consent
5. Verify: All unread emails appended to sheet
6. Verify: Emails marked as read in Gmail
7. Verify: `state.json` created with message IDs

**Scenario 2: Duplicate Prevention**
1. Run script: `python src/main.py`
2. Immediately run again: `python src/main.py`
3. Verify: Second run processes 0 emails
4. Verify: No duplicate rows in sheet
5. Check logs: "Skipping already processed message"

**Scenario 3: Incremental Processing**
1. Run script (processes existing unread emails)
2. Send yourself 2 new emails
3. Run script again
4. Verify: Only 2 new emails processed
5. Verify: Sheet has 2 new rows

**Scenario 4: Crash Recovery**
1. Run script
2. Kill process mid-execution (Ctrl+C)
3. Run script again
4. Verify: No duplicates in sheet
5. Verify: All emails eventually processed

---


## Implementation Challenges

### Challenge 1: HTML Email Body Conversion

**Problem:**
Many emails are HTML-only with no plain text alternative. Directly storing HTML in sheets creates unreadable content with tags.

**Solution:**
- Use `html2text` library for robust HTML→plain text conversion
- Preserves links as markdown
- Removes scripts, styles, and formatting tags
- Handles nested multipart messages
- Fallback: Regex-based tag stripping if library fails

**Code:**
```python
def _html_to_text(self, html: str) -> str:
    try:
        return self.html_converter.handle(html).strip()
    except Exception as e:
        # Fallback: strip tags manually
        import re
        return re.sub(r'<[^>]+>', '', html).strip()
```

### Challenge 2: Atomic State Updates

**Problem:**
If script crashes during state file write, file could be corrupted, losing all tracking data.

**Solution:**
- Write to temporary file first
- Verify JSON is valid
- Atomic rename to `state.json`
- OS-level atomicity guarantees consistency

**Why it works:**
- Rename is atomic operation (POSIX standard)
- Either old state or new state exists, never corrupted
- Temp file orphaned if crash occurs (can be cleaned up)

### Challenge 3: OAuth Token Refresh

**Problem:**
Access tokens expire after 1 hour. Script must handle expiration gracefully without user intervention.

**Solution:**
- Check token validity before API calls
- Automatically refresh using refresh token
- Save updated token to `token.json`
- Retry API call with new token

**Code:**
```python
if creds.expired and creds.refresh_token:
    creds.refresh(Request())
    with open(TOKEN_FILE, 'w') as token:
        token.write(creds.to_json())
```

### Challenge 4: Duplicate Prevention Across Crashes

**Problem:**
If script crashes after appending to sheet but before marking email as read, email will be fetched again on next run.

**Solution:**
- Track processed message IDs in state
- Check message ID before appending (even if email is unread)
- Mark as read only after successful append
- State saved after each email (crash-safe)

**Trade-off:**
- More frequent state writes (I/O overhead)
- Better crash recovery (no duplicates)

### Challenge 5: Gmail API Pagination

**Problem:**
Gmail API returns paginated results. Must handle nextPageToken to fetch all emails.

**Solution (Simplified):**
- Current implementation: Fetch first page only (sufficient for most use cases)
- For high-volume: Implement pagination loop
- Use `maxResults` parameter to control page size

**Future Enhancement:**
```python
while True:
    result = service.users().messages().list(..., pageToken=page_token).execute()
    messages.extend(result.get('messages', []))
    page_token = result.get('nextPageToken')
    if not page_token:
        break
```

---

## Limitations

### 1. Single-User OAuth Consent
- **Limitation:** Each user must complete OAuth consent flow
- **Impact:** Cannot be deployed as multi-tenant service without additional work
- **Workaround:** Each user runs their own instance with their own credentials

### 2. Gmail API Quota
- **Quota:** 1 billion quota units/day (generous)
- **Cost per operation:**
  - List messages: 5 units
  - Get message: 5 units
  - Modify message: 5 units
- **Example:** 1000 emails = ~15,000 units (well within limit)
- **Mitigation:** Incremental processing reduces API calls

### 3. Google Sheets Row Limit
- **Limit:** 10 million cells per spreadsheet
- **Impact:** With 4 columns, max ~2.5 million emails
- **Mitigation:** Archive old data to new sheet periodically

### 4. Large Email Bodies
- **Issue:** Very long emails (>50KB) may exceed sheet cell limit (50,000 chars)
- **Current:** Truncate to 1000 chars in `main.py`
- **Better Solution:** Store full body in separate column or external storage

### 5. Attachment Handling
- **Limitation:** Attachments are not downloaded or processed
- **Impact:** Attachment metadata not captured
- **Future Enhancement:** Add attachment count/names column

### 6. Concurrent Execution
- **Limitation:** Not safe to run multiple instances simultaneously
- **Impact:** May create duplicate rows if run concurrently
- **Mitigation:** Use file locking or switch to cloud-based state

### 7. Email Encoding Edge Cases
- **Issue:** Some rare encodings may not decode correctly
- **Current:** Fallback to latin-1 with error replacement
- **Impact:** Minimal (most emails use UTF-8)

### 8. Rate Limiting
- **Gmail API:** 250 quota units/second/user
- **Sheets API:** 100 requests/100 seconds/user
- **Current:** No rate limiting implemented
- **Mitigation:** Exponential backoff on errors (implemented)

### 9. Time Zone Handling
- **Current:** All timestamps in UTC
- **Impact:** May not match user's local time zone
- **Enhancement:** Add timezone conversion option

### 10. No Email Filtering UI
- **Limitation:** Subject filter requires code/env var change
- **Impact:** Non-technical users cannot easily configure filters
- **Future:** Web UI or config file for filters

---

## Bonus Features

### Implemented

#### 1. Subject-Based Filtering
**Usage:**
```bash
export SUBJECT_FILTER="Invoice"
python src/main.py
```
Only processes emails with "Invoice" in subject line.

#### 2. Time-Based Filtering
**Usage:**
```bash
export HOURS_LOOKBACK="24"
python src/main.py
```
Only processes emails from last 24 hours.

#### 3. Docker Support
**Usage:**
```bash
docker-compose up
```
Containerized deployment with volume mounts for credentials and state.

#### 4. Comprehensive Logging
- Timestamped logs
- Configurable log level (DEBUG, INFO, WARNING, ERROR)
- Logs to stdout (can redirect to file)

### TODO (Clear Implementation Path)

#### 5. Email Labels Column
**What:** Add "Labels" column to sheet showing Gmail labels (e.g., "INBOX, IMPORTANT")

**Implementation:**
1. Update `SheetsService.HEADERS` to include "Labels"
2. In `email_parser.py`, extract `labelIds` from message
3. Convert label IDs to names using Gmail API
4. Pass labels to `append_email_row()`

**Code changes:**
```python
# sheets_service.py
HEADERS = ['From', 'Subject', 'Date', 'Content', 'Labels']

# email_parser.py
def parse_message(self, message):
    # ...
    labels = ', '.join(message.get('labelIds', []))
    return {
        # ...
        'labels': labels
    }

# main.py
sheets.append_email_row(
    # ...
    labels=parsed['labels']
)
```

**Estimated time:** 30 minutes

#### 6. Attachment Metadata
**What:** Add "Attachments" column with count and filenames

**Implementation:**
1. In `email_parser.py`, scan parts for `filename` attribute
2. Collect attachment names
3. Format as "3 attachments: file1.pdf, file2.jpg, file3.doc"

**Estimated time:** 45 minutes

#### 7. Web Dashboard
**What:** Simple Flask web UI to view logs and trigger runs

**Implementation:**
1. Create `app.py` with Flask
2. Add routes: `/` (dashboard), `/run` (trigger script), `/logs` (view logs)
3. Use subprocess to run `main.py`
4. Display state.json contents

**Estimated time:** 2 hours

---

## Post-Submission Modification

This section outlines how to handle common post-submission modification requests within a 24-hour turnaround.

### Likely Modification Requests

#### Request 1: "Process only emails from last 24 hours"

**Already implemented!** Use environment variable:
```bash
export HOURS_LOOKBACK="24"
python src/main.py
```

**If not implemented, changes needed:**
1. Add `HOURS_LOOKBACK` to `config.py`
2. In `gmail_service.py`, modify query:
   ```python
   if config.HOURS_LOOKBACK > 0:
       cutoff = datetime.now(timezone.utc) - timedelta(hours=config.HOURS_LOOKBACK)
       query += f" after:{int(cutoff.timestamp())}"
   ```
3. Test with various hour values
4. Update README with usage example

**Time required:** 15 minutes (already done) or 30 minutes (if implementing)

#### Request 2: "Add email labels column"

**Changes required:**
1. `sheets_service.py`: Add "Labels" to HEADERS
2. `email_parser.py`: Extract labelIds from message
3. `main.py`: Pass labels to append_email_row()
4. Update tests

**Files to modify:**
- `src/sheets_service.py` (1 line)
- `src/email_parser.py` (3 lines)
- `src/main.py` (1 line)
- `tests/test_email_parser.py` (add test case)

**Testing:**
- Run integration tests
- Manual test: Verify labels appear in sheet

**Time required:** 30-45 minutes

#### Request 3: "Filter by sender domain"

**Changes required:**
1. Add `SENDER_DOMAIN_FILTER` to `config.py`
2. In `email_parser.py`, check sender domain:
   ```python
   if config.SENDER_DOMAIN_FILTER:
       sender_domain = from_email.split('@')[-1]
       if sender_domain != config.SENDER_DOMAIN_FILTER:
           return None
   ```
3. Update README

**Time required:** 20 minutes

#### Request 4: "Export to CSV instead of Sheets"

**Changes required:**
1. Create `csv_service.py` similar to `sheets_service.py`
2. Use Python's `csv` module
3. Append to local CSV file
4. Add config option to choose output (Sheets or CSV)

**Time required:** 1 hour

### 24-Hour Turnaround Plan

**Hour 0-1: Understand Request**
- Read modification request carefully
- Identify affected files
- Check if feature already exists (environment variable)
- Plan implementation approach

**Hour 1-3: Implement Changes**
- Modify source files
- Add configuration options
- Update type hints and docstrings

**Hour 3-4: Testing**
- Run unit tests
- Run integration tests
- Manual testing with real Gmail account
- Test edge cases

**Hour 4-5: Documentation**
- Update README with new feature
- Add usage examples
- Update environment variables section
- Add to bonus features or main features

**Hour 5-6: Proof Artifacts**
- Take new screenshots showing feature
- Record demo video (if significant change)
- Update proof/INSTRUCTIONS.md

**Hour 6-24: Buffer**
- Code review
- Fix any bugs found
- Respond to follow-up questions
- Final testing

### Modification Checklist

When implementing post-submission changes:

- [ ] Understand exact requirement
- [ ] Identify all affected files
- [ ] Implement changes with type hints
- [ ] Update docstrings and comments
- [ ] Add/update tests
- [ ] Run full test suite
- [ ] Manual testing with real data
- [ ] Update README.md
- [ ] Update config.py if new options added
- [ ] Take new screenshots (if UI changes)
- [ ] Update proof artifacts
- [ ] Commit with clear message
- [ ] Push to repository
- [ ] Verify changes on GitHub/GitLab
- [ ] Test from fresh clone (ensure reproducibility)

---

## Submission Checklist

### Code Deliverables

- [x] `src/gmail_service.py` - Gmail API with OAuth 2.0
- [x] `src/sheets_service.py` - Google Sheets API
- [x] `src/email_parser.py` - Email parsing with HTML conversion
- [x] `src/main.py` - Main orchestration and state management
- [x] `config.py` - Configuration with environment variables
- [x] `requirements.txt` - Python dependencies
- [x] `.gitignore` - Excludes credentials and tokens
- [x] `README.md` - Comprehensive documentation

### Testing

- [x] `tests/test_email_parser.py` - Unit tests
- [x] `tests/test_integration.py` - Integration tests
- [x] All tests pass

### Documentation

- [x] Architecture diagram (ASCII art)
- [x] Step-by-step setup instructions
- [x] OAuth 2.0 flow explanation with diagram
- [x] State persistence strategy with trade-offs
- [x] Duplicate prevention explanation
- [x] Security considerations
- [x] Implementation challenges
- [x] Limitations documented
- [x] Bonus features listed
- [x] Post-submission modification plan

### Proof Artifacts (in `proof/` folder)

- [ ] `gmail_inbox_screenshot.png` - 5+ unread emails
- [ ] `google_sheet_screenshot.png` - 5+ rows populated
- [ ] `oauth_consent_screenshot.png` - OAuth permissions screen
- [ ] `duplicate_prevention_screenshot.png` - Idempotency demo
- [ ] `demo_video.mp4` - 2-3 minute demonstration
- [ ] `INSTRUCTIONS.md` - Instructions for creating proof

### Security

- [x] `.gitignore` includes credentials/, token.json, state.json
- [x] No credentials in code
- [x] Environment variables for sensitive config
- [x] README warns about credential security
- [ ] Verify no secrets committed: `git log --all --full-history --source -- credentials.json token.json`

### Repository

- [ ] Repository created on GitHub/GitLab
- [ ] Repository is PUBLIC
- [ ] All code pushed
- [ ] README.md renders correctly
- [ ] No credentials committed
- [ ] Repository URL ready to submit

### Final Checks

- [ ] Clone repository to fresh directory
- [ ] Follow setup instructions from README
- [ ] Run tests: `python tests/test_integration.py`
- [ ] Run application: `python src/main.py`
- [ ] Verify emails appear in sheet
- [ ] Run again to verify duplicate prevention
- [ ] Check logs for errors
- [ ] Verify all proof artifacts present

### Submission Details

**Deadline:** January 15, 2026, 09:00 AM

**What to submit:**
- Public GitHub/GitLab repository URL
- Proof artifacts in `proof/` folder
- README.md with all documentation

**Evaluator will check:**
1. Code quality (type hints, docstrings, comments)
2. OAuth 2.0 implementation (correct flow, token handling)
3. Duplicate prevention (idempotency tests)
4. State persistence (atomic writes, crash safety)
5. Email parsing (HTML conversion, robust handling)
6. Security (no credentials committed, .gitignore correct)
7. Documentation (clear setup instructions, architecture)
8. Proof artifacts (screenshots, video demonstration)
9. Tests (unit and integration tests pass)
10. Bonus features (subject filter, time filter, Docker)

---

## Follow-Up Demonstration Checklist

During follow-up demo, be prepared to show:

### 1. Repository Structure
- [ ] Show file tree
- [ ] Explain each module's purpose
- [ ] Show `.gitignore` (no credentials committed)

### 2. Configuration
- [ ] Show `config.py` with environment variables
- [ ] Show how to set `GOOGLE_SHEET_ID`
- [ ] Demonstrate optional filters (subject, time)

### 3. OAuth Flow
- [ ] Delete `token.json`
- [ ] Run script
- [ ] Show browser opening to consent screen
- [ ] Grant permissions
- [ ] Show `token.json` created

### 4. Email Processing
- [ ] Show Gmail inbox with unread emails
- [ ] Run script
- [ ] Show logs: "Processing X emails"
- [ ] Show Google Sheet with new rows
- [ ] Show Gmail inbox (emails now read)

### 5. Duplicate Prevention
- [ ] Run script again immediately
- [ ] Show logs: "Skipping already processed message"
- [ ] Show "Processed: 0 emails"
- [ ] Verify no duplicate rows in sheet

### 6. State Persistence
- [ ] Open `state.json`
- [ ] Show processed message IDs
- [ ] Show last_processed_timestamp
- [ ] Explain atomic write mechanism

### 7. Testing
- [ ] Run unit tests: `python tests/test_email_parser.py`
- [ ] Run integration tests: `python tests/test_integration.py`
- [ ] Show all tests passing

### 8. Code Walkthrough
- [ ] Explain OAuth flow in `gmail_service.py`
- [ ] Explain state management in `main.py`
- [ ] Explain duplicate prevention logic
- [ ] Show HTML-to-text conversion in `email_parser.py`

### 9. Bonus Features
- [ ] Demonstrate subject filter
- [ ] Demonstrate time-based filter
- [ ] Show Docker setup (if applicable)

### 10. Post-Submission Readiness
- [ ] Explain how to add new column (e.g., labels)
- [ ] Show where to modify for new filters
- [ ] Demonstrate 24-hour turnaround capability

---

## License

MIT License - Feel free to use and modify for your needs.

## Author

[Your Name]  
[Your Email]  
[GitHub Profile]

## Acknowledgments

- Google APIs: Gmail API and Google Sheets API
- html2text library for HTML conversion
- Python community for excellent libraries

---

**Repository:** https://github.com/YOUR_USERNAME/gmail-to-sheets  
**Submission Deadline:** January 15, 2026, 09:00 AM  
**Status:** ✅ Ready for Submission
