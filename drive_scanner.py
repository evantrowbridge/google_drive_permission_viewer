import logging
import time
from collections import deque
from dataclasses import dataclass, field
from typing import List, Optional

from googleapiclient.errors import HttpError

logger = logging.getLogger(__name__)


@dataclass
class PermissionInfo:
    permission_type: str  # "user", "group", "domain", "anyone"
    role: str  # "owner", "organizer", "fileOrganizer", "writer", "commenter", "reader"
    email_address: Optional[str] = None
    display_name: Optional[str] = None
    domain: Optional[str] = None
    deleted: bool = False
    expiration_time: Optional[str] = None


@dataclass
class FolderPermissionResult:
    folder_id: str
    folder_name: str
    folder_path: str
    sharing_summary: str
    permissions: List[PermissionInfo] = field(default_factory=list)
    error: Optional[str] = None


def scan_folders(service, root_folder_id="root"):
    """Scan folders using BFS and return a list of FolderPermissionResult."""
    results = []
    queue = deque()

    # Resolve root folder name
    if root_folder_id == "root":
        root_name = "My Drive"
        root_path = "My Drive"
    else:
        try:
            root_meta = _api_call_with_retry(
                lambda: service.files().get(
                    fileId=root_folder_id, fields="id,name"
                ).execute()
            )
            root_name = root_meta["name"]
            root_path = root_name
        except HttpError as e:
            if e.resp.status == 404:
                raise ValueError(f"Folder not found: {root_folder_id}")
            raise

    queue.append((root_folder_id, root_name, root_path))
    logger.info("Starting scan from: %s", root_path)

    while queue:
        folder_id, folder_name, folder_path = queue.popleft()

        # Get permissions for this folder
        try:
            permissions = _list_permissions(service, folder_id)
            sharing_summary = _compute_sharing_summary(permissions)
            error = None
        except HttpError as e:
            if e.resp.status == 403:
                logger.warning("Access denied for folder %s (%s)", folder_name, folder_id)
                permissions = []
                sharing_summary = "Access denied"
                error = "Insufficient permissions to read sharing settings"
            else:
                raise

        result = FolderPermissionResult(
            folder_id=folder_id,
            folder_name=folder_name,
            folder_path=folder_path,
            sharing_summary=sharing_summary,
            permissions=permissions,
            error=error,
        )
        results.append(result)

        # Find child folders
        try:
            child_folders = _list_child_folders(service, folder_id)
            for child in child_folders:
                child_path = f"{folder_path}/{child['name']}"
                queue.append((child["id"], child["name"], child_path))
        except HttpError as e:
            if e.resp.status == 403:
                logger.warning("Cannot list children of folder %s (%s)", folder_name, folder_id)
            else:
                raise

    logger.info("Scan complete. Found %d folders.", len(results))
    return results


def _list_permissions(service, file_id):
    """Retrieve all permissions for a file/folder, handling pagination."""
    permissions = []
    page_token = None
    while True:
        response = _api_call_with_retry(
            lambda pt=page_token: service.permissions().list(
                fileId=file_id,
                fields="nextPageToken,permissions(id,type,role,emailAddress,displayName,domain,deleted,expirationTime)",
                pageSize=100,
                pageToken=pt,
            ).execute()
        )

        for perm in response.get("permissions", []):
            permissions.append(PermissionInfo(
                permission_type=perm.get("type", ""),
                role=perm.get("role", ""),
                email_address=perm.get("emailAddress"),
                display_name=perm.get("displayName"),
                domain=perm.get("domain"),
                deleted=perm.get("deleted", False),
                expiration_time=perm.get("expirationTime"),
            ))

        page_token = response.get("nextPageToken")
        if not page_token:
            break
    return permissions


def _list_child_folders(service, parent_id):
    """List all immediate child folders of a given folder, handling pagination."""
    folders = []
    page_token = None
    query = (
        f"'{parent_id}' in parents "
        f"and mimeType='application/vnd.google-apps.folder' "
        f"and trashed=false"
    )
    while True:
        response = _api_call_with_retry(
            lambda pt=page_token: service.files().list(
                q=query,
                fields="nextPageToken,files(id,name)",
                pageSize=1000,
                pageToken=pt,
            ).execute()
        )

        folders.extend(response.get("files", []))
        page_token = response.get("nextPageToken")
        if not page_token:
            break
    return folders


def _compute_sharing_summary(permissions):
    """Return a human-readable sharing summary string."""
    types = {p.permission_type for p in permissions}

    if "anyone" in types:
        return "Anyone with the link"
    if "domain" in types:
        domains = {p.domain for p in permissions if p.permission_type == "domain" and p.domain}
        if domains:
            return f"Shared with domain: {', '.join(domains)}"
        return "Shared with domain"

    non_owner = [p for p in permissions if p.role != "owner"]
    if non_owner:
        return f"Shared with {len(non_owner)} user(s)"
    return "Private (owner only)"


def _api_call_with_retry(callable_fn, max_retries=5):
    """Execute a Google API call with exponential backoff on retryable errors."""
    for attempt in range(max_retries):
        try:
            return callable_fn()
        except HttpError as e:
            if e.resp.status in (403, 429, 500, 503) and attempt < max_retries - 1:
                # Only retry on rate limit / server errors, not permission errors
                if e.resp.status == 403 and "userRateLimitExceeded" not in str(e) and "rateLimitExceeded" not in str(e):
                    raise
                wait_time = min(2 ** attempt, 60)
                logger.warning("API error %d, retrying in %ds (attempt %d/%d)",
                               e.resp.status, wait_time, attempt + 1, max_retries)
                time.sleep(wait_time)
            else:
                raise
    raise Exception(f"API call failed after {max_retries} retries")
