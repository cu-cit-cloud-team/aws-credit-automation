# AWS Credit Automation

Collects credit information across all AWS accounts from your AWS Identity Center (SSO) portal using browser automation.

## Prerequisites

- Python 3.10+
- Google Chrome

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows

pip install playwright
playwright install chromium
```

## Configuration

The script uses the `AWSAdministratorAccess` permission set by default. If your accounts use a different permission set, update the reference in `collect_credits.py` (search for `AWSAdministratorAccess`).

## Usage

### 1. Launch Chrome with remote debugging

**Linux:**
```bash
google-chrome --remote-debugging-port=9222 --user-data-dir=/tmp/chrome-debug-profile
```

**macOS:**
```bash
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome --remote-debugging-port=9222 --user-data-dir=/tmp/chrome-debug-profile
```

**Windows (PowerShell):**
```powershell
& "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir=$env:TEMP\chrome-debug-profile
```

### 2. Log into AWS Identity Center

In the Chrome window that opens, navigate to your AWS Identity Center portal (e.g. `https://d-xxxxxxxxxx.awsapps.com/start`) and log in.

### 3. Run the script

```bash
source .venv/bin/activate
python collect_credits.py
```

## Output

- A formatted report is printed to the terminal
- A `credits_report.json` file is saved with structured results per account, including status (`ok`, or an error reason) and any credits found
