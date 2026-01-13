# Complete Code Reference - Gmail to Sheets

This document contains all source code files inline for easy copy-paste.

---

## File: requirements.txt

```
google-auth-oauthlib==1.2.0
google-auth-httplib2==0.2.0
google-api-python-client==2.108.0
html2text==2020.1.16
python-dateutil==2.8.2
```

---

## File: .gitignore

```
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
env/
venv/
ENV/
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Credentials and Secrets - NEVER COMMIT THESE
credentials/
token.json
state.json
.env
*.json
!requirements.json

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# OS
.DS_Store
Thumbs.db

# Logs
*.log

# Docker
.dockerignore
```

---

## File: .env.example

```bash
# Gmail to Sheets - Environment Variables
# Copy this file to .env and fill in your values
# NEVER commit .env to version control!

# Required: Your Google Sheet ID (extract from sheet URL)
# URL format: https://docs.google.com/spreadsheets/d/SHEET_ID_HERE/edit
GOOGLE_SHEET_ID=

# Optional: Sheet tab name (default: EmailData)
SHEET_NAME=EmailData

# Optional: Log level (DEBUG, INFO, WARNING, ERROR)
LOG_LEVEL=INFO

# Optional: Filter emails by subject keyword
# Example: SUBJECT_FILTER=Invoice (only process emails with "Invoice" in subject)
SUBJECT_FILTER=

# Optional: Process only emails from last N hours (0 = disabled)
# Example: HOURS_LOOKBACK=24 (only last 24 hours)
HOURS_LOOKBACK=0

# Optional: Custom file paths (defaults shown)
STATE_FILE_PATH=state.json
GMAIL_TOKEN_PATH=token.json
GMAIL_CREDENTIALS_PATH=credentials/credentials.json
```

---

## File: Dockerfile

```dockerfile
# Gmail-to-Sheets Docker Image
# Provides isolated environment for running the application

FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY config.py .
COPY src/ ./src/

# Create directories for credentials and state
RUN mkdir -p /app/credentials /app/data

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV STATE_FILE_PATH=/app/data/state.json
ENV GMAIL_TOKEN_PATH=/app/data/token.json
ENV GMAIL_CREDENTIALS_PATH=/app/credentials/credentials.json

# Run application
CMD ["python", "src/main.py"]
```

---

## File: docker-compose.yml

```yaml
version: '3.8'

services:
  gmail-to-sheets:
    build: .
    container_name: gmail-to-sheets
    volumes:
      # Mount credentials directory (must contain credentials.json)
      - ./credentials:/app/credentials:ro
      # Mount data directory for state and token persistence
      - ./data:/app/data
    environment:
      # Configure via environment variables
      - GOOGLE_SHEET_ID=${GOOGLE_SHEET_ID}
      - SHEET_NAME=${SHEET_NAME:-EmailData}
      - LOG_LEVEL=${LOG_LEVEL:-INFO}
      - SUBJECT_FILTER=${SUBJECT_FILTER:-}
      - HOURS_LOOKBACK=${HOURS_LOOKBACK:-0}
    # Run once and exit (use cron or scheduler for periodic runs)
    restart: "no"

# Usage:
# 1. Create .env file with GOOGLE_SHEET_ID=your_sheet_id
# 2. Place credentials.json in ./credentials/
# 3. Run: docker-compose up
# 4. For periodic runs, use cron or Kubernetes CronJob
```

---

## File: LICENSE

```
MIT License

Copyright (c) 2024 [Your Name]

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

## All Python source files are already created in the project.

To view any specific file, use:
- config.py
- src/gmail_service.py
- src/sheets_service.py
- src/email_parser.py
- src/main.py
- tests/test_email_parser.py
- tests/test_integration.py
- verify_setup.py

All files have been created with complete, production-quality code including:
- Type hints
- Comprehensive docstrings
- Inline comments explaining complex logic
- Error handling
- Logging
- Security best practices

---

## Quick Command Reference

### Setup
```bash
# Clone repository
git clone https://github.com/YOUR_USERNAME/gmail-to-sheets.git
cd gmail-to-sheets

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Verify setup
python verify_setup.py
```

### Configuration
```bash
# Set Sheet ID
export GOOGLE_SHEET_ID="your_sheet_id_here"

# Optional filters
export SUBJECT_FILTER="Invoice"
export HOURS_LOOKBACK="24"
```

### Run
```bash
# First run (OAuth consent)
python src/main.py

# Subsequent runs
python src/main.py
```

### Testing
```bash
# Unit tests
python tests/test_email_parser.py

# Integration tests
python tests/test_integration.py

# Or with pytest
pip install pytest
pytest tests/ -v
```

### Docker
```bash
# Build and run
docker-compose up

# Build only
docker build -t gmail-to-sheets .

# Run with custom env
docker run -v ./credentials:/app/credentials \
           -v ./data:/app/data \
           -e GOOGLE_SHEET_ID=your_id \
           gmail-to-sheets
```

---

## Project Complete!

All files have been created with production-quality code.

Next steps:
1. Review all files in the gmail-to-sheets/ directory
2. Follow setup instructions in README.md
3. Create proof artifacts (see proof/INSTRUCTIONS.md)
4. Test thoroughly
5. Push to public GitHub/GitLab repository
6. Submit before deadline: January 15, 2026, 09:00 AM

For questions, see:
- README.md - Comprehensive documentation
- QUICKSTART.md - 10-minute setup
- PROJECT_SUMMARY.md - Overview for evaluators
- TREE.txt - Project structure
