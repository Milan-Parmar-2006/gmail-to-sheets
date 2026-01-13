"""
Email Parser Module

Robust parsing of Gmail API message objects to extract:
- Sender email (From header)
- Subject
- Received timestamp (ISO 8601 format)
- Plain text body (with HTML-to-text conversion)
"""

import base64
import logging
from typing import Dict, Any, Optional
from datetime import datetime, timezone
import html2text

import config

logger = logging.getLogger(__name__)


class EmailParser:
    """
    Parser for Gmail API message objects.
    
    Handles:
    - Header extraction (From, Subject, Date)
    - Body extraction (plain text and HTML)
    - HTML to plain text conversion
    - Character encoding
    """
    
    def __init__(self):
        """Initialize HTML to text converter."""
        self.html_converter = html2text.HTML2Text()
        self.html_converter.ignore_links = False
        self.html_converter.ignore_images = True
        self.html_converter.ignore_emphasis = False
        self.html_converter.body_width = 0  # No line wrapping
    
    def parse_message(self, message: Dict[str, Any]) -> Optional[Dict[str, str]]:
        """
        Parse Gmail API message into structured email data.
        
        Args:
            message: Gmail API message object (format='full')
        
        Returns:
            Dictionary with keys: message_id, from, subject, date, body
            Returns None if parsing fails or subject filter doesn't match
        
        Message structure (Gmail API):
        {
            'id': 'message_id',
            'threadId': 'thread_id',
            'labelIds': ['INBOX', 'UNREAD'],
            'payload': {
                'headers': [
                    {'name': 'From', 'value': 'sender@example.com'},
                    {'name': 'Subject', 'value': 'Email subject'},
                    {'name': 'Date', 'value': 'Mon, 1 Jan 2024 12:00:00 +0000'}
                ],
                'body': {'data': 'base64_encoded_body'},
                'parts': [...]  # For multipart messages
            },
            'internalDate': '1704110400000'  # Unix timestamp in milliseconds
        }
        """
        try:
            message_id = message['id']
            payload = message['payload']
            headers = payload.get('headers', [])
            
            # Extract headers
            from_email = self._get_header(headers, 'From')
            subject = self._get_header(headers, 'Subject') or '(No Subject)'
            
            # Apply subject filter (bonus feature)
            if config.SUBJECT_FILTER and config.SUBJECT_FILTER not in subject:
                logger.debug(f"Message {message_id} filtered out by subject: {subject}")
                return None
            
            # Parse date from internalDate (more reliable than Date header)
            # internalDate is Unix timestamp in milliseconds
            internal_date_ms = int(message.get('internalDate', 0))
            date_iso = self._parse_date(internal_date_ms)
            
            # Extract body (handles both simple and multipart messages)
            body = self._extract_body(payload)
            
            return {
                'message_id': message_id,
                'from': from_email,
                'subject': subject,
                'date': date_iso,
                'body': body
            }
        
        except Exception as e:
            logger.error(f"Failed to parse message: {e}", exc_info=True)
            return None
    
    def _get_header(self, headers: list, name: str) -> str:
        """Extract header value by name (case-insensitive)."""
        for header in headers:
            if header['name'].lower() == name.lower():
                return header['value']
        return ''
    
    def _parse_date(self, internal_date_ms: int) -> str:
        """
        Convert Gmail internalDate to ISO 8601 format.
        
        Args:
            internal_date_ms: Unix timestamp in milliseconds
        
        Returns:
            ISO 8601 timestamp string (e.g., "2024-01-01T12:00:00+00:00")
        """
        if not internal_date_ms:
            return datetime.now(timezone.utc).isoformat()
        
        # Convert milliseconds to seconds
        timestamp_sec = internal_date_ms / 1000.0
        dt = datetime.fromtimestamp(timestamp_sec, tz=timezone.utc)
        
        # Return ISO 8601 format with timezone
        return dt.isoformat()
    
    def _extract_body(self, payload: Dict[str, Any]) -> str:
        """
        Extract email body from payload.
        
        Handles:
        - Simple messages (body in payload.body.data)
        - Multipart messages (body in payload.parts)
        - HTML-only messages (convert to plain text)
        - Mixed HTML and plain text (prefer plain text)
        
        Args:
            payload: Gmail API message payload
        
        Returns:
            Plain text email body
        """
        # Check for simple message body
        if 'body' in payload and 'data' in payload['body']:
            body_data = payload['body']['data']
            return self._decode_body(body_data)
        
        # Handle multipart message
        if 'parts' in payload:
            return self._extract_from_parts(payload['parts'])
        
        return '(No content)'
    
    def _extract_from_parts(self, parts: list) -> str:
        """
        Extract body from multipart message parts.
        
        Strategy:
        1. Look for text/plain part first (preferred)
        2. If not found, look for text/html and convert
        3. Recursively search nested parts
        """
        plain_text = None
        html_text = None
        
        for part in parts:
            mime_type = part.get('mimeType', '')
            
            # Found plain text - use it
            if mime_type == 'text/plain':
                if 'body' in part and 'data' in part['body']:
                    return self._decode_body(part['body']['data'])
            
            # Found HTML - save as fallback
            elif mime_type == 'text/html':
                if 'body' in part and 'data' in part['body']:
                    html_text = self._decode_body(part['body']['data'])
            
            # Nested multipart - recurse
            elif mime_type.startswith('multipart/'):
                if 'parts' in part:
                    nested_body = self._extract_from_parts(part['parts'])
                    if nested_body and nested_body != '(No content)':
                        return nested_body
        
        # If only HTML found, convert to plain text
        if html_text:
            return self._html_to_text(html_text)
        
        return '(No content)'
    
    def _decode_body(self, data: str) -> str:
        """
        Decode base64url-encoded body data.
        
        Gmail API uses base64url encoding (RFC 4648):
        - Replace '-' with '+'
        - Replace '_' with '/'
        - Add padding if needed
        """
        try:
            # Gmail uses base64url encoding without padding
            # Python's base64.urlsafe_b64decode handles this
            decoded_bytes = base64.urlsafe_b64decode(data)
            
            # Try UTF-8 first, fall back to latin-1
            try:
                return decoded_bytes.decode('utf-8')
            except UnicodeDecodeError:
                return decoded_bytes.decode('latin-1', errors='replace')
        
        except Exception as e:
            logger.error(f"Failed to decode body: {e}")
            return '(Decoding error)'
    
    def _html_to_text(self, html: str) -> str:
        """
        Convert HTML to plain text using html2text library.
        
        Preserves:
        - Links (as markdown)
        - Basic formatting
        - Line breaks
        
        Removes:
        - HTML tags
        - Inline styles
        - Scripts
        """
        try:
            return self.html_converter.handle(html).strip()
        except Exception as e:
            logger.error(f"HTML conversion failed: {e}")
            # Fallback: strip HTML tags manually
            import re
            return re.sub(r'<[^>]+>', '', html).strip()
