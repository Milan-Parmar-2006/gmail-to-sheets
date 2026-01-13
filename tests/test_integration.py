"""
Integration test script for Gmail-to-Sheets pipeline.

This script simulates the full pipeline using mock Gmail messages,
demonstrating duplicate prevention and state persistence.

Run with: python tests/test_integration.py
"""

import sys
import os
import json
import tempfile
import shutil

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.email_parser import EmailParser
from src.main import StateManager
from tests.test_email_parser import create_mock_gmail_messages


def test_state_persistence():
    """Test state manager save/load cycle."""
    print("\n" + "=" * 60)
    print("TEST: State Persistence")
    print("=" * 60)
    
    # Create temp state file
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
        temp_state_file = f.name
    
    try:
        # Initialize state manager
        state = StateManager(temp_state_file)
        
        # Mark some messages as processed
        state.mark_processed('msg_001', '2024-01-01T12:00:00+00:00')
        state.mark_processed('msg_002', '2024-01-01T13:00:00+00:00')
        state.mark_processed('msg_003', '2024-01-01T14:00:00+00:00')
        
        # Save state
        assert state.save_state(), "State save failed"
        print("✓ State saved successfully")
        
        # Verify file exists and is valid JSON
        assert os.path.exists(temp_state_file), "State file not created"
        with open(temp_state_file, 'r') as f:
            saved_state = json.load(f)
        print(f"✓ State file is valid JSON: {saved_state}")
        
        # Load state in new instance
        state2 = StateManager(temp_state_file)
        
        # Verify loaded state matches
        assert state2.is_processed('msg_001'), "Message 001 not in loaded state"
        assert state2.is_processed('msg_002'), "Message 002 not in loaded state"
        assert state2.is_processed('msg_003'), "Message 003 not in loaded state"
        assert not state2.is_processed('msg_004'), "Message 004 should not be processed"
        print("✓ State loaded correctly")
        
        # Verify last timestamp
        assert state2.get_last_timestamp() == '2024-01-01T14:00:00+00:00'
        print(f"✓ Last timestamp: {state2.get_last_timestamp()}")
        
        print("\n✅ State persistence test PASSED\n")
        
    finally:
        # Cleanup
        if os.path.exists(temp_state_file):
            os.remove(temp_state_file)


def test_duplicate_prevention():
    """Test duplicate message detection."""
    print("\n" + "=" * 60)
    print("TEST: Duplicate Prevention")
    print("=" * 60)
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
        temp_state_file = f.name
    
    try:
        state = StateManager(temp_state_file)
        
        # Process message first time
        msg_id = 'test_duplicate_001'
        assert not state.is_processed(msg_id), "Message should not be processed initially"
        print(f"✓ Message {msg_id} not yet processed")
        
        # Mark as processed
        state.mark_processed(msg_id, '2024-01-01T12:00:00+00:00')
        assert state.is_processed(msg_id), "Message should be marked as processed"
        print(f"✓ Message {msg_id} marked as processed")
        
        # Save and reload
        state.save_state()
        state2 = StateManager(temp_state_file)
        
        # Verify duplicate detection after reload
        assert state2.is_processed(msg_id), "Duplicate not detected after reload"
        print(f"✓ Duplicate detected after state reload")
        
        print("\n✅ Duplicate prevention test PASSED\n")
        
    finally:
        if os.path.exists(temp_state_file):
            os.remove(temp_state_file)


def test_email_parsing_pipeline():
    """Test full email parsing pipeline with mock data."""
    print("\n" + "=" * 60)
    print("TEST: Email Parsing Pipeline")
    print("=" * 60)
    
    parser = EmailParser()
    mock_messages = create_mock_gmail_messages()
    
    print(f"Processing {len(mock_messages)} mock messages...\n")
    
    for i, message in enumerate(mock_messages, 1):
        parsed = parser.parse_message(message)
        
        assert parsed is not None, f"Failed to parse message {i}"
        assert 'message_id' in parsed
        assert 'from' in parsed
        assert 'subject' in parsed
        assert 'date' in parsed
        assert 'body' in parsed
        
        print(f"Message {i}:")
        print(f"  ID: {parsed['message_id']}")
        print(f"  From: {parsed['from']}")
        print(f"  Subject: {parsed['subject']}")
        print(f"  Date: {parsed['date']}")
        print(f"  Body: {parsed['body'][:50]}...")
        print()
    
    print("✅ Email parsing pipeline test PASSED\n")


def test_atomic_state_write():
    """Test atomic state write (crash safety)."""
    print("\n" + "=" * 60)
    print("TEST: Atomic State Write")
    print("=" * 60)
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
        temp_state_file = f.name
    
    try:
        state = StateManager(temp_state_file)
        
        # Write initial state
        state.mark_processed('msg_001', '2024-01-01T12:00:00+00:00')
        state.save_state()
        
        # Verify file is valid
        with open(temp_state_file, 'r') as f:
            initial_state = json.load(f)
        print(f"✓ Initial state written: {initial_state}")
        
        # Simulate multiple rapid writes (stress test)
        for i in range(10):
            state.mark_processed(f'msg_{i:03d}', f'2024-01-01T{i:02d}:00:00+00:00')
            state.save_state()
        
        # Verify final state is valid
        with open(temp_state_file, 'r') as f:
            final_state = json.load(f)
        
        assert len(final_state['processed_message_ids']) >= 10
        print(f"✓ Final state after 10 writes: {len(final_state['processed_message_ids'])} messages")
        
        print("\n✅ Atomic state write test PASSED\n")
        
    finally:
        if os.path.exists(temp_state_file):
            os.remove(temp_state_file)


def test_idempotency_scenario():
    """
    Test idempotency: Running pipeline twice should not duplicate data.
    
    Simulates:
    1. First run: Process 3 emails
    2. Second run: Same 3 emails (should be skipped)
    3. Third run: 2 new emails + 3 old (should process only 2)
    """
    print("\n" + "=" * 60)
    print("TEST: Idempotency (Multiple Runs)")
    print("=" * 60)
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
        temp_state_file = f.name
    
    try:
        parser = EmailParser()
        mock_messages = create_mock_gmail_messages()
        
        # Run 1: Process all messages
        print("\n--- Run 1: Initial processing ---")
        state1 = StateManager(temp_state_file)
        processed_run1 = []
        
        for message in mock_messages:
            msg_id = message['id']
            if not state1.is_processed(msg_id):
                parsed = parser.parse_message(message)
                if parsed:
                    processed_run1.append(msg_id)
                    state1.mark_processed(msg_id, parsed['date'])
                    print(f"  Processed: {msg_id}")
        
        state1.save_state()
        print(f"Run 1 processed: {len(processed_run1)} messages")
        
        # Run 2: Same messages (should skip all)
        print("\n--- Run 2: Re-run with same messages ---")
        state2 = StateManager(temp_state_file)
        processed_run2 = []
        
        for message in mock_messages:
            msg_id = message['id']
            if not state2.is_processed(msg_id):
                parsed = parser.parse_message(message)
                if parsed:
                    processed_run2.append(msg_id)
                    state2.mark_processed(msg_id, parsed['date'])
                    print(f"  Processed: {msg_id}")
            else:
                print(f"  Skipped (duplicate): {msg_id}")
        
        state2.save_state()
        print(f"Run 2 processed: {len(processed_run2)} messages (should be 0)")
        assert len(processed_run2) == 0, "Run 2 should not process any messages"
        
        # Run 3: Add new messages
        print("\n--- Run 3: New messages added ---")
        new_messages = [
            {
                'id': 'mock_004',
                'internalDate': '1704369600000',
                'payload': {
                    'headers': [
                        {'name': 'From', 'value': 'dave@example.com'},
                        {'name': 'Subject', 'value': 'New Email 1'},
                    ],
                    'body': {'data': 'TmV3IGVtYWlsIGNvbnRlbnQ='}
                }
            },
            {
                'id': 'mock_005',
                'internalDate': '1704456000000',
                'payload': {
                    'headers': [
                        {'name': 'From', 'value': 'eve@example.com'},
                        {'name': 'Subject', 'value': 'New Email 2'},
                    ],
                    'body': {'data': 'QW5vdGhlciBuZXcgZW1haWw='}
                }
            }
        ]
        
        all_messages = mock_messages + new_messages
        state3 = StateManager(temp_state_file)
        processed_run3 = []
        
        for message in all_messages:
            msg_id = message['id']
            if not state3.is_processed(msg_id):
                parsed = parser.parse_message(message)
                if parsed:
                    processed_run3.append(msg_id)
                    state3.mark_processed(msg_id, parsed['date'])
                    print(f"  Processed: {msg_id}")
            else:
                print(f"  Skipped (duplicate): {msg_id}")
        
        state3.save_state()
        print(f"Run 3 processed: {len(processed_run3)} messages (should be 2)")
        assert len(processed_run3) == 2, "Run 3 should process only 2 new messages"
        
        print("\n✅ Idempotency test PASSED\n")
        
    finally:
        if os.path.exists(temp_state_file):
            os.remove(temp_state_file)


def main():
    """Run all integration tests."""
    print("\n" + "=" * 60)
    print("GMAIL-TO-SHEETS INTEGRATION TESTS")
    print("=" * 60)
    
    try:
        test_email_parsing_pipeline()
        test_state_persistence()
        test_duplicate_prevention()
        test_atomic_state_write()
        test_idempotency_scenario()
        
        print("\n" + "=" * 60)
        print("✅ ALL TESTS PASSED")
        print("=" * 60 + "\n")
        return 0
        
    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}\n")
        return 1
    except Exception as e:
        print(f"\n❌ UNEXPECTED ERROR: {e}\n")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
