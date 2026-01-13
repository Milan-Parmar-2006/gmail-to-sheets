"""
Unit tests for email parser module.

Run with: python -m pytest tests/test_email_parser.py
Or: python tests/test_email_parser.py
"""

import sys
import os
import unittest
from datetime import datetime, timezone

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.email_parser import EmailParser


class TestEmailParser(unittest.TestCase):
    """Test cases for EmailParser class."""
    
    def setUp(self):
        """Initialize parser for each test."""
        self.parser = EmailParser()
    
    def test_parse_simple_message(self):
        """Test parsing simple plain text message."""
        message = {
            'id': 'test_msg_001',
            'internalDate': '1704110400000',  # 2024-01-01 12:00:00 UTC
            'payload': {
                'headers': [
                    {'name': 'From', 'value': 'sender@example.com'},
                    {'name': 'Subject', 'value': 'Test Subject'},
                    {'name': 'Date', 'value': 'Mon, 1 Jan 2024 12:00:00 +0000'}
                ],
                'body': {
                    'data': 'VGhpcyBpcyBhIHRlc3QgbWVzc2FnZQ=='  # "This is a test message"
                }
            }
        }
        
        result = self.parser.parse_message(message)
        
        self.assertIsNotNone(result)
        self.assertEqual(result['message_id'], 'test_msg_001')
        self.assertEqual(result['from'], 'sender@example.com')
        self.assertEqual(result['subject'], 'Test Subject')
        self.assertEqual(result['body'], 'This is a test message')
        self.assertTrue(result['date'].startswith('2024-01-01'))
    
    def test_parse_multipart_message(self):
        """Test parsing multipart message with plain text and HTML."""
        message = {
            'id': 'test_msg_002',
            'internalDate': '1704110400000',
            'payload': {
                'headers': [
                    {'name': 'From', 'value': 'sender@example.com'},
                    {'name': 'Subject', 'value': 'Multipart Test'}
                ],
                'parts': [
                    {
                        'mimeType': 'text/plain',
                        'body': {
                            'data': 'UGxhaW4gdGV4dCBib2R5'  # "Plain text body"
                        }
                    },
                    {
                        'mimeType': 'text/html',
                        'body': {
                            'data': 'PGh0bWw-PGJvZHk-SFRNTCBib2R5PC9ib2R5PjwvaHRtbD4='
                        }
                    }
                ]
            }
        }
        
        result = self.parser.parse_message(message)
        
        self.assertIsNotNone(result)
        self.assertEqual(result['body'], 'Plain text body')
    
    def test_parse_html_only_message(self):
        """Test parsing HTML-only message (should convert to plain text)."""
        message = {
            'id': 'test_msg_003',
            'internalDate': '1704110400000',
            'payload': {
                'headers': [
                    {'name': 'From', 'value': 'sender@example.com'},
                    {'name': 'Subject', 'value': 'HTML Test'}
                ],
                'parts': [
                    {
                        'mimeType': 'text/html',
                        'body': {
                            # "<html><body><p>HTML content</p></body></html>"
                            'data': 'PGh0bWw-PGJvZHk-PHA-SFRNTCBjb250ZW50PC9wPjwvYm9keT48L2h0bWw-'
                        }
                    }
                ]
            }
        }
        
        result = self.parser.parse_message(message)
        
        self.assertIsNotNone(result)
        # HTML should be converted to plain text
        self.assertIn('HTML content', result['body'])
        self.assertNotIn('<html>', result['body'])
    
    def test_parse_no_subject(self):
        """Test parsing message without subject."""
        message = {
            'id': 'test_msg_004',
            'internalDate': '1704110400000',
            'payload': {
                'headers': [
                    {'name': 'From', 'value': 'sender@example.com'}
                ],
                'body': {
                    'data': 'Qm9keQ=='  # "Body"
                }
            }
        }
        
        result = self.parser.parse_message(message)
        
        self.assertIsNotNone(result)
        self.assertEqual(result['subject'], '(No Subject)')
    
    def test_date_parsing(self):
        """Test ISO 8601 date formatting."""
        # Test with specific timestamp
        internal_date_ms = 1704110400000  # 2024-01-01 12:00:00 UTC
        date_iso = self.parser._parse_date(internal_date_ms)
        
        # Should be ISO 8601 format with timezone
        self.assertIn('2024-01-01', date_iso)
        self.assertIn('T', date_iso)
        self.assertTrue(date_iso.endswith('+00:00') or date_iso.endswith('Z'))


def create_mock_gmail_messages():
    """
    Create mock Gmail messages for integration testing.
    
    Returns list of message dictionaries that simulate Gmail API responses.
    """
    return [
        {
            'id': 'mock_001',
            'internalDate': '1704110400000',
            'payload': {
                'headers': [
                    {'name': 'From', 'value': 'alice@example.com'},
                    {'name': 'Subject', 'value': 'Invoice #12345'},
                    {'name': 'Date', 'value': 'Mon, 1 Jan 2024 12:00:00 +0000'}
                ],
                'body': {
                    'data': 'UGxlYXNlIGZpbmQgYXR0YWNoZWQgaW52b2ljZSBmb3IgJDEwMC4='
                }
            }
        },
        {
            'id': 'mock_002',
            'internalDate': '1704196800000',
            'payload': {
                'headers': [
                    {'name': 'From', 'value': 'bob@example.com'},
                    {'name': 'Subject', 'value': 'Meeting Reminder'},
                ],
                'parts': [
                    {
                        'mimeType': 'text/plain',
                        'body': {
                            'data': 'TWVldGluZyB0b21vcnJvdyBhdCAyIFBN'
                        }
                    }
                ]
            }
        },
        {
            'id': 'mock_003',
            'internalDate': '1704283200000',
            'payload': {
                'headers': [
                    {'name': 'From', 'value': 'charlie@example.com'},
                    {'name': 'Subject', 'value': 'Project Update'},
                ],
                'parts': [
                    {
                        'mimeType': 'text/html',
                        'body': {
                            'data': 'PGh0bWw-PGJvZHk-PHA-UHJvamVjdCBpcyBvbiB0cmFjazwvcD48L2JvZHk-PC9odG1sPg=='
                        }
                    }
                ]
            }
        }
    ]


if __name__ == '__main__':
    # Run tests
    unittest.main(verbosity=2)
