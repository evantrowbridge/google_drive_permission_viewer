# Google Drive Permission Viewer

A web-based tool that scans your Google Drive folders and displays their sharing settings, who has access, and what permissions they have. Export results to CSV.

## Prerequisites

- Python 3.10 or higher
- A Google Cloud project with the Google Drive API enabled

## Google Cloud Setup

### 1. Create a Google Cloud Project
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click **Select a project** > **New Project**
3. Name it (e.g., "Drive Permission Viewer") and click **Create**

### 2. Enable the Google Drive API
1. Go to **APIs & Services > Library**
2. Search for "Google Drive API"
3. Click on it and click **Enable**

### 3. Configure the OAuth Consent Screen
1. Go to **APIs & Services > OAuth consent screen**
2. Select **External** user type (or **Internal** if using Google Workspace)
3. Fill in the required fields (app name, support email, developer email)
4. On the **Scopes** page, add: `https://www.googleapis.com/auth/drive.metadata.readonly`
5. On the **Test users** page, add your Google email address
6. Click **Save and Continue**

### 4. Create OAuth Credentials
1. Go to **APIs & Services > Credentials**
2. Click **+ Create Credentials > OAuth client ID**
3. Application type: **Desktop app**
4. Click **Create**, then **Download JSON**
5. Rename the file to `credentials.json` and place it in this project's root directory

## Installation

```bash
# Create a virtual environment
python -m venv venv

# Activate it (Windows)
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Usage

```bash
python app.py
```

Then open http://localhost:5000 in your browser.

1. Click **Connect to Google Drive** and complete the OAuth consent
2. Choose to scan all folders or enter a specific folder ID
3. View results in the dashboard table
4. Click **Download CSV** to export

## Finding a Folder ID

Open a folder in Google Drive. The folder ID is the last part of the URL:
```
https://drive.google.com/drive/folders/FOLDER_ID_HERE
```

## Notes

- This tool only requests **read-only metadata** access. It cannot read, modify, or delete your files.
- The OAuth consent screen will show an "unverified app" warning since the app is in testing mode. Click **Continue** to proceed.
- Only accounts added as **test users** in the consent screen can authenticate while in testing mode.
- `credentials.json` and `token.json` contain sensitive data and are excluded from git via `.gitignore`.
