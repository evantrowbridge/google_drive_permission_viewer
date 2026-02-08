import os
import logging

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from config import SCOPES, CREDENTIALS_FILE, TOKEN_FILE

logger = logging.getLogger(__name__)


def get_credentials():
    """Return valid Credentials, or None if interactive login is needed."""
    creds = None
    if os.path.exists(TOKEN_FILE):
        try:
            creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
        except Exception:
            logger.warning("Failed to load token file, will require re-authentication")
            return None

    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            _save_token(creds)
        except Exception:
            logger.warning("Token refresh failed, will require re-authentication")
            return None

    if creds and creds.valid:
        return creds
    return None


def run_auth_flow():
    """Run interactive OAuth and return Credentials."""
    if not os.path.exists(CREDENTIALS_FILE):
        raise FileNotFoundError(
            f"Missing {CREDENTIALS_FILE}. Download your OAuth client credentials "
            "from Google Cloud Console and place them in the project root."
        )
    flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
    creds = flow.run_local_server(port=0)
    _save_token(creds)
    logger.info("OAuth authentication completed successfully")
    return creds


def _save_token(creds):
    """Persist credentials to token.json."""
    with open(TOKEN_FILE, "w") as f:
        f.write(creds.to_json())


def build_drive_service(creds):
    """Create and return a Google Drive API v3 service object."""
    return build("drive", "v3", credentials=creds)
