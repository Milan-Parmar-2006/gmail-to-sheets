#!/usr/bin/env python3
"""
Setup Verification Script

Checks that all required files and configurations are in place
before running the main application.

Run: python verify_setup.py
"""

import os
import sys
import json

def check_file(path, description, required=True):
    """Check if file exists."""
    exists = os.path.exists(path)
    status = "✓" if exists else ("✗" if required else "○")
    req_text = "REQUIRED" if required else "optional"
    print(f"{status} {description} ({req_text})")
    if required and not exists:
        print(f"   Missing: {path}")
    return exists

def check_json_file(path, description):
    """Check if file exists and is valid JSON."""
    if not os.path.exists(path):
        print(f"✗ {description} (REQUIRED)")
        print(f"   Missing: {path}")
        return False
    
    try:
        with open(path, 'r') as f:
            json.load(f)
        print(f"✓ {description} (valid JSON)")
        return True
    except json.JSONDecodeError:
        print(f"✗ {description} (INVALID JSON)")
        print(f"   File exists but contains invalid JSON: {path}")
        return False

def check_env_var(var_name, description, required=True):
    """Check if environment variable is set."""
    value = os.getenv(var_name)
    exists = value is not None and value != ""
    status = "✓" if exists else ("✗" if required else "○")
    req_text = "REQUIRED" if required else "optional"
    print(f"{status} {description} ({req_text})")
    if required and not exists:
        print(f"   Set with: export {var_name}=your_value")
    return exists

def main():
    """Run all verification checks."""
    print("=" * 60)
    print("Gmail-to-Sheets Setup Verification")
    print("=" * 60)
    print()
    
    all_good = True
    
    # Check Python version
    print("Python Version:")
    version = sys.version_info
    if version.major >= 3 and version.minor >= 8:
        print(f"✓ Python {version.major}.{version.minor}.{version.micro} (>= 3.8 required)")
    else:
        print(f"✗ Python {version.major}.{version.minor}.{version.micro} (>= 3.8 required)")
        all_good = False
    print()
    
    # Check required files
    print("Required Files:")
    all_good &= check_file("config.py", "Configuration file")
    all_good &= check_file("requirements.txt", "Dependencies file")
    all_good &= check_file("src/gmail_service.py", "Gmail service module")
    all_good &= check_file("src/sheets_service.py", "Sheets service module")
    all_good &= check_file("src/email_parser.py", "Email parser module")
    all_good &= check_file("src/main.py", "Main application")
    print()
    
    # Check credentials
    print("Credentials:")
    creds_exist = check_json_file("credentials/credentials.json", "OAuth credentials")
    all_good &= creds_exist
    
    if creds_exist:
        print("   ⚠️  Remember: NEVER commit credentials.json to version control!")
    else:
        print("   → Download from: https://console.cloud.google.com/")
        print("   → Place in: credentials/credentials.json")
    print()
    
    # Check token (optional - created on first run)
    print("OAuth Token:")
    check_file("token.json", "OAuth token (created on first run)", required=False)
    print("   → Will be created automatically on first run")
    print()
    
    # Check environment variables
    print("Environment Variables:")
    sheet_id_set = check_env_var("GOOGLE_SHEET_ID", "Google Sheet ID")
    all_good &= sheet_id_set
    
    if not sheet_id_set:
        # Check if set in config.py
        try:
            import config
            if config.SHEET_ID:
                print("   ✓ Found in config.py instead")
                all_good = True
            else:
                print("   → Set with: export GOOGLE_SHEET_ID=your_sheet_id")
                print("   → Or edit config.py and set SHEET_ID")
        except:
            pass
    
    check_env_var("SHEET_NAME", "Sheet tab name", required=False)
    check_env_var("LOG_LEVEL", "Log level", required=False)
    check_env_var("SUBJECT_FILTER", "Subject filter", required=False)
    check_env_var("HOURS_LOOKBACK", "Hours lookback", required=False)
    print()
    
    # Check dependencies
    print("Python Dependencies:")
    try:
        import google.auth
        print("✓ google-auth installed")
    except ImportError:
        print("✗ google-auth NOT installed")
        all_good = False
    
    try:
        import googleapiclient
        print("✓ google-api-python-client installed")
    except ImportError:
        print("✗ google-api-python-client NOT installed")
        all_good = False
    
    try:
        import html2text
        print("✓ html2text installed")
    except ImportError:
        print("✗ html2text NOT installed")
        all_good = False
    
    if not all_good:
        print("   → Install with: pip install -r requirements.txt")
    print()
    
    # Check .gitignore
    print("Security:")
    if check_file(".gitignore", ".gitignore file"):
        with open(".gitignore", 'r') as f:
            gitignore = f.read()
        
        checks = [
            ("credentials/", "credentials directory"),
            ("token.json", "OAuth token"),
            ("state.json", "state file"),
            (".env", "environment variables")
        ]
        
        for pattern, desc in checks:
            if pattern in gitignore:
                print(f"   ✓ {desc} excluded from git")
            else:
                print(f"   ⚠️  {desc} NOT excluded from git")
    print()
    
    # Final summary
    print("=" * 60)
    if all_good:
        print("✅ Setup verification PASSED")
        print()
        print("Next steps:")
        print("1. Ensure you have 5+ unread emails in Gmail")
        print("2. Run: python src/main.py")
        print("3. Complete OAuth consent in browser")
        print("4. Check your Google Sheet for results")
    else:
        print("❌ Setup verification FAILED")
        print()
        print("Please fix the issues above before running the application.")
        print("See README.md for detailed setup instructions.")
    print("=" * 60)
    
    return 0 if all_good else 1

if __name__ == '__main__':
    sys.exit(main())
