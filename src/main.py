"""
Gmail to Sheets - Main Application

Orchestrates the email-to-sheet pipeline:
1. Authenticate with Gmail and Sheets APIs
2. Load state (last processed email)
3. Fetch unread emails since last run
4. Parse and filter emails
5. Append to Google Sheet
6. Mark emails as read
7. Update state atomically

State Persistence Strategy (Option A - Local state.json):
- Stores last processed message ID and timestamp
- Atomic write with temp file + rename
- Simple, fast, works for single-machine deployments
- See README for trade-offs vs. cloud-based state
"""

import json
import logging
import os
import sys
import tempfile
from typing import Dict, Set, Optional
from datetime import datetime, timezone

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.gmail_service import GmailService
from src.sheets_service import SheetsService
from src.email_parser import EmailParser
import config

# Configure logging
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format=config.LOG_FORMAT
)
logger = logging.getLogger(__name__)


class StateManager:
    """
    Manages persistent state for incremental email processing.
    
    State Structure:
    {
        "last_processed_timestamp": "2024-01-01T12:00:00+00:00",
        "processed_message_ids": ["msg_id_1", "msg_id_2", ...],
        "last_run_timestamp": "2024-01-01T12:05:00+00:00"
    }
    
    Duplicate Prevention Strategy:
    - Track processed message IDs in memory during run
    - Persist IDs to state file (limited to last 1000 for size)
    - Use timestamp as primary cursor for fetching
    - Message IDs as secondary check for duplicates
    
    Atomicity:
    - Write to temp file first
    - Verify JSON is valid
    - Atomic rename to state.json
    - On crash, state.json remains consistent
    """
    
    def __init__(self, state_file: str = config.STATE_FILE):
        """Initialize state manager."""
        self.state_file = state_file
        self.state = self._load_state()
        
        # In-memory set for fast duplicate checking during current run
        self.processed_ids: Set[str] = set(
            self.state.get('processed_message_ids', [])
        )
    
    def _load_state(self) -> Dict:
        """
        Load state from file.
        
        Returns empty state if file doesn't exist or is corrupted.
        """
        if not os.path.exists(self.state_file):
            logger.info("No existing state file, starting fresh")
            return {
                'last_processed_timestamp': None,
                'processed_message_ids': [],
                'last_run_timestamp': None
            }
        
        try:
            with open(self.state_file, 'r') as f:
                state = json.load(f)
            logger.info(f"Loaded state: last run at {state.get('last_run_timestamp')}")
            return state
        except Exception as e:
            logger.error(f"Failed to load state file: {e}")
            logger.warning("Starting with empty state")
            return {
                'last_processed_timestamp': None,
                'processed_message_ids': [],
                'last_run_timestamp': None
            }
    
    def save_state(self) -> bool:
        """
        Atomically save state to file.
        
        Process:
        1. Write to temporary file in same directory
        2. Verify JSON is valid
        3. Atomic rename to state.json
        
        This ensures state.json is never corrupted, even if process crashes.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            # Limit stored message IDs to prevent unbounded growth
            # Keep only last 1000 IDs (sufficient for duplicate detection)
            stored_ids = list(self.processed_ids)[-1000:]
            
            state_data = {
                'last_processed_timestamp': self.state.get('last_processed_timestamp'),
                'processed_message_ids': stored_ids,
                'last_run_timestamp': datetime.now(timezone.utc).isoformat()
            }
            
            # Write to temp file in same directory (ensures same filesystem)
            state_dir = os.path.dirname(self.state_file) or '.'
            with tempfile.NamedTemporaryFile(
                mode='w',
                dir=state_dir,
                delete=False,
                suffix='.tmp'
            ) as tmp_file:
                json.dump(state_data, tmp_file, indent=2)
                tmp_path = tmp_file.name
            
            # Verify temp file is valid JSON
            with open(tmp_path, 'r') as f:
                json.load(f)
            
            # Atomic rename (overwrites existing state.json)
            # On Windows, need to remove target first
            if os.path.exists(self.state_file):
                os.remove(self.state_file)
            os.rename(tmp_path, self.state_file)
            
            logger.info(f"State saved: {len(stored_ids)} message IDs tracked")
            return True
        
        except Exception as e:
            logger.error(f"Failed to save state: {e}")
            # Clean up temp file if it exists
            try:
                if 'tmp_path' in locals() and os.path.exists(tmp_path):
                    os.remove(tmp_path)
            except:
                pass
            return False
    
    def is_processed(self, message_id: str) -> bool:
        """Check if message ID has been processed."""
        return message_id in self.processed_ids
    
    def mark_processed(self, message_id: str, timestamp: str) -> None:
        """
        Mark message as processed.
        
        Args:
            message_id: Gmail message ID
            timestamp: ISO 8601 timestamp of email
        """
        self.processed_ids.add(message_id)
        
        # Update last processed timestamp if newer
        current_last = self.state.get('last_processed_timestamp')
        if not current_last or timestamp > current_last:
            self.state['last_processed_timestamp'] = timestamp
    
    def get_last_timestamp(self) -> Optional[str]:
        """Get timestamp of last processed email."""
        return self.state.get('last_processed_timestamp')


def main():
    """
    Main application entry point.
    
    Pipeline:
    1. Initialize services (Gmail, Sheets, Parser)
    2. Load state (last processed timestamp)
    3. Fetch unread emails since last run
    4. For each email:
       a. Check if already processed (duplicate prevention)
       b. Parse email data
       c. Append to Google Sheet
       d. Mark as read (only after successful append)
       e. Update state
    5. Save state atomically
    
    Error Handling:
    - Transient API errors: Retry with exponential backoff
    - Permanent errors: Log and continue with next email
    - State corruption: Start fresh (safe default)
    
    Idempotency:
    - Message IDs tracked to prevent duplicate appends
    - Emails marked read only after successful append
    - State saved after each successful email (crash-safe)
    """
    logger.info("=" * 60)
    logger.info("Gmail to Sheets - Starting")
    logger.info("=" * 60)
    
    # Validate configuration
    if not config.SHEET_ID:
        logger.error("GOOGLE_SHEET_ID not configured!")
        logger.error("Set environment variable or update config.py")
        return 1
    
    try:
        # Initialize services
        logger.info("Initializing services...")
        gmail = GmailService()
        sheets = SheetsService()
        parser = EmailParser()
        state = StateManager()
        
        # Get last processed timestamp for incremental fetch
        last_timestamp = state.get_last_timestamp()
        if last_timestamp:
            logger.info(f"Resuming from: {last_timestamp}")
        else:
            logger.info("First run - processing all unread emails")
        
        # Fetch unread emails
        logger.info("Fetching unread emails...")
        messages = gmail.fetch_unread_emails(after_timestamp=last_timestamp)
        
        if not messages:
            logger.info("No new unread emails found")
            return 0
        
        logger.info(f"Processing {len(messages)} emails...")
        
        # Process each email
        processed_count = 0
        skipped_count = 0
        
        for message in messages:
            message_id = message['id']
            
            # Duplicate prevention: Check if already processed
            if state.is_processed(message_id):
                logger.info(f"Skipping already processed message: {message_id}")
                skipped_count += 1
                continue
            
            # Parse email
            parsed = parser.parse_message(message)
            if not parsed:
                logger.warning(f"Failed to parse message {message_id}, skipping")
                skipped_count += 1
                continue
            
            logger.info(
                f"Processing: From={parsed['from']}, "
                f"Subject={parsed['subject'][:50]}..."
            )
            
            # Append to sheet
            success = sheets.append_email_row(
                from_email=parsed['from'],
                subject=parsed['subject'],
                date=parsed['date'],
                content=parsed['body'][:1000]  # Limit content length for sheet
            )
            
            if not success:
                logger.error(f"Failed to append message {message_id} to sheet")
                # Don't mark as read or update state - will retry next run
                continue
            
            # Mark as read (only after successful append - idempotency)
            gmail.mark_as_read(message_id)
            
            # Update state
            state.mark_processed(message_id, parsed['date'])
            
            # Save state after each email (crash-safe)
            # Trade-off: More I/O vs. better crash recovery
            state.save_state()
            
            processed_count += 1
        
        logger.info("=" * 60)
        logger.info(f"Processing complete!")
        logger.info(f"  Processed: {processed_count} emails")
        logger.info(f"  Skipped: {skipped_count} emails")
        logger.info("=" * 60)
        
        return 0
    
    except FileNotFoundError as e:
        logger.error(f"Configuration error: {e}")
        return 1
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        return 1


if __name__ == '__main__':
    sys.exit(main())
