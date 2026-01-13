"""
Google Sheets Service Module

Handles Google Sheets API interactions for appending email data.
"""

import os
import logging
import time
from typing import List, Optional

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

import config

logger = logging.getLogger(__name__)


class SheetsService:
    """
    Google Sheets API service wrapper.
    
    Handles:
    - Appending email rows to sheet
    - Retry logic for transient failures
    - Sheet initialization (header row)
    """
    
    # Column headers for email data
    HEADERS = ['From', 'Subject', 'Date', 'Content']
    
    def __init__(self):
        """Initialize Sheets service using existing OAuth credentials."""
        if not os.path.exists(config.TOKEN_FILE):
            raise FileNotFoundError(
                f"Token file not found: {config.TOKEN_FILE}\n"
                "Please authenticate with Gmail first."
            )
        
        # Reuse credentials from Gmail authentication
        # Both services use the same OAuth token with combined scopes
        self.creds = Credentials.from_authorized_user_file(
            config.TOKEN_FILE,
            config.SCOPES
        )
        
        self.service = build('sheets', 'v4', credentials=self.creds)
        logger.info("Sheets service initialized")
        
        # Ensure sheet has header row
        self._ensure_headers()
    
    def _ensure_headers(self) -> None:
        """
        Ensure sheet has header row. If sheet is empty, add headers.
        
        This is idempotent - safe to call multiple times.
        """
        if not config.SHEET_ID:
            logger.warning("SHEET_ID not configured, skipping header check")
            return
        
        try:
            # Check if sheet has any data
            result = self.service.spreadsheets().values().get(
                spreadsheetId=config.SHEET_ID,
                range=f'{config.SHEET_NAME}!A1:D1'
            ).execute()
            
            values = result.get('values', [])
            
            # If empty or headers don't match, write headers
            if not values or values[0] != self.HEADERS:
                logger.info("Initializing sheet with headers")
                self.service.spreadsheets().values().update(
                    spreadsheetId=config.SHEET_ID,
                    range=f'{config.SHEET_NAME}!A1:D1',
                    valueInputOption='RAW',
                    body={'values': [self.HEADERS]}
                ).execute()
                logger.info("Headers written successfully")
        except HttpError as e:
            logger.error(f"Failed to ensure headers: {e}")
            # Non-fatal, continue execution
    
    def append_email_row(
        self,
        from_email: str,
        subject: str,
        date: str,
        content: str
    ) -> bool:
        """
        Append single email as new row to sheet.
        
        Args:
            from_email: Sender email address
            subject: Email subject
            date: ISO 8601 timestamp
            content: Plain text email body
        
        Returns:
            True if successful, False otherwise
        
        Implements exponential backoff retry for transient failures.
        This operation is idempotent when combined with duplicate detection.
        """
        if not config.SHEET_ID:
            logger.error("SHEET_ID not configured")
            return False
        
        row = [from_email, subject, date, content]
        
        retry_count = 0
        backoff = config.INITIAL_BACKOFF_SECONDS
        
        while retry_count < config.MAX_RETRIES:
            try:
                # APPEND mode adds row after last row with data
                # This is atomic at the API level
                result = self.service.spreadsheets().values().append(
                    spreadsheetId=config.SHEET_ID,
                    range=f'{config.SHEET_NAME}!A:D',
                    valueInputOption='RAW',
                    insertDataOption='INSERT_ROWS',
                    body={'values': [row]}
                ).execute()
                
                updates = result.get('updates', {})
                logger.info(
                    f"Appended row: {updates.get('updatedRows', 0)} rows, "
                    f"range: {updates.get('updatedRange', 'unknown')}"
                )
                return True
                
            except HttpError as e:
                retry_count += 1
                if retry_count >= config.MAX_RETRIES:
                    logger.error(f"Failed to append row after {config.MAX_RETRIES} retries: {e}")
                    return False
                
                logger.warning(f"API error (attempt {retry_count}/{config.MAX_RETRIES}): {e}")
                time.sleep(backoff)
                backoff = min(backoff * 2, config.MAX_BACKOFF_SECONDS)
        
        return False
    
    def batch_append_rows(self, rows: List[List[str]]) -> bool:
        """
        Append multiple email rows in single API call (more efficient).
        
        Args:
            rows: List of [from, subject, date, content] lists
        
        Returns:
            True if successful, False otherwise
        """
        if not config.SHEET_ID or not rows:
            return False
        
        retry_count = 0
        backoff = config.INITIAL_BACKOFF_SECONDS
        
        while retry_count < config.MAX_RETRIES:
            try:
                result = self.service.spreadsheets().values().append(
                    spreadsheetId=config.SHEET_ID,
                    range=f'{config.SHEET_NAME}!A:D',
                    valueInputOption='RAW',
                    insertDataOption='INSERT_ROWS',
                    body={'values': rows}
                ).execute()
                
                updates = result.get('updates', {})
                logger.info(f"Batch appended {updates.get('updatedRows', 0)} rows")
                return True
                
            except HttpError as e:
                retry_count += 1
                if retry_count >= config.MAX_RETRIES:
                    logger.error(f"Batch append failed: {e}")
                    return False
                
                logger.warning(f"Retry {retry_count} for batch append")
                time.sleep(backoff)
                backoff = min(backoff * 2, config.MAX_BACKOFF_SECONDS)
        
        return False
