"""
POLONIUM LAB — Local Web Security Training Application
=========================================================
Created for: Mr.HackerCharlie (Munish Manohar) — YouTube security demos
YouTube: https://youtube.com/@Mr.HackerCharlie
Discord: https://discord.gg/rbCmYGg2rd

⚠ AUTHORIZED LOCAL TESTING ONLY ⚠
This application is DELIBERATELY VULNERABLE. It exists purely so that its
creator can record educational security-testing demonstrations against a
disposable, fictional target that only ever runs on 127.0.0.1. Every
account, name, ticket, and "secret" in this app is fictional lab data.

Do NOT:
  - Deploy this application to a public server or your LAN.
  - Reuse any password shown here anywhere else.
  - Point automated scanners at anything other than this local instance.

See README.md for the full vulnerability catalog, demo guide, and the
preexisting account table.
"""

import hashlib
import os
import secrets
import sqlite3
import traceback
from datetime import datetime, timezone

import requests
from flask import (
    Flask, abort, g, jsonify, make_response, redirect,
    render_template, request, url_for
)

# ---------------------------------------------------------------------------
# Core config
# ---------------------------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "polonium_lab.db")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")

APP_NAME = "Polonium Lab"

app = Flask(__name__)
# INTENTIONAL LAB WEAKNESS: hardcoded, low-entropy secret key committed to source.
app.config["SECRET_KEY"] = "polonium-lab-local-demo-only-not-for-production"

# INTENTIONAL LAB WEAKNESS: a static "pepper" used to derive password-reset
# tokens deterministically (see make_reset_token). Hardcoded secrets that
# leak via a diagnostics endpoint are a very common real-world finding.
RESET_SECRET = "polonium-reset-pepper-2026-do-not-share"

# In-memory session store: token -> {user_id, email, name, role}
# (Kept in-memory like the original lab; resets whenever the app restarts.)
sessions = {}

# In-memory ticket store (reset on every app start — see init_db()).
# ticket_id -> {owner_id, subject, status, assigned_to, body, comments: []}
tickets = {}


# ---------------------------------------------------------------------------
# Database: SQLite, rebuilt fresh on every startup so every recording
# session starts from identical, predictable demo data.
# ---------------------------------------------------------------------------

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def weak_hash(password: str) -> str:
    """INTENTIONAL VULN #6 — unsalted MD5 password hashing (CWE-916).
    Fast to brute-force and vulnerable to rainbow tables. A real
    application should use a slow, salted KDF such as bcrypt/argon2/scrypt."""
    return hashlib.md5(password.encode("utf-8")).hexdigest()


def make_reset_token(email: str) -> str:
    """INTENTIONAL VULN #5 — deterministic, non-expiring reset token (CWE-640).
    Anyone who knows RESET_SECRET (leaked at /system/debug, VULN #16) can
    compute a valid password-reset token for ANY known email address,
    offline, without ever touching the recovery form."""
    raw = f"{email.lower()}:{RESET_SECRET}"
    return hashlib.md5(raw.encode("utf-8")).hexdigest()[:12]


SEED_USERS = [
    # (id, email, password, role, display role label, full_name, phone, notes)
    (1, "admin@polonium.lab", "Adm1n#Polonium2026!", "admin", "Administrator",
     "Morgan Vale", "+1 (555) 019-2240",
     "Admin console master rotation scheduled for Q1. Emergency VPN backup code: 118204."),
    (2, "analyst@polonium.lab", "Analyst#Polonium2026!", "analyst", "Security Analyst",
     "Jordan Lee", "+1 (555) 019-3312",
     "Case #4471 still pending triage. Follow up with SOC lead by Friday."),
    (3, "devqa@polonium.lab", "DevQA#Polonium2026!", "developer", "Developer / QA",
     "Priya Chandran", "+1 (555) 019-4471",
     "Staging DB creds rotate weekly. Current staging DB password: Stg!Temp0099"),
    (4, "auditor@polonium.lab", "Auditor#Polonium2026!", "auditor", "Support / Auditor",
     "Sam Okafor", "+1 (555) 019-5588",
     "Quarterly access-review sign-off due before month end."),
    (5, "operator@polonium.lab", "Operator#Polonium2026!", "operator", "Operator",
     "Riley Chen", "+1 (555) 019-6675",
     "Shift handover notes: nothing urgent overnight."),
    (6, "intern@polonium.lab", "Intern#Polonium2026!", "intern", "Intern (limited scope)",
     "Casey Figueroa", "+1 (555) 019-7701",
     "Training account — read-only scope while shadowing the SOC team."),
]

SEED_TICKETS = [
    (101, 2, "VPN access intermittently drops", "open", "IT Infra",
     "My VPN connection has been dropping every 20-30 minutes since Tuesday. "
     "Happens on both the office and home network.",
     [("Jordan Lee", "Still happening as of this morning, logs attached on the shared drive.")]),
    (102, 3, "Staging DB credentials rotation request", "in_progress", "Platform Team",
     "Requesting rotation of the staging database credentials ahead of the "
     "external vendor demo next week. Current staging DB password: Stg!Temp0099 — "
     "please confirm once the new one is issued.",
     [("Priya Chandran", "Bumping this, vendor demo is Thursday.")]),
    (103, 4, "Quarterly log review sign-off", "open", "Compliance",
     "Q4 access-log review is ready for sign-off. Summary attached in the reports "
     "folder for reference.",
     []),
    (104, 1, "Pending admin console access grant for new hire", "open", "IT Infra",
     "New hire (Casey) needs admin-console *view-only* access provisioned once "
     "background check clears. Do not grant write access yet.",
     []),
    (105, 5, "Shift handover - nothing urgent", "closed", "Operations",
     "Quiet overnight shift. No incidents. Dashboards all green.",
     []),
]


def init_db():
    """Rebuild the SQLite database from scratch on every app start so the
    lab always boots into the same clean, predictable demo state."""
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            email TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            role_label TEXT NOT NULL,
            full_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            notes TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    created = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for uid, email, password, role, role_label, name, phone, notes in SEED_USERS:
        conn.execute(
            "INSERT INTO users (id, email, password_hash, role, role_label, "
            "full_name, phone, notes, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (uid, email, weak_hash(password), role, role_label, name, phone, notes, created),
        )
    conn.commit()
    conn.close()

    tickets.clear()
    for tid, owner_id, subject, status, assigned_to, body, comments in SEED_TICKETS:
        tickets[tid] = {
            "owner_id": owner_id,
            "subject": subject,
            "status": status,
            "assigned_to": assigned_to,
            "body": body,
            "comments": [
                {"author": a, "body": b, "ts": "earlier"} for a, b in comments
            ],
        }

    sessions.clear()


def init_reports():
    """(Re)create the sample reports directory used by the path-traversal demo."""
    # Only (re)writes the three sample reports; any extra files you drop
    # into reports/ are left untouched.
    os.makedirs(REPORTS_DIR, exist_ok=True)

    samples = {
        "Q3_Pentest_Summary.txt": (
            "POLONIUM LAB — Q3 Internal Pentest Summary (fictional)\n"
            "--------------------------------------------------------\n"
            "Scope: internal workspace portal.\n"
            "Findings: 2 high, 4 medium, 3 low (fictional placeholders).\n"
            "Overall posture: needs improvement before next audit cycle.\n"
        ),
        "Incident_Report_2026.txt": (
            "POLONIUM LAB — Incident Report #2026-014 (fictional)\n"
            "--------------------------------------------------------\n"
            "Summary: Brief service degradation on the ticketing module.\n"
            "Root cause: fictional placeholder for training purposes.\n"
            "Status: resolved.\n"
        ),
        "Vendor_Security_Review.txt": (
            "POLONIUM LAB — Vendor Security Review Notes (fictional)\n"
            "--------------------------------------------------------\n"
            "Vendor: Fictional Example Supplier Co.\n"
            "Notes: Standard questionnaire completed, no blocking issues.\n"
        ),
    }
    for name, content in samples.items():
        with open(os.path.join(REPORTS_DIR, name), "w", encoding="utf-8") as fh:
            fh.write(content)


def get_user_by_id(user_id):
    row = get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return row


def get_user_by_email_safe(email):
    """Safe, parameterized lookup — used by every code path EXCEPT the
    intentionally-vulnerable /login route."""
    row = get_db().execute(
        "SELECT * FROM users WHERE lower(email) = ?", (email.lower(),)
    ).fetchone()
    return row


def all_users():
    return get_db().execute("SELECT * FROM users ORDER BY id").fetchall()


# ---------------------------------------------------------------------------
# Session / auth helpers
# ---------------------------------------------------------------------------

def current_user():
    token = request.cookies.get("polonium_session")
    return sessions.get(token)


def login_required(view):
    def wrapped(*args, **kwargs):
        if not current_user():
            return redirect(url_for("index"))
        return view(*args, **kwargs)
    wrapped.__name__ = view.__name__
    return wrapped


@app.context_processor
def inject_globals():
    return {
        "app_name": APP_NAME,
        "current_user": current_user(),
        "is_admin_ui": request.cookies.get("role_hint") == "admin",
    }


@app.after_request
def lab_headers(response):
    # NOTE: HTTP header values must be latin-1 safe, so plain ASCII only here.
    response.headers["X-Lab-Environment"] = f"{APP_NAME} - Local Training Lab"
    response.headers["Cache-Control"] = "no-store"
    # INTENTIONAL VULN #18 — missing security headers (CWE-1021). No
    # Content-Security-Policy, X-Frame-Options, or X-Content-Type-Options
    # are set, so clickjacking and MIME-sniffing protections are absent.
    # See static/clickjack_demo.html for a ready-made clickjacking demo.
    return response


# ---------------------------------------------------------------------------
# Public / auth routes
# ---------------------------------------------------------------------------

@app.get("/")
def index():
    if current_user():
        return redirect(url_for("dashboard"))
    return render_template("login.html", message=None, message_type=None)


@app.post("/login")
def login():
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")

    # ------------------------------------------------------------------
    # INTENTIONAL VULN #1 — SQL INJECTION (CWE-89), authentication bypass.
    # The email value is concatenated directly into the SQL string instead
    # of using a parameterized query. Try:
    #   email:    admin@polonium.lab' -- 
    #   password: anything
    # or (logs in as the FIRST row, the Administrator):
    #   email:    ' OR 1=1 --
    #   password: anything
    # (The trailing `--` comment is required: SQL's AND binds tighter than OR,
    #  so without it the password-hash check would still have to match.)
    #
    # INTENTIONAL VULN #3 — no login rate limiting / brute-force protection.
    # There is no attempt counter, delay, or lockout anywhere in this route.
    # ------------------------------------------------------------------
    pwd_hash = weak_hash(password)
    query = (
        "SELECT * FROM users WHERE email = '" + email + "' "
        "AND password_hash = '" + pwd_hash + "'"
    )
    try:
        row = get_db().execute(query).fetchone()
    except sqlite3.Error:
        return render_template(
            "login.html",
            message="That request could not be processed by the sign-in service.",
            message_type="error",
            submitted_email=email,
        ), 400

    if row is None:
        # INTENTIONAL VULN #2 — user enumeration via differing messages.
        exists = get_user_by_email_safe(email) is not None
        if exists:
            msg = "The password you entered is incorrect."
        else:
            msg = "No account was found with that email address."
        return render_template(
            "login.html", message=msg, message_type="error", submitted_email=email
        ), 401

    token = secrets.token_urlsafe(24)
    sessions[token] = {
        "user_id": row["id"], "email": row["email"],
        "name": row["full_name"], "role": row["role"],
        "role_label": row["role_label"],
    }
    response = make_response(redirect(url_for("dashboard")))
    # INTENTIONAL VULN #4 — session cookie missing HttpOnly / Secure / SameSite.
    response.set_cookie("polonium_session", token)
    # INTENTIONAL VULN #9 (setup) — a SECOND, client-readable (and
    # client-SETTABLE) cookie carries the role for convenience. /admin
    # trusts this cookie instead of the authoritative server-side session
    # role stored in `sessions` — see the /admin route below.
    response.set_cookie("role_hint", row["role"])
    return response


@app.post("/logout")
def logout():
    token = request.cookies.get("polonium_session")
    if token:
        sessions.pop(token, None)
    response = make_response(redirect(url_for("index")))
    response.delete_cookie("polonium_session")
    response.delete_cookie("role_hint")
    return response


@app.get("/account/recovery")
def recovery():
    return render_template("recovery.html", message=None, message_type=None)


@app.post("/account/recovery")
def recovery_post():
    email = request.form.get("email", "").strip()
    user = get_user_by_email_safe(email)
    # INTENTIONAL VULN #2 (continued) — recovery flow also reveals account existence.
    if user:
        token = make_reset_token(user["email"])
        reset_link = url_for("reset_with_token", token=token, _external=False)
        msg = (
            "Recovery instructions are ready for this account. "
            f"(Training simulation — no email was sent. Your link: {reset_link})"
        )
        kind = "success"
    else:
        msg = "We couldn't find an account with that email address."
        kind = "error"
    return render_template(
        "recovery.html", message=msg, message_type=kind, submitted_email=email
    ), 200


@app.get("/account/reset/<token>")
def reset_with_token(token):
    # See INTENTIONAL VULN #5 on make_reset_token() above — this route
    # accepts that deterministic token with no expiry and no single-use
    # invalidation (it can be reused indefinitely).
    for u in all_users():
        if make_reset_token(u["email"]) == token:
            return render_template("reset.html", token=token, email=u["email"],
                                    message=None, message_type=None)
    return render_template("reset.html", token=None, email=None,
                            message="This reset link is invalid or has expired.",
                            message_type="error"), 404


@app.post("/account/reset/<token>")
def reset_with_token_post(token):
    new_password = request.form.get("password", "")
    for u in all_users():
        if make_reset_token(u["email"]) == token:
            get_db().execute(
                "UPDATE users SET password_hash = ? WHERE id = ?",
                (weak_hash(new_password), u["id"]),
            )
            get_db().commit()
            return render_template(
                "reset.html", token=None, email=None,
                message="Your password has been updated. You can now sign in.",
                message_type="success",
            )
    return render_template("reset.html", token=None, email=None,
                            message="This reset link is invalid or has expired.",
                            message_type="error"), 404


# ---------------------------------------------------------------------------
# Authenticated app routes
# ---------------------------------------------------------------------------

@app.get("/dashboard")
@login_required
def dashboard():
    user = current_user()
    my_tickets = [
        {"id": tid, **t} for tid, t in tickets.items() if t["owner_id"] == user["user_id"]
    ]
    return render_template("dashboard.html", user=user, my_tickets=my_tickets)


@app.get("/profile/<int:user_id>")
@login_required
def profile(user_id):
    # ------------------------------------------------------------------
    # INTENTIONAL VULN #7 — Broken Access Control / IDOR (CWE-639).
    # Any authenticated user can view ANY profile by changing the ID in
    # the URL — there is no check that user_id matches the caller.
    # ------------------------------------------------------------------
    target = get_user_by_id(user_id)
    if target is None:
        abort(404)
    return render_template("profile.html", target=target, viewer=current_user())


@app.post("/profile/<int:user_id>/notes")
@login_required
def update_profile_notes(user_id):
    # INTENTIONAL VULN #7 (continued) — the same missing ownership check
    # also allows MODIFYING another user's private notes field.
    target = get_user_by_id(user_id)
    if target is None:
        abort(404)
    new_notes = request.form.get("notes", "")
    get_db().execute("UPDATE users SET notes = ? WHERE id = ?", (new_notes, user_id))
    get_db().commit()
    return redirect(url_for("profile", user_id=user_id))


@app.get("/tickets")
@login_required
def tickets_list():
    user = current_user()
    mine = [{"id": tid, **t} for tid, t in tickets.items() if t["owner_id"] == user["user_id"]]
    return render_template("tickets_list.html", my_tickets=mine)


@app.get("/tickets/<int:ticket_id>")
@login_required
def ticket_detail(ticket_id):
    # ------------------------------------------------------------------
    # INTENTIONAL VULN #8 — Broken Access Control / IDOR on tickets.
    # Ticket IDs are small sequential integers and there is no ownership
    # check: changing the number in the URL opens any employee's ticket.
    # ------------------------------------------------------------------
    ticket = tickets.get(ticket_id)
    if ticket is None:
        abort(404)
    owner = get_user_by_id(ticket["owner_id"])
    return render_template("ticket_detail.html", ticket=ticket, ticket_id=ticket_id, owner=owner)


@app.post("/tickets/<int:ticket_id>/comment")
@login_required
def ticket_comment(ticket_id):
    ticket = tickets.get(ticket_id)
    if ticket is None:
        abort(404)
    body = request.form.get("body", "")
    user = current_user()
    # The comment body is stored verbatim and later rendered with the Jinja
    # `|safe` filter in ticket_detail.html — see INTENTIONAL VULN #11 (stored XSS).
    ticket["comments"].append({"author": user["name"], "body": body, "ts": "just now"})
    return redirect(url_for("ticket_detail", ticket_id=ticket_id))


@app.get("/search")
@login_required
def search():
    q = request.args.get("q", "")
    kb_articles = [
        "Resetting your VPN client",
        "Requesting elevated access",
        "Submitting a vendor security review",
        "Quarterly access-review checklist",
        "Reporting a suspected phishing email",
    ]
    results = [a for a in kb_articles if q.lower() in a.lower()] if q else kb_articles
    # ------------------------------------------------------------------
    # INTENTIONAL VULN #10 — Reflected XSS (CWE-79). The raw `q` value is
    # rendered back into the page with the `|safe` filter in search.html,
    # bypassing Jinja2's default autoescaping. Try:
    #   /search?q=<script>alert(document.cookie)</script>
    # ------------------------------------------------------------------
    return render_template("search.html", q=q, results=results)


@app.get("/go")
def open_redirect():
    # ------------------------------------------------------------------
    # INTENTIONAL VULN #12 — Open Redirect (CWE-601). The destination is
    # taken directly from a query parameter with no allowlist check.
    # Try: /go?to=https://example.com
    # ------------------------------------------------------------------
    target = request.args.get("to", "/")
    return redirect(target)


@app.get("/reports")
@login_required
def reports_list():
    try:
        names = sorted(os.listdir(REPORTS_DIR))
    except OSError:
        names = []
    return render_template("reports_list.html", names=names)


@app.get("/reports/<path:filename>")
@login_required
def report_view(filename):
    # ------------------------------------------------------------------
    # INTENTIONAL VULN #14 — Path Traversal (CWE-22). `filename` is joined
    # onto REPORTS_DIR with no sanitization of `..` segments. Try:
    #   /reports/../app.py
    #   /reports/../templates/base.html
    # ------------------------------------------------------------------
    full_path = os.path.join(REPORTS_DIR, filename)
    try:
        with open(full_path, "r", encoding="utf-8", errors="replace") as fh:
            content = fh.read(20000)
    except IsADirectoryError:
        return render_template("report_view.html", filename=filename,
                                content="(That path is a directory, not a file.)"), 400
    except OSError:
        return render_template("report_view.html", filename=filename,
                                content="(File not found or unreadable.)"), 404
    return render_template("report_view.html", filename=filename, content=content)


@app.route("/tools/url-preview", methods=["GET", "POST"])
@login_required
def url_preview():
    result = None
    error = None
    target_url = ""
    if request.method == "POST":
        target_url = request.form.get("target_url", "").strip()
        # ------------------------------------------------------------
        # INTENTIONAL VULN #13 — Server-Side Request Forgery (CWE-918).
        # The server fetches an arbitrary, user-supplied URL with no
        # allowlist for host/IP ranges. Try:
        #   http://127.0.0.1:5000/internal/metadata
        # ------------------------------------------------------------
        if not (target_url.startswith("http://") or target_url.startswith("https://")):
            error = "Only http:// and https:// URLs are accepted."
        else:
            try:
                resp = requests.get(target_url, timeout=4)
                result = {
                    "status_code": resp.status_code,
                    "content_type": resp.headers.get("Content-Type", "unknown"),
                    "snippet": resp.text[:800],
                }
            except requests.RequestException as exc:
                error = f"Request failed: {exc}"
    return render_template("tools_url_preview.html", target_url=target_url,
                            result=result, error=error)


@app.get("/internal/metadata")
def internal_metadata():
    # A fictional "internal-only" service that should never be reachable
    # from outside the server itself. Intentionally left unauthenticated
    # so the SSRF demo above has something interesting to reach.
    return jsonify(
        service="polonium-internal-registry",
        note="FICTIONAL lab data — simulates an internal service an SSRF could reach.",
        instance_id="lab-instance-0001",
        internal_api_key="FICTIONAL-INTERNAL-KEY-7A91C3",
        environment="local-training",
    )


@app.route("/system/status", methods=["GET", "POST"])
@login_required
def system_status():
    # ------------------------------------------------------------------
    # INTENTIONAL VULN #15 — Verbose error handling / information
    # disclosure (CWE-209). On bad input this tool returns a raw Python
    # traceback instead of a generic error, leaking file paths and
    # internals. The exception is caught here (the server itself never
    # crashes) purely so the *response* can demonstrate the leak safely.
    # ------------------------------------------------------------------
    trace = None
    outcome = None
    value = ""
    if request.method == "POST":
        value = request.form.get("value", "")
        try:
            outcome = int(value) * 2
        except Exception:
            trace = traceback.format_exc()
    return render_template("tools_convert.html", value=value, outcome=outcome, trace=trace)


@app.get("/system/debug")
def system_debug():
    # ------------------------------------------------------------------
    # INTENTIONAL VULN #16 — Sensitive Data Exposure / Security
    # Misconfiguration (CWE-215). An unauthenticated diagnostics endpoint
    # leaks the app secret key, the reset-token pepper, and live session
    # tokens. This is what turns VULN #5 into a practical attack and is a
    # realistic stand-in for an exposed debug console or leaked .env file.
    # ------------------------------------------------------------------
    return jsonify(
        application=APP_NAME,
        environment="local-training",
        debug_mode=False,
        secret_key=app.config["SECRET_KEY"],
        reset_token_pepper=RESET_SECRET,
        database_path=DB_PATH,
        active_session_tokens=list(sessions.keys()),
        total_users=len(all_users()),
    )


@app.get("/admin")
@login_required
def admin_panel():
    # ------------------------------------------------------------------
    # INTENTIONAL VULN #15 — Broken / bypassable authorization (CWE-862).
    # This check trusts the client-readable, client-SETTABLE `role_hint`
    # cookie instead of the authoritative role stored server-side in the
    # `sessions` dict. Edit the cookie in devtools/Burp to `admin` and the
    # page opens for any account — or none at all.
    # ------------------------------------------------------------------
    if request.cookies.get("role_hint") != "admin":
        abort(403)
    users = all_users()
    all_tickets = [{"id": tid, **t} for tid, t in tickets.items()]
    return render_template("admin.html", users=users, all_tickets=all_tickets)


@app.get("/internal-preview")
@login_required
def internal_preview():
    return render_template("preview.html")


@app.get("/health")
def health():
    return jsonify(status="ok", application=APP_NAME, environment="local-training")


@app.get("/robots.txt")
def robots():
    # INTENTIONAL VULN #16 — Information disclosure via robots.txt. The
    # disallow list inadvertently maps out sensitive/hidden endpoints for
    # anyone who thinks to check this file first.
    body = (
        "User-agent: *\n"
        "Disallow: /dashboard\n"
        "Disallow: /admin\n"
        "Disallow: /system/debug\n"
        "Disallow: /system/status\n"
        "Disallow: /internal/metadata\n"
        "Disallow: /internal-preview\n"
        "Disallow: /tools/url-preview\n"
    )
    return body, 200, {"Content-Type": "text/plain"}


# ---------------------------------------------------------------------------
# Branded error pages
# ---------------------------------------------------------------------------

@app.errorhandler(403)
def forbidden(_e):
    return render_template("error.html", code=403,
                            title="Access denied",
                            detail="You don't have permission to view this page."), 403


@app.errorhandler(404)
def not_found(_e):
    return render_template("error.html", code=404,
                            title="Page not found",
                            detail="That page doesn't exist in this lab."), 404


# Initialise on import so `python app.py` AND `flask --app app run` both
# start from a fresh, fully-seeded lab with zero manual steps.
init_db()
init_reports()


if __name__ == "__main__":
    print(f"\n[{APP_NAME}] fresh lab database and sample reports created.")
    print(f"[{APP_NAME}] starting on http://127.0.0.1:5000 (loopback only)\n")
    # Bind only to loopback: this lab is not exposed to your network.
    app.run(host="127.0.0.1", port=5000, debug=False)
