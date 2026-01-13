# Quick Start Guide

Get up and running in 10 minutes!

## Prerequisites

- Python 3.8+
- Google account
- 5 minutes

## Steps

### 1. Clone and Install (2 minutes)

```bash
git clone https://github.com/YOUR_USERNAME/gmail-to-sheets.git
cd gmail-to-sheets
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Enable APIs (3 minutes)

1. Go to https://console.cloud.google.com/
2. Create new project
3. Enable "Gmail API" and "Google Sheets API"
4. Go to Credentials → Create OAuth Client ID → Desktop App
5. Download JSON → Save as `credentials/credentials.json`

### 3. Create Sheet (1 minute)

1. Go to https://sheets.google.com
2. Create new spreadsheet
3. Copy Sheet ID from URL: `https://docs.google.com/spreadsheets/d/SHEET_ID/edit`
4. Set environment variable:
   ```bash
   export GOOGLE_SHEET_ID="your_sheet_id_here"
   ```

### 4. Run (2 minutes)

```bash
python src/main.py
```

- Browser opens → Sign in → Allow permissions
- Script processes unread emails
- Check your Google Sheet!

### 5. Run Again (Test Duplicate Prevention)

```bash
python src/main.py
```

Should show: "Processed: 0 emails" (no duplicates!)

## Troubleshooting

**"credentials.json not found"**
- Ensure file is in `credentials/` folder
- Check filename is exactly `credentials.json`

**"SHEET_ID not configured"**
- Set environment variable: `export GOOGLE_SHEET_ID="..."`
- Or edit `config.py` and set `SHEET_ID = "..."`

**"No module named 'google'"**
- Activate virtual environment
- Run: `pip install -r requirements.txt`

**OAuth consent screen shows "unverified app"**
- Normal for personal projects
- Click "Advanced" → "Go to Gmail to Sheets (unsafe)"
- Safe because you created the app

## Next Steps

- Read full [README.md](README.md) for detailed documentation
- Run tests: `python tests/test_integration.py`
- Set up scheduled runs (cron/Task Scheduler)
- Try bonus features (subject filter, time filter)

## Support

See [README.md](README.md) for:
- Detailed setup instructions
- OAuth flow explanation
- Security best practices
- Troubleshooting guide
