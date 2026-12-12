![Screenshot of the app](Screenshots/Screenshot_4.png)

# ☢ Polonium Lab

> **⚠ AUTHORIZED LOCAL TESTING ONLY — EDUCATIONAL USE ONLY ⚠**
>
> Polonium Lab is an **intentionally vulnerable** web application. It exists so that
> security researchers and students can practise, and so that educational demonstration
> videos can be recorded, against a **disposable, fictional target running only on your own machine**.
>
> - Run it **only on `127.0.0.1`** (the default). Never bind it to `0.0.0.0`, a LAN, a VPS, or the internet.
> - Every user, ticket, password, key, and "secret" in this project is **fictional lab data**.
> - Never reuse any password from this project anywhere real.
> - Only point scanners and attack tools at **your own local instance**. Attacking systems you do not own or do not have written permission to test is illegal.

---

## Table of contents

1. [Purpose](#1-purpose)
2. [Creator & community](#2-creator--community)
3. [Setup & installation](#3-setup--installation)
4. [Preexisting accounts & credentials](#4-preexisting-accounts--credentials)
5. [Seeded sample data](#5-seeded-sample-data)
6. [Vulnerability catalog](#6-vulnerability-catalog)
7. [Detailed demo guide (per vulnerability)](#7-detailed-demo-guide-per-vulnerability)
8. [Attack chains for longer videos](#8-attack-chains-for-longer-videos)
9. [Recommended tooling](#9-recommended-tooling)
10. [Project structure](#10-project-structure)
11. [Resetting the lab, troubleshooting & FAQ](#11-resetting-the-lab-troubleshooting--faq)
12. [Safety notice](#12-safety-notice)

---

## 1. Purpose

Polonium Lab is a small fictional "internal workspace portal" (sign-in, dashboard, support
tickets, knowledge-base search, reports library, and a couple of utility tools) that has been
**deliberately built with security flaws** across the major web-vulnerability families.

It exists for:

- **Hands-on security testing** – practise finding and exploiting real bug classes safely.
- **Vulnerability research & teaching** – every flaw is small, readable, and annotated in the source
  with an `INTENTIONAL VULN #N` comment so you can see *exactly* what makes it vulnerable.
- **Educational video demonstrations** – the app boots into the same clean state every time,
  has a clear on-camera dark UI, and covers **18 numbered vulnerabilities** that can each be a
  stand-alone video or combined into attack chains.
- **Isolated experimentation** – there is no real data, no outbound dependency, and no persistent
  state you can damage; restart the app and everything is back to normal.

The project grew out of a small "Northstar Login Lab" demo and was expanded and rebranded for the
Mr.HackerCharlie channel.

**Why the name?** *Polonium* (element 84, symbol **Po**) is a rare, intensely radioactive and
highly toxic element — a fitting name for a lab full of dangerous bugs. The logo is a
periodic-table tile reading **Po / 84**.

---

## 2. Creator & community

| | |
|---|---|
| **Creator** | **Munish Manohar** (aka **Mr.HackerCharlie**) |
| **YouTube** (demonstrations on this website) | <https://youtube.com/@Mr.HackerCharlie> |
| **Discord** (discussions about this website) | <https://discord.gg/rbCmYGg2rd> |

If you use this lab for your own content, please keep the creator credit and the
authorized-testing disclaimer intact.

Sice this is totally free to use, I want to guys to please at least star this repo, which can help me a lot.

---

## 3. Setup & installation

**Requirements:** Python 3.9+ (tested on 3.12) and `pip`. No database server, no Docker, no
manual database setup — everything initialises itself on startup.

### Step by step

```bash
# 1. Unzip and enter the project folder
cd polonium_lab

# 2. Create a virtual environment
python3 -m venv venv

# 3. Activate it
source venv/bin/activate          # macOS / Linux
# venv\Scripts\activate           # Windows (cmd / PowerShell)

# 4. Install dependencies
pip install -r requirements.txt

# 5. Run the lab
python app.py                     # on Windows you may need:  python app.py  or  py app.py
```

Then open **<http://127.0.0.1:5000>** in your browser.

You should see:

```
[Polonium Lab] fresh lab database and sample reports created.
[Polonium Lab] starting on http://127.0.0.1:5000 (loopback only)
```

Alternative start command: `flask --app app run --port 5000`

![Video installation Setup](Videos/Setup.gif)

### What happens automatically on startup

- `polonium_lab.db` (SQLite) is **deleted and recreated** with all seeded users.
- All tickets and sessions (in memory) are reset.
- The three sample files in `reports/` are (re)written.

No manual migration or seed step exists or is needed. Because the database is rebuilt on every
start, **every recording session begins from identical state** — and anything you change during a
demo (passwords, notes, comments) is wiped on the next restart.

### Dependencies (`requirements.txt`)

| Package | Why |
|---|---|
| `Flask` | The web framework (brings Jinja2 and Werkzeug with it) |
| `requests` | Used by the URL-preview tool (the SSRF demo) |

Everything else (`sqlite3`, `hashlib`, `secrets`, …) is the Python standard library.

---

## 4. Preexisting accounts & credentials

All six accounts are fully working logins. Passwords deliberately follow one predictable pattern
(`<Role>#Polonium2026!`) — which is itself a realistic weakness (see VULN #6 notes).

| ID | Role | Name | Email (username) | Password |
|---:|---|---|---|---|
| 1 | **🔴 Administrator** | Morgan Vale | **`admin@polonium.lab`** | **`Adm1n#Polonium2026!`** |
| 2 | Security Analyst (standard user) | Jordan Lee | `analyst@polonium.lab` | `Analyst#Polonium2026!` |
| 3 | Developer / QA | Priya Chandran | `devqa@polonium.lab` | `DevQA#Polonium2026!` |
| 4 | Support / Auditor | Sam Okafor | `auditor@polonium.lab` | `Auditor#Polonium2026!` |
| 5 | Operator *(bonus)* | Riley Chen | `operator@polonium.lab` | `Operator#Polonium2026!` |
| 6 | Intern, limited scope *(bonus)* | Casey Figueroa | `intern@polonium.lab` | `Intern#Polonium2026!` |

- The **Administrator is user ID 1** on purpose: the SQL-injection `OR 1=1` payload returns the
  first row of the table, so it logs you in as the admin — a great on-camera moment.
- Accounts 5 and 6 are extra IDOR targets so that ID-enumeration demos have more than four IDs to walk through.
- Passwords are stored as **unsalted MD5** (VULN #6).
- If you change a password during a demo (e.g. via the reset flow), restart the app to restore the defaults.

![Screenshot of the app](Screenshots/Screenshot_3.png)

---

## 5. Seeded sample data

### Tickets (in memory)

| Ticket | Owner | Subject | Interesting because… |
|---:|---|---|---|
| 101 | Analyst (2) | VPN access intermittently drops | Normal, harmless ticket |
| 102 | Dev/QA (3) | Staging DB credentials rotation request | Body contains a (fictional) staging DB password — IDOR payoff |
| 103 | Auditor (4) | Quarterly log review sign-off | Good target for a stored-XSS comment |
| 104 | Admin (1) | Pending admin console access grant | Admin-owned — reading it as a normal user proves the IDOR |
| 105 | Operator (5) | Shift handover - nothing urgent | Closed ticket |

### Profile "private notes" (SQLite)

Each user has a notes field that the UI calls "visible only to you". The admin's notes contain a
fictional emergency VPN backup code and the Dev/QA user's notes contain a fictional staging DB
password — both reachable by any logged-in user via the IDOR in VULN #7.

### Sample reports (`reports/`)

`Q3_Pentest_Summary.txt`, `Incident_Report_2026.txt`, `Vendor_Security_Review.txt`.

### Fictional "internal service"

`GET /internal/metadata` returns a fictional internal registry JSON including a fake API key —
the target the SSRF demo is meant to reach.

---

## 6. Vulnerability catalog

Every vulnerability is marked in `app.py` with a comment of the form `INTENTIONAL VULN #N`.

| # | Vulnerability | Category | Route / parameter | CWE |
|--:|---|---|---|---|
| 1 | SQL injection – login bypass | Injection | `POST /login` → `email` | CWE-89 |
| 2 | User enumeration | Authentication | `POST /login`, `POST /account/recovery` → `email` | CWE-204 |
| 3 | No login rate limiting / lockout | Authentication | `POST /login` | CWE-307 |
| 4 | Session cookie missing `HttpOnly`/`Secure`/`SameSite` | Session mgmt | `polonium_session` cookie | CWE-1004 / 614 / 1275 |
| 5 | Predictable, non-expiring, reusable reset token | Authentication | `GET/POST /account/reset/<token>` | CWE-640 / 330 |
| 6 | Weak password storage (unsalted MD5) | Cryptographic failure | `users.password_hash`, admin panel | CWE-916 |
| 7 | IDOR – view/modify any user's profile & notes | Broken access control | `/profile/<id>`, `POST /profile/<id>/notes` | CWE-639 |
| 8 | IDOR – read/comment on any ticket | Broken access control | `/tickets/<id>`, `POST /tickets/<id>/comment` | CWE-639 |
| 9 | Bypassable admin check (trusts client cookie) | Broken access control | `/admin` + `role_hint` cookie | CWE-602 / 862 |
| 10 | Reflected XSS | XSS | `GET /search?q=` | CWE-79 |
| 11 | Stored XSS | XSS | Ticket comment body → `/tickets/<id>` | CWE-79 |
| 12 | Open redirect | Redirect | `GET /go?to=` (also "Help center" link) | CWE-601 |
| 13 | Server-side request forgery (SSRF) | SSRF | `POST /tools/url-preview` → `target_url` | CWE-918 |
| 14 | Path traversal | File access | `GET /reports/<path:filename>` | CWE-22 |
| 15 | Verbose error / stack-trace disclosure | Misconfiguration | `POST /system/status` → `value` | CWE-209 |
| 16 | Sensitive data exposure – open diagnostics endpoint | Data exposure | `GET /system/debug` (no auth) | CWE-215 / 200 |
| 17 | Information disclosure via `robots.txt` | Misconfiguration | `GET /robots.txt` | CWE-200 |
| 18 | Missing security headers → clickjacking | Misconfiguration | all responses; `static/clickjack_demo.html` | CWE-1021 |

Coverage vs. your requested families: **Auth & session** (1–6) · **Broken access control / IDOR**
(7–9) · **XSS** (10–11) · **SSRF / open redirect / path traversal** (12–14) · **Sensitive data
exposure / misconfiguration** (15–18).

---

## 7. Detailed demo guide (per vulnerability)

> All payloads below are meant for **this local lab only**. Each section lists *where* the bug is,
> *what concept* it teaches, *what to try*, *video ideas*, and *how it would be fixed*.

### VULN #1 — SQL injection login bypass

- **Where:** `POST /login`, `email` field. The query is built by string concatenation:
  `SELECT * FROM users WHERE email = '<email>' AND password_hash = '<md5(password)>'`.
- **Concept:** unsanitised input changing the *structure* of a SQL query.
- **Try:**
  - Email `admin@polonium.lab' --` + any password → logs in as the admin, password check commented out.
  - Email `' OR 1=1 --` + any password → logs in as the **first row (the Administrator)**.
  - Email `'` alone → the sign-in service returns a "could not be processed" error (a quote-balance
    error is a classic first probe for SQLi).
  - Note: the `--` comment is **required** for the `OR` payload, because SQL's `AND` binds tighter
    than `OR` — good moment to explain operator precedence on camera.
- **Video ideas:** "Hacking a login with one character"; manual SQLi vs. `sqlmap` against the form; explaining why hashing the password doesn't help if the *email* is injectable.
- **Fix:** parameterised queries (`execute("... WHERE email = ?", (email,))`).

### VULN #2 — User enumeration

- **Where:** `/login` returns *"No account was found…"* vs *"The password you entered is incorrect."*;
  `/account/recovery` returns different text for known vs. unknown emails.
- **Try:** test `admin@polonium.lab` vs `ghost@polonium.lab` and compare the responses (and status codes: 401 for both on login, but different bodies).
- **Video ideas:** building a username list; Burp Intruder with a wordlist of names; why attackers care about valid usernames.
- **Fix:** identical generic messages and timing for both cases.

### VULN #3 — No rate limiting

- **Where:** `POST /login` — unlimited attempts, no lockout, no delay.
- **Try:** brute-force with Burp Intruder, `hydra`, or `ffuf` against the (local!) form using the predictable password pattern.
- **Video ideas:** credential stuffing explained; combine with #2 (enumerate users → brute-force); show how a rate limiter would stop it.
- **Fix:** per-account and per-IP throttling, lockouts / CAPTCHA, MFA.

### VULN #4 — Insecure session cookie flags

- **Where:** the `polonium_session` cookie (and `role_hint`) are set without `HttpOnly`, `Secure`, or `SameSite`.
- **Try:** after logging in, open the browser console and run `document.cookie` — the session token is readable. Combine with the XSS bugs (#10, #11) to steal it, then paste it into another browser's cookie jar to hijack the session.
- **Video ideas:** "How XSS becomes account takeover"; inspecting cookie flags in DevTools.
- **Fix:** `HttpOnly; Secure; SameSite=Lax/Strict`, short lifetimes, rotate on login.

### VULN #5 — Predictable reset tokens

- **Where:** `make_reset_token(email)` = first 12 hex chars of `MD5(email:RESET_SECRET)`. Deterministic, never expires, reusable.
- **Concept:** security tokens must be unpredictable, single-use and short-lived.
- **Try:**
  1. Request a reset for `analyst@polonium.lab` at `/account/recovery` — the lab prints the link (no email is actually sent).
  2. Request one for another user; note the structure of the tokens.
  3. Use the secret leaked by VULN #16 to compute the admin's token yourself, without ever using the recovery form:
     ```bash
     python3 -c "import hashlib;print(hashlib.md5(b'admin@polonium.lab:polonium-reset-pepper-2026-do-not-share').hexdigest()[:12])"
     ```
     then open `/account/reset/<token>` and set a new password.
- **Video ideas:** "Chaining an info leak into admin takeover" (see §8).
- **Fix:** `secrets.token_urlsafe(32)`, stored server-side with expiry and single-use invalidation.

### VULN #6 — Weak password hashing (unsalted MD5)

- **Where:** `weak_hash()`; hashes visible in the admin panel and trivially derived from the DB.
- **Try:** log in as admin (or use the admin bypass, #9), copy a hash from `/admin`, and crack it with a wordlist / `hashcat -m 0` / an online lookup of the *pattern* (`<Role>#Polonium2026!`).
- **Video ideas:** why MD5 is unsuitable, rainbow tables vs. salts, hashcat speeds; also the "predictable password pattern across accounts" lesson.
- **Fix:** `argon2id` / `bcrypt` / `scrypt` with per-user salts, plus a password policy that blocks patterns.

### VULN #7 — IDOR on profiles (view + modify)

- **Where:** `GET /profile/<id>` and `POST /profile/<id>/notes`. Only "is logged in" is checked, never "is this *your* profile".
- **Try:** log in as `intern@polonium.lab`, open **`/profile/1`** → the admin's phone and private notes (including a fictional VPN backup code). Edit another user's notes with the form and watch it persist.
- **Video ideas:** the classic "change the number in the URL" demo; automated ID enumeration 1…N with Burp Intruder; read **and write** impact.
- **Fix:** authorise every object access (`user_id == session user` or admin), use unguessable IDs as defence in depth.

### VULN #8 — IDOR on tickets

- **Where:** `GET /tickets/<id>`, `POST /tickets/<id>/comment`. The list page shows only *your* tickets, but the detail page serves any ID.
- **Try:** as the analyst (owns #101) open `/tickets/102` (contains the staging DB password) and `/tickets/104` (admin's ticket); post a comment on a ticket you don't own.
- **Video ideas:** UI-hiding ≠ access control; sequential IDs (101–105) are easy to walk.
- **Fix:** server-side ownership/role check on every request.

### VULN #9 — Bypassable admin authorization

- **Where:** at login the app sets a plain `role_hint` cookie (your role). `/admin` checks **that cookie**, not the role stored server-side. The "Admin" nav link is also only shown when `role_hint == admin`.
- **Try:** log in as `intern@polonium.lab` → visit `/admin` → **403**. In DevTools → Application → Cookies, change `role_hint` from `intern` to `admin` and reload `/admin` → full admin panel (all users + MD5 hashes + all tickets). With curl:
  ```bash
  curl -b "polonium_session=<your token>; role_hint=admin" http://127.0.0.1:5000/admin
  ```
- **Video ideas:** "Never trust the client"; privilege escalation with Burp Repeater; hidden UI elements are not security.
- **Fix:** derive authorization solely from server-side session state; sign/encrypt any client-held claims.

### VULN #10 — Reflected XSS

- **Where:** `GET /search?q=` — the query is echoed back with Jinja's `|safe` filter (autoescape bypassed).
- **Try (logged in):**
  - `/search?q=<script>alert(document.domain)</script>`
  - `/search?q=<img src=x onerror=alert(document.cookie)>` — shows the non-HttpOnly cookies (#4).
- **Video ideas:** crafting a malicious link; why `|safe` / `innerHTML` are dangerous; CSP as a mitigation (and how the missing CSP, #18, makes this worse).
- **Fix:** leave autoescaping on; contextual output encoding; add a CSP.

### VULN #11 — Stored XSS

- **Where:** ticket comments are saved verbatim and rendered with `|safe` on `/tickets/<id>`.
- **Try:** as any user, post `<script>alert('stored XSS')</script>` or `<img src=x onerror=alert(document.cookie)>` on **ticket 104** (the admin's). Anyone who opens that ticket afterwards — including the admin in a second browser — triggers it, on every visit until the app restarts.
- **Video ideas:** stored vs. reflected; attacker posts once, victim visits later; cookie theft → session hijack with #4.
- **Fix:** escape on output, sanitise rich text with an allow-list library, CSP.

### VULN #12 — Open redirect

- **Where:** `GET /go?to=<url>`; the **"Help center"** link on the login page uses it too.
- **Try:** `http://127.0.0.1:5000/go?to=https://example.com` → 302 to any external site.
- **Video ideas:** phishing links that start with a trusted domain; combining with a fake login page; why allow-lists matter. (Use only harmless targets like `example.com` in demos.)
- **Fix:** only allow relative paths or a strict allow-list of destinations.

### VULN #13 — SSRF

- **Where:** **Tools → URL preview** (`/tools/url-preview`). The server fetches any `http(s)` URL you give it, including loopback/internal ones.
- **Try:** preview `http://127.0.0.1:5000/internal/metadata` → the fictional internal service (with a fake API key) is returned *through the server*. Also try `http://127.0.0.1:5000/system/debug`, other local ports, and compare reachable vs. unreachable (the tool reports connection failures — useful for port-scan-style demos).
- **Video ideas:** "making the server attack itself"; cloud-metadata-style abuse (here fictional); internal port scanning; bypassing naïve filters.
- **Fix:** allow-list of destinations, block private/loopback/link-local ranges after DNS resolution, disable redirects, egress firewalling.

### VULN #14 — Path traversal

- **Where:** **Reports → View** (`/reports/<filename>`); the filename is joined onto `reports/` without sanitisation.
- **Try:** browsers normalise `../` away, so encode the slash:
  - `http://127.0.0.1:5000/reports/..%2fapp.py` → reads the application's own source (and discovers the hardcoded secrets)
  - `http://127.0.0.1:5000/reports/..%2ftemplates%2fbase.html`
  - `curl --path-as-is -b "polonium_session=<token>" "http://127.0.0.1:5000/reports/../app.py"`
  - System files: add more `..%2f` segments — the number needed depends on where you unzipped the project (e.g. `..%2f..%2f..%2f..%2f..%2fetc%2fpasswd` on Linux/macOS).
- **Video ideas:** source-code disclosure → finding the reset pepper and `SECRET_KEY`; encoding tricks; how `os.path.realpath` + prefix checks (or `send_from_directory`) fix it.
- **Fix:** `werkzeug.utils.safe_join` / `send_from_directory`, resolve and verify the final path stays inside the base directory, or serve files by opaque IDs.

### VULN #15 — Verbose errors / stack-trace disclosure

- **Where:** **Tools → Unit converter** (`/system/status`). Enter `abc` instead of a number.
- **Try:** the page prints a full Python traceback — file paths, line numbers, function names. (The exception is caught inside the route, so the server itself never crashes.)
- **Video ideas:** how error pages help attackers fingerprint the stack; reconnaissance value of paths and library names.
- **Fix:** log details server-side, show a generic error to users, set `DEBUG=False`.

### VULN #16 — Exposed diagnostics endpoint

- **Where:** `GET /system/debug` — **no authentication**.
- **Try:** open it. It returns the Flask `SECRET_KEY`, the reset-token pepper, the DB path, and **live session tokens** of logged-in users.
- **Video ideas:** the "forgotten debug endpoint" story (real-world equivalents: exposed Spring Actuator, Flask/Werkzeug console, `.env` and `.git` leaks); session-token theft by simply refreshing this page while another browser is logged in (paste a leaked `polonium_session` into your cookies to become that user).
- **Fix:** remove from production, or protect with strong authentication and network restrictions; never expose secrets.

### VULN #17 — `robots.txt` information disclosure

- **Where:** `GET /robots.txt` lists `/admin`, `/system/debug`, `/system/status`, `/internal/metadata`, `/tools/url-preview`, … as "Disallow".
- **Try:** read it, then visit each path — `robots.txt` is a hint for crawlers, not an access control, and here it doubles as a map for attackers.
- **Video ideas:** content discovery workflow: robots.txt → forced browsing → wordlist fuzzing with `ffuf`/`gobuster` to see the same paths found without it.
- **Fix:** don't list sensitive paths; protect them with real authentication.

### VULN #18 — Missing security headers / clickjacking

- **Where:** every response lacks `Content-Security-Policy`, `X-Frame-Options` / `frame-ancestors`, `X-Content-Type-Options`, etc.
- **Try:** log in at `http://127.0.0.1:5000`, then open **`http://127.0.0.1:5000/static/clickjack_demo.html`** in the same browser. The dashboard loads inside an iframe under a fake "Claim your reward" button. Also inspect response headers with `curl -I`.
- **Video ideas:** header audit with browser DevTools / securityheaders-style checklists; clickjacking proof of concept.
- **Fix:** `Content-Security-Policy: frame-ancestors 'none'`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, strict CSP.

### Bonus teaching points (not separate bugs in code)

- **Predictable password pattern** across all seeded accounts (`<Role>#Polonium2026!`) — a realistic policy failure that makes guessing and credential stuffing easier.
- **Hardcoded secrets in source** (`SECRET_KEY`, `RESET_SECRET`) — discoverable via path traversal (#14) and leaked by #16.
- **UI hiding as "security"** — the Admin link and IDs are hidden from the UI, but the endpoints still work.

---

## 8. Attack chains for longer videos

1. **robots.txt → debug leak → admin takeover** — `/robots.txt` (#17) → `/system/debug` (#16) → compute the admin's reset token (#5) → reset password → log in as admin.
2. **SQLi → everything** — `' OR 1=1 --` (#1) logs in as admin → `/profile/<id>` (#7) and `/tickets/<id>` (#8) for secrets → `/admin` hashes (#6).
3. **Stored XSS → session hijack** — post a payload on ticket 104 (#11) → admin views the ticket in another browser → `document.cookie` (#4) leaks `polonium_session` → replay it.
4. **Low-priv → admin with one cookie** — log in as the intern → forge `role_hint=admin` (#9) → dump the user table → crack MD5 hashes (#6).
5. **SSRF + traversal recon** — read `app.py` via #14 → learn about `/internal/metadata` → reach it via SSRF (#13).
6. **Enumerate → brute-force** — enumerate valid emails (#2) → brute-force with no lockout (#3).

---

## 9. Recommended tooling

- **Browser DevTools** (Network, Application → Cookies, Console)
- **Burp Suite Community** (Proxy, Repeater, Intruder) or **OWASP ZAP**
- **curl** (use `--path-as-is`, `-b` for cookies, `-i` for headers)
- **sqlmap** (against `http://127.0.0.1:5000/login` — local only)
- **ffuf / gobuster** (content discovery), **hashcat / John the Ripper** (MD5 cracking)
- **hydra** (login brute-force against the local form)

---

## 10. Project structure

```
polonium_lab/
├── app.py                      # Flask app: routes, SQLite seeding, ALL intentional vulnerabilities
├── requirements.txt            # Flask + requests (pinned)
├── README.md                   # This file
├── polonium_lab.db             # (auto-created at startup; rebuilt every run)
├── reports/                    # Sample reports used by the path-traversal demo (auto-created)
│   ├── Q3_Pentest_Summary.txt
│   ├── Incident_Report_2026.txt
│   └── Vendor_Security_Review.txt
├── static/
│   ├── style.css               # Dark cybersecurity theme
│   └── clickjack_demo.html     # Bonus clickjacking proof-of-concept page (VULN #18)
└── templates/
    ├── base.html               # Layout, brand mark (Po/84), nav, disclaimer banner, footer
    ├── login.html              # Sign-in (VULN #1, #2, #3)
    ├── recovery.html           # Account recovery (VULN #2, #5)
    ├── reset.html              # Password reset via token (VULN #5)
    ├── dashboard.html          # Post-login overview
    ├── profile.html            # Profile + notes (VULN #7)
    ├── tickets_list.html       # "My tickets" list
    ├── ticket_detail.html      # Ticket view + comments (VULN #8, #11)
    ├── search.html             # Knowledge-base search (VULN #10)
    ├── reports_list.html       # Reports library
    ├── report_view.html        # File viewer (VULN #14)
    ├── tools_url_preview.html  # URL preview tool (VULN #13)
    ├── tools_convert.html      # Unit converter (VULN #15)
    ├── admin.html              # Admin console (VULN #9, shows #6 hashes)
    ├── preview.html            # Product preview page
    └── error.html              # Branded 403/404 page
```

### Route map

| Route | Auth | Notes |
|---|---|---|
| `GET /` | public | Login page (redirects to dashboard if signed in) |
| `POST /login`, `POST /logout` | public | VULN #1–4, #9 (cookie setup) |
| `GET/POST /account/recovery` | public | VULN #2, #5 |
| `GET/POST /account/reset/<token>` | public (token) | VULN #5 |
| `GET /dashboard` | login | |
| `GET /profile/<id>`, `POST /profile/<id>/notes` | login | VULN #7 |
| `GET /tickets`, `GET /tickets/<id>`, `POST /tickets/<id>/comment` | login | VULN #8, #11 |
| `GET /search?q=` | login | VULN #10 |
| `GET /reports`, `GET /reports/<path>` | login | VULN #14 |
| `GET/POST /tools/url-preview` | login | VULN #13 |
| `GET/POST /system/status` | login | VULN #15 |
| `GET /admin` | login + forged-able cookie | VULN #9 |
| `GET /system/debug` | **none** | VULN #16 |
| `GET /internal/metadata` | **none** | Fictional internal service (SSRF target) |
| `GET /go?to=` | none | VULN #12 |
| `GET /robots.txt` | none | VULN #17 |
| `GET /health`, `GET /internal-preview` | none / login | Utility pages |

---

## 11. Resetting the lab, troubleshooting & FAQ

**Reset to a clean state:** stop the app (`Ctrl+C`) and start it again. Users, passwords, notes, tickets, comments, and sessions are all rebuilt.

**"Address already in use" on port 5000** (common on macOS, where AirPlay uses 5000): change the port in the last line of `app.py` (`port=5000` → e.g. `5001`) — and update the SSRF example URLs and `static/clickjack_demo.html` to match — or run `flask --app app run --port 5001`.

**Browser says `/reports/../app.py` not found:** browsers collapse `../` before sending the request. Use `..%2f` instead, or `curl --path-as-is`.

**Browser shows an old session after a restart:** sessions live in memory, so a restart invalidates them. Sign in again (clear cookies if needed).

**The "Help center" link goes to a non-existent site:** that is intentional — it demonstrates the open redirect (#12) and points at a fictional `docs.polonium.lab`.

**Can I add my own vulnerabilities?** Absolutely — fork the project, mark new bugs with an `INTENTIONAL VULN` comment, and add them to the catalog above.

**Why is the app bound to 127.0.0.1?** So that nothing else on your network can reach a deliberately vulnerable service. Please keep it that way.

---

## 12. Safety notice

- This software is **deliberately insecure**. Do not deploy it on a public host, a shared network, a cloud VM with open ports, or any machine that holds real data.
- Do not change `host="127.0.0.1"` to `0.0.0.0` unless you are inside a fully isolated, firewalled lab network that you control.
- All data is fictional. Do not enter real credentials or personal data.
- Use these techniques **only** against systems you own or have explicit written authorization to test.
- The author and contributors accept no responsibility for misuse.

**Happy (ethical) hacking!** — *Mr.HackerCharlie* · [YouTube](https://youtube.com/@Mr.HackerCharlie) · [Discord](https://discord.gg/rbCmYGg2rd)
