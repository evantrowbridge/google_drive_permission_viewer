import os
import logging

from flask import Flask, render_template, redirect, url_for, session, request, flash
from dotenv import load_dotenv

from auth import get_credentials, run_auth_flow, build_drive_service, TOKEN_FILE
from drive_scanner import scan_folders
from csv_exporter import generate_csv_response

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", os.urandom(24))

# In-memory store for scan results (single-user local tool)
_scan_results = []


@app.route("/")
def index():
    creds = get_credentials()
    if creds:
        return redirect(url_for("dashboard"))
    return render_template("login.html")


@app.route("/auth/login")
def auth_login():
    creds = get_credentials()
    if not creds:
        try:
            creds = run_auth_flow()
        except FileNotFoundError as e:
            flash(str(e), "error")
            return redirect(url_for("index"))
        except Exception as e:
            flash(f"Authentication failed: {e}", "error")
            return redirect(url_for("index"))
    session["authenticated"] = True
    return redirect(url_for("dashboard"))


@app.route("/auth/logout")
def auth_logout():
    if os.path.exists(TOKEN_FILE):
        os.remove(TOKEN_FILE)
    session.clear()
    return redirect(url_for("index"))


@app.route("/dashboard")
def dashboard():
    creds = get_credentials()
    if not creds:
        return redirect(url_for("index"))
    session["authenticated"] = True
    return render_template("dashboard.html", results=_scan_results)


@app.route("/scan", methods=["POST"])
def scan():
    global _scan_results

    creds = get_credentials()
    if not creds:
        flash("Authentication required.", "error")
        return redirect(url_for("index"))

    service = build_drive_service(creds)
    scan_mode = request.form.get("scan_mode", "all")
    folder_id = request.form.get("folder_id", "").strip()

    if scan_mode == "specific" and folder_id:
        root_id = folder_id
    else:
        root_id = "root"

    try:
        _scan_results = scan_folders(service, root_folder_id=root_id)
        flash(f"Scan complete. Found {len(_scan_results)} folder(s).", "success")
    except ValueError as e:
        flash(str(e), "error")
    except Exception as e:
        flash(f"Scan failed: {e}", "error")

    return redirect(url_for("dashboard"))


@app.route("/export/csv")
def export_csv():
    if not _scan_results:
        flash("No scan results to export. Run a scan first.", "warning")
        return redirect(url_for("dashboard"))
    return generate_csv_response(_scan_results)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
