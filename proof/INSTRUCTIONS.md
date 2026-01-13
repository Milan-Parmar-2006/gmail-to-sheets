# Proof Artifacts Instructions

This document describes the exact proof artifacts required for submission.

## Required Files in `proof/` Folder

### 1. `gmail_inbox_screenshot.png`
**What to capture:**
- Gmail inbox showing at least 5 unread emails
- Emails should have visible subjects and timestamps
- Unread indicator (bold text) should be visible

**Privacy/Blur Rules:**
- Blur personal email addresses in From field
- Blur sensitive subject lines (keep generic ones visible)
- Blur any personal information in preview text
- Keep timestamps visible
- Keep unread count visible

**How to capture:**
1. Open Gmail in browser
2. Ensure you have 5+ unread emails in Inbox
3. Take screenshot showing email list
4. Use image editor to blur sensitive information
5. Save as `gmail_inbox_screenshot.png`

### 2. `google_sheet_screenshot.png`
**What to capture:**
- Google Sheet with EmailData tab open
- At least 5 rows of email data (plus header row)
- All 4 columns visible: From, Subject, Date, Content
- Sheet URL visible in browser (with Sheet ID)

**Privacy/Blur Rules:**
- Blur email addresses in From column
- Blur sensitive subjects
- Blur sensitive content
- Keep column headers visible
- Keep date/time stamps visible
- Blur Sheet ID in URL if desired

**How to capture:**
1. Open Google Sheet in browser after running script
2. Ensure EmailData tab is selected
3. Zoom to show all columns and at least 5 data rows
4. Take screenshot
5. Blur sensitive information
6. Save as `google_sheet_screenshot.png`

### 3. `oauth_consent_screenshot.png`
**What to capture:**
- Google OAuth consent screen
- Showing requested permissions (Gmail readonly, Sheets)
- Your Google account email (can be blurred)
- "Allow" button visible

**How to capture:**
1. Delete `token.json` file
2. Run `python src/main.py`
3. Browser will open to OAuth consent screen
4. Take screenshot before clicking "Allow"
5. Blur email address if desired
6. Save as `oauth_consent_screenshot.png`
7. Click "Allow" to complete authentication

### 4. `state_file_screenshot.png` (Optional but recommended)
**What to capture:**
- Contents of `state.json` file
- Showing processed message IDs and timestamps
- Demonstrates state persistence

**How to capture:**
1. Open `state.json` in text editor after running script
2. Take screenshot showing JSON structure
3. Save as `state_file_screenshot.png`

### 5. `duplicate_prevention_screenshot.png`
**What to capture:**
- Terminal output showing script run twice
- First run: "Processing X emails"
- Second run: "Skipping already processed message" logs
- Demonstrates idempotency

**How to capture:**
1. Run script first time: `python src/main.py`
2. Run script second time immediately: `python src/main.py`
3. Take screenshot of terminal showing both runs
4. Save as `duplicate_prevention_screenshot.png`

## Screen Recording Requirements

**Filename:** `demo_video.mp4` or `demo_video.webm`

**Duration:** 2-3 minutes

**Content to demonstrate:**

1. **Setup (30 seconds)**
   - Show project structure in file explorer
   - Show `credentials.json` exists (don't open it)
   - Show `config.py` with SHEET_ID configured

2. **First Run (60 seconds)**
   - Open terminal
   - Run `python src/main.py`
   - Show OAuth flow (if token.json doesn't exist)
   - Show log output: "Processing X emails"
   - Show "Marked message as read" logs
   - Show "Processing complete" summary

3. **Verify Results (30 seconds)**
   - Open Google Sheet in browser
   - Show new rows appended
   - Show timestamps and data

4. **Duplicate Prevention (30 seconds)**
   - Return to terminal
   - Run `python src/main.py` again
   - Show "Skipping already processed message" logs
   - Show "Processed: 0 emails" (no duplicates)

5. **State Persistence (20 seconds)**
   - Open `state.json` in text editor
   - Show processed message IDs
   - Show last_processed_timestamp

**Recording Tools:**
- Windows: Xbox Game Bar (Win+G), OBS Studio
- Mac: QuickTime, OBS Studio
- Linux: SimpleScreenRecorder, OBS Studio

**Tips:**
- Use 1080p resolution
- Ensure text is readable
- Speak or add captions to explain what you're doing
- Blur sensitive information in real-time or post-process

## Checklist Before Submission

- [ ] `gmail_inbox_screenshot.png` - Shows 5+ unread emails
- [ ] `google_sheet_screenshot.png` - Shows 5+ rows in sheet
- [ ] `oauth_consent_screenshot.png` - Shows OAuth permissions
- [ ] `duplicate_prevention_screenshot.png` - Shows idempotency
- [ ] `demo_video.mp4` - 2-3 minute demonstration
- [ ] All sensitive information blurred
- [ ] All files in `proof/` folder
- [ ] README.md completed with setup instructions
- [ ] Repository pushed to GitHub/GitLab (public)
- [ ] No credentials committed (check .gitignore)

## Submission Deadline

**Date:** January 15, 2026, 09:00 AM

Ensure repository is public and accessible before deadline.
