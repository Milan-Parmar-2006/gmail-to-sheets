"""
Gmail Service Module

Handles OAuth 2.0 authentication and Gmail API interactions.

OAuth 2.0 Flow (Authorization Code Flow):
┌─────────┐                                  ┌──────────────┐
│  User   │                                  │ Google OAuth │
│ (Local) │                                  │   Server     │
└────┬────┘                                  └──────┬───────┘
     │                                              │
     │ 1. Request authorization (browser opens)     │
     ├─────────────────────────────────────────────>│
     │                                              │
     │ 2. User grants consent                       │
     │<─────────────────────────────────────────────┤
     │                                              │
     │ 3. Authorization code returned               │
     │<─────────────────────────────────────────────┤
     │                                              │
     │ 4. Exchange code for tokens                  │
     ├─────────────────────────────────────────────>│
     │                                              │
     │ 5. Access token + Refresh token              │
     │<─────────────────────────────────────────────┤
     │                                              │
     │ 6. Store tokens in token.json                │
     │                                              │
     │ 7. Use access token for API calls            │
     │                                              │
     │ 8. When expired, use refresh token           │
     ├─────────────────────────────────────────────>│
     │                                              │
     │ 9. New access token                          │
     │<─────────────────────────────────────────────┤
     └──────────────────────────────────────────────┘

Token Management:
- Access Token: Short-lived (1 hour), used for API requests
- Refresh Token: Long-lived, used to obtain new access tokens
- Tokens stored in token.json (MUST be kept secure, excluded from VCS)
"""

import os
import logging
import time
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

import config

logger = logging.getLogger(__name__)


class GmailService:
    """
    Gmail API service wrapper with OAuth 2.0 authentication.
    
    Handles:
    - OAuth 2.0 authorization code flow
    - Token refresh and persistence
    - Fetching unread emails
    - Marking emails as read
    """
    
    def __init__(self):
        """Initialize Gmail service with OAuth 2.0 credentials."""
        self.creds: Optional[Credentials] = None
        self.service = None
        self._authenticate()
    
    def _authenticate(self) -> None:
        """
        Perform OAuth 2.0 authentication flow.
        
        Flow:
        1. Check if token.json exists (previous authentication)
        2. If exists and valid, load credentials
        3. If expired but has refresh_token, refresh access token
        4. If no valid credentials, initiate OAuth consent flow
        5. Save credentials to token.json for future use
        
        Security Notes:
        - token.json contains sensitive refresh tokens
        - Must be excluded from version control
        - File permissions should be restricted (600 on Unix)
        """
        # Step 1: Check for existing token
        if os.path.exists(config.TOKEN_FILE):
            logger.info(f"Loading existing credentials from {config.TOKEN_FILE}")
            self.creds = Credentials.from_authorized_user_file(
                config.TOKEN_FILE, 
                config.SCOPES
            )
        
        # Step 2: Validate and refresh if needed
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                # Step 3: Refresh expired access token using refresh token
                logger.info("Access token expired, refreshing...")
                try:
                    self.creds.refresh(Request())
                    logger.info("Access token refreshed successfully")
                except Exception as e:
                    logger.error(f"Token refresh failed: {e}")
                    # If refresh fails, re-authenticate
                    self.creds = None
            
            # Step 4: No valid credentials, start OAuth flow
            if not self.creds:
                logger.info("No valid credentials, starting OAuth flow...")
                if not os.path.exists(config.CREDENTIALS_FILE):
                    raise FileNotFoundError(
                        f"Credentials file not found: {config.CREDENTIALS_FILE}\n"
                        "Please download OAuth 2.0 credentials from Google Cloud Console."
                    )
                
                # InstalledAppFlow handles the authorization code flow:
                # - Starts local server on localhost:8080 (or random port)
                # - Opens browser to Google OAuth consent screen
                # - User grants permissions
                # - Google redirects to localhost with authorization code
                # - Flow exchanges code for access + refresh tokens
                flow = InstalledAppFlow.from_client_secrets_file(
                    config.CREDENTIALS_FILE,
                    config.SCOPES
                )
                self.creds = flow.run_local_server(port=0)
                logger.info("OAuth flow completed successfully")
            
            # Step 5: Save credentials for future runs
            # This avoids requiring user consent on every execution
            with open(config.TOKEN_FILE, 'w') as token:
                token.write(self.creds.to_json())
            logger.info(f"Credentials saved to {config.TOKEN_FILE}")
        
        # Build Gmail API service
        self.service = build('gmail', 'v1', credentials=self.creds)
        logger.info("Gmail service initialized")
    
    def fetch_unread_emails(
        self, 
        after_timestamp: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Fetch unread emails from inbox with optional time filter.
        
        Args:
            after_timestamp: RFC3339 timestamp to fetch emails after
                           (e.g., "2024-01-01T00:00:00Z")
        
        Returns:
            List of email message dictionaries with full metadata
        
        Implements exponential backoff retry for transient failures.
        """
        query = config.GMAIL_QUERY
        
        # Add timestamp filter if provided (for incremental processing)
        if after_timestamp:
            query += f" after:{self._rfc3339_to_gmail_date(after_timestamp)}"
        
        # Add hours lookback filter (bonus feature)
        if config.HOURS_LOOKBACK > 0:
            from datetime import timedelta
            cutoff = datetime.now(timezone.utc) - timedelta(hours=config.HOURS_LOOKBACK)
            query += f" after:{int(cutoff.timestamp())}"
        
        logger.info(f"Fetching emails with query: {query}")
        
        messages = []
        retry_count = 0
        backoff = config.INITIAL_BACKOFF_SECONDS
        
        while retry_count < config.MAX_RETRIES:
            try:
                # List message IDs matching query
                result = self.service.users().messages().list(
                    userId='me',
                    q=query,
                    labelIds=[config.GMAIL_LABEL]
                ).execute()
                
                message_ids = result.get('messages', [])
                logger.info(f"Found {len(message_ids)} unread emails")
                
                # Fetch full message details for each ID
                for msg_ref in message_ids:
                    msg = self._fetch_message_with_retry(msg_ref['id'])
                    if msg:
                        messages.append(msg)
                
                return messages
                
            except HttpError as e:
                retry_count += 1
                if retry_count >= config.MAX_RETRIES:
                    logger.error(f"Failed to fetch emails after {config.MAX_RETRIES} retries: {e}")
                    raise
                
                logger.warning(f"API error (attempt {retry_count}/{config.MAX_RETRIES}): {e}")
                time.sleep(backoff)
                backoff = min(backoff * 2, config.MAX_BACKOFF_SECONDS)
        
        return messages
    
    def _fetch_message_with_retry(self, message_id: str) -> Optional[Dict[str, Any]]:
        """Fetch single message with retry logic."""
        retry_count = 0
        backoff = config.INITIAL_BACKOFF_SECONDS
        
        while retry_count < config.MAX_RETRIES:
            try:
                msg = self.service.users().messages().get(
                    userId='me',
                    id=message_id,
                    format='full'
                ).execute()
                return msg
            except HttpError as e:
                retry_count += 1
                if retry_count >= config.MAX_RETRIES:
                    logger.error(f"Failed to fetch message {message_id}: {e}")
                    return None
                logger.warning(f"Retry {retry_count} for message {message_id}")
                time.sleep(backoff)
                backoff = min(backoff * 2, config.MAX_BACKOFF_SECONDS)
        
        return None
    
    def mark_as_read(self, message_id: str) -> bool:
        """
        Mark email as read by removing UNREAD label.
        
        Args:
            message_id: Gmail message ID
        
        Returns:
            True if successful, False otherwise
        
        Note: Only called AFTER successful append to sheet (idempotency).
        """
        retry_count = 0
        backoff = config.INITIAL_BACKOFF_SECONDS
        
        while retry_count < config.MAX_RETRIES:
            try:
                self.service.users().messages().modify(
                    userId='me',
                    id=message_id,
                    body={'removeLabelIds': ['UNREAD']}
                ).execute()
                logger.info(f"Marked message {message_id} as read")
                return True
            except HttpError as e:
                retry_count += 1
                if retry_count >= config.MAX_RETRIES:
                    logger.error(f"Failed to mark message {message_id} as read: {e}")
                    return False
                logger.warning(f"Retry {retry_count} marking message {message_id} as read")
                time.sleep(backoff)
                backoff = min(backoff * 2, config.MAX_BACKOFF_SECONDS)
        
        return False
    
    @staticmethod
    def _rfc3339_to_gmail_date(rfc3339: str) -> str:
        """Convert RFC3339 timestamp to Gmail query date format (Unix timestamp)."""
        dt = datetime.fromisoformat(rfc3339.replace('Z', '+00:00'))
        return str(int(dt.timestamp()))
