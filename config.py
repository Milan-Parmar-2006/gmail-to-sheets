"""
Configuration module for Gmail-to-Sheets application.
Centralizes all configuration constants and environment variable handling.
"""
import os
from typing import List

# OAuth 2.0 Scopes
# Gmail: readonly access to fetch emails
# Sheets: full access to append rows
SCOPES: List[str] = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/spreadsheets'
]

# Credentials file path (downloaded from Google Cloud Console)
# SECURITY: This file must NEVER be committed to version control
CREDENTIALS_FILE: str = os.getenv(
    'GMAIL_CREDENTIALS_PATH',
    'credentials/credentials.json'
)

# Token storage path (generated after OAuth consent)
# Contains access token and refresh token
TOKEN_FILE: str = os.getenv(
    'GMAIL_TOKEN_PATH',
    'token.json'
)

# State persistence file (tracks last processed email)
STATE_FILE: str = os.getenv(
    'STATE_FILE_PATH',
    'state.json'
)

# Google Sheet ID (extract from sheet URL)
# Example URL: https://docs.google.com/spreadsheets/d/SHEET_ID_HERE/edit
SHEET_ID: str = os.getenv(
    'GOOGLE_SHEET_ID',
    ''  # Must be set via environment variable or updated here
)

# Sheet tab name where emails will be appended
SHEET_NAME: str = os.getenv('SHEET_NAME', 'EmailData')

# Gmail query parameters
GMAIL_LABEL: str = 'INBOX'
GMAIL_QUERY: str = 'is:unread'  # Only fetch unread emails

# Optional: Filter by subject keyword (bonus feature)
SUBJECT_FILTER: str = os.getenv('SUBJECT_FILTER', '')  # e.g., "Invoice"

# Optional: Process only emails from last N hours (bonus feature)
HOURS_LOOKBACK: int = int(os.getenv('HOURS_LOOKBACK', '0'))  # 0 = disabled

# Retry configuration for API calls
MAX_RETRIES: int = 3
INITIAL_BACKOFF_SECONDS: float = 1.0
MAX_BACKOFF_SECONDS: float = 32.0

# Logging configuration
LOG_FORMAT: str = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
LOG_LEVEL: str = os.getenv('LOG_LEVEL', 'INFO')
