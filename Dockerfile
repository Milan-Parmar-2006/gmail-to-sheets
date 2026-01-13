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
