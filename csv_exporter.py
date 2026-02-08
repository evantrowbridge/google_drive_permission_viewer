import csv
import io
from flask import Response


def generate_csv_response(results):
    """Generate a CSV file as a Flask downloadable response.

    Each row represents one folder. Permissions within a folder are
    semicolon-delimited in their respective columns.
    """
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Folder Path",
        "Folder Name",
        "Folder ID",
        "Sharing Summary",
        "Permission Types",
        "Roles",
        "Email Addresses",
        "Display Names",
        "Domains",
    ])

    for folder in results:
        writer.writerow([
            folder.folder_path,
            folder.folder_name,
            folder.folder_id,
            folder.sharing_summary,
            "; ".join(p.permission_type for p in folder.permissions),
            "; ".join(p.role for p in folder.permissions),
            "; ".join(p.email_address or "" for p in folder.permissions),
            "; ".join(p.display_name or "" for p in folder.permissions),
            "; ".join(p.domain or "" for p in folder.permissions),
        ])

    csv_content = output.getvalue()
    output.close()

    return Response(
        csv_content,
        mimetype="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=drive_permissions.csv"
        },
    )
