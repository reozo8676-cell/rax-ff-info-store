import os
import re
import sqlite3
import secrets
from functools import wraps
from datetime import datetime, timezone

from flask import Flask, request, redirect, url_for, session, flash, render_template_string
from werkzeug.security import generate_password_hash, check_password_hash

APP_NAME = "RAX FF INFO STORE"
SUPPORT_PHONE = "9046092489"
SUPPORT_WHATSAPP = "919046092489"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "rax.db")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-local-secret-key")

# Single admin requested by the owner.
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "rabi.jana.co@gmail.com").strip().lower()
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "8670226890")


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def init_db():
    conn = db()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      email TEXT UNIQUE NOT NULL,
      password_hash TEXT NOT NULL,
      credits INTEGER NOT NULL DEFAULT 0,
      role TEXT NOT NULL DEFAULT 'user',
      status TEXT NOT NULL DEFAULT 'active',
      joined_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS credit_history(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id INTEGER NOT NULL,
      action TEXT NOT NULL,
      amount INTEGER NOT NULL,
      old_credits INTEGER NOT NULL,
      new_credits INTEGER NOT NULL,
      reason TEXT NOT NULL,
      created_at TEXT NOT NULL
    );
    """)

    # Make the requested account the ONLY admin.
    conn.execute(
        "UPDATE users SET role='user' WHERE LOWER(email)<>? AND role='admin'",
        (ADMIN_EMAIL,)
    )

    admin = conn.execute(
        "SELECT id FROM users WHERE LOWER(email)=?",
        (ADMIN_EMAIL,)
    ).fetchone()

    if admin:
        conn.execute(
            """UPDATE users
               SET password_hash=?, role='admin', status='active', credits=999999
               WHERE id=?""",
            (generate_password_hash(ADMIN_PASSWORD), admin["id"])
        )
    else:
        conn.execute(
            """INSERT INTO users
               (email,password_hash,credits,role,status,joined_at)
               VALUES(?,?,?,?,?,?)""",
            (ADMIN_EMAIL, generate_password_hash(ADMIN_PASSWORD), 999999,
             "admin", "active", now())
        )

    conn.commit()
    conn.close()


def me():
    uid = session.get("uid")
    if not uid:
        return None
    conn = db()
    user = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    conn.close()
    return user


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = me()
        if not user:
            return redirect(url_for("login"))
        if user["status"] != "active":
            session.clear()
            flash("Account suspended hai.", "error")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = me()
        if not user:
            return redirect(url_for("login"))
        if user["role"] != "admin":
            return "Access denied", 403
        return fn(*args, **kwargs)
    return wrapper


def csrf():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(24)
    return session["csrf"]


def csrf_ok():
    return request.form.get("csrf") == session.get("csrf")


app.jinja_env.globals["csrf"] = csrf


def code6():
    return f"{secrets.randbelow(1000000):06d}"


def spend(uid, reason):
    conn = db()
    user = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not user:
        conn.close()
        return False
    if user["role"] == "admin":
        conn.close()
        return True
    if user["credits"] < 1:
        conn.close()
        return False

    old = user["credits"]
    new = old - 1
    conn.execute("UPDATE users SET credits=? WHERE id=?", (new, uid))
    conn.execute(
        """INSERT INTO credit_history
           (user_id,action,amount,old_credits,new_credits,reason,created_at)
           VALUES(?,?,?,?,?,?,?)""",
        (uid, "debit", 1, old, new, reason, now())
    )
    conn.commit()
    conn.close()
    return True


CSS = r'''
*{box-sizing:border-box}
:root{--bg:#020711;--panel:#091322;--panel2:#0d192b;--line:#223452;--muted:#91a0b7;--cyan:#00cfff;--green:#00d39f;--orange:#ffad00;--red:#ff5261}
body{margin:0;background:radial-gradient(circle at top,#0b1729 0,#020711 48%);color:#fff;font-family:Arial,Helvetica,sans-serif;min-height:100vh}
a{color:inherit}
.nav{position:sticky;top:0;z-index:10;background:rgba(5,11,22,.97);border-bottom:1px solid #1a2a42;box-shadow:0 5px 22px #0006}
.nav-inner{max-width:1050px;margin:auto;padding:7px 12px;display:flex;align-items:center;justify-content:space-between;gap:10px}
.logo{display:flex;align-items:center;gap:10px;color:var(--cyan);font-weight:900;font-size:18px;line-height:1.05;text-decoration:none}
.badge{width:42px;height:42px;border-radius:12px;background:#211707;border:1px solid #8b5a08;display:grid;place-items:center;color:#ffae00;font-weight:900;flex:0 0 auto}
.nav-links{display:flex;align-items:center;justify-content:flex-end;gap:7px;flex-wrap:nowrap}
.nav-link,.nav-btn{display:inline-flex;align-items:center;justify-content:center;min-height:35px;padding:7px 11px;border:1px solid #2a3b59;border-radius:10px;background:#0b1627;color:#dce7f7;text-decoration:none;font-size:13px;font-weight:800;transition:.15s ease}
.nav-link:hover,.nav-btn:hover{transform:translateY(-1px);border-color:#00bfe9;background:#102139;box-shadow:0 0 0 2px #00bfe91a}
.nav-btn{cursor:pointer;font-family:inherit}
.nav-home{border-color:#23647a}.nav-tools{border-color:#4f3d16}.nav-admin{border-color:#315e8c}.nav-logout{border-color:#6c3037}
.wrap{max-width:720px;margin:8px auto;padding:6px}
.card{background:linear-gradient(180deg,#0c1728,#08111f);border:1px solid #1e304c;border-radius:16px;padding:13px;margin-bottom:9px;box-shadow:0 12px 35px #0005}
.hero{background:linear-gradient(135deg,#071b2a,#0d1627 55%,#211506);border-color:#31516d}
h1{font-size:26px;margin:0 0 9px}h2{font-size:20px;margin:0 0 9px}h3{font-size:16px;margin:0 0 7px}
.small{color:var(--muted);font-size:13px;line-height:1.55}.center{text-align:center}
label{display:block;color:#b9c5d7;font-size:14px;margin:8px 0 4px}
input,textarea{width:100%;background:#040a14;color:#fff;border:1px solid #2a3b59;border-radius:11px;padding:10px;outline:none;font:inherit}textarea{min-height:105px;resize:vertical}input:focus,textarea:focus{border-color:#00c79d;box-shadow:0 0 0 3px #00c79d18}
button,.btn{display:inline-flex;align-items:center;justify-content:center;border:0;border-radius:11px;padding:10px 12px;margin-top:8px;font-weight:900;text-align:center;text-decoration:none;cursor:pointer;font-family:inherit}
.full{width:100%}.green{background:var(--green);color:#001a14}.cyan{background:#00a9d8;color:#00131a}.orange{background:var(--orange);color:#201400}.red{background:#9f1720;color:#fff}.dark{background:#17253a;color:#fff;border:1px solid #2c3e5b}
.alert{padding:12px 13px;border-radius:11px;background:#132238;border:1px solid #24415f;margin-bottom:13px}.error{color:#ff808b;background:#2b0e14;border-color:#71303a}.success{color:#62e6bb;background:#082a20;border-color:#196b54}
.demo{padding:12px 14px;border-radius:12px;background:#261f06;border:1px solid #755b0b;color:#ffd85c;font-weight:900;text-align:center;margin-bottom:15px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:11px}.stat,.tool,.user{background:#07101d;border:1px solid #1c2e49;border-radius:14px;padding:15px}.stat strong{display:block;font-size:24px;margin-top:5px}.tool{margin-top:10px;transition:.15s ease}.tool:hover{transform:translateY(-2px);border-color:#315273}
.row{display:flex;align-items:center;justify-content:space-between;gap:12px}.pill{display:inline-block;padding:5px 9px;border-radius:20px;background:#073d35;color:#55e9bd;font-size:10px;font-weight:900}.blue{background:#07344a;color:#5ddcff}
.codebox{margin-top:16px;padding:20px;border:1px solid #00b894;background:#041b17;border-radius:14px;text-align:center}.code{font-size:38px;font-weight:900;letter-spacing:9px;margin:12px 0 17px}.copy-btn{background:#00a9d8;color:#00131a}
.loading{position:relative;opacity:.82;pointer-events:none}.loading::after{content:"";display:inline-block;width:15px;height:15px;margin-left:9px;border:2px solid #ffffff80;border-top-color:#fff;border-radius:50%;animation:spin .75s linear infinite}
.demo-loading{display:flex;align-items:center;justify-content:center;gap:12px;margin-top:10px;padding:11px 12px;border:1px solid #00b894;background:#041b17;border-radius:11px;color:#dffcf5}
.demo-loading[hidden]{display:none}
.demo-loading span{display:block;color:#91a0b7;font-size:12px;margin-top:2px}
.loading-spinner{width:24px;height:24px;border:3px solid #ffffff30;border-top-color:#00d39f;border-radius:50%;animation:spin .75s linear infinite;flex:0 0 auto}
@keyframes spin{to{transform:rotate(360deg)}}
.support-actions{display:grid;grid-template-columns:1fr 1fr;gap:10px}.support-actions a{font-weight:900}
.inline{display:flex;gap:9px;align-items:center}.inline input{margin:0;flex:1}.table-wrap{overflow-x:auto}table{width:100%;border-collapse:collapse}th,td{border-bottom:1px solid #1b2a42;padding:11px 9px;text-align:left;font-size:13px}th{color:#9fb0c9}
footer{text-align:center;color:#526077;padding:24px 14px 35px;font-size:12px}
@media(max-width:650px){
.nav-inner{align-items:center;flex-direction:row;gap:7px;padding:6px 9px}
.logo{font-size:15px;min-width:0}
.logo .badge{width:36px;height:36px;border-radius:10px}
.nav-links{width:auto;max-width:55%;justify-content:flex-end;overflow-x:auto;scrollbar-width:none;padding-bottom:1px}
.nav-links::-webkit-scrollbar{display:none}
.nav-link,.nav-btn{flex:0 0 auto;white-space:nowrap;min-height:32px;padding:6px 9px}
.grid,.support-actions{grid-template-columns:1fr}
.wrap{padding:5px;margin-top:5px}
.card{padding:12px;border-radius:15px}
.auth-card{margin-top:4px}
.code{font-size:31px;letter-spacing:7px}
textarea{min-height:70px}
footer{padding:16px 10px 22px}
}
'''

BASE = r'''<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{{title}}</title><style>''' + CSS + r'''</style></head><body>
<nav class="nav"><div class="nav-inner">
<a class="logo" href="{{ url_for('dashboard') if me else url_for('login') }}"><span class="badge">FF</span><span>RAX FF INFO STORE</span></a>
<div class="nav-links">
{% if me %}
<a class="nav-link nav-home" href="{{ url_for('dashboard') }}">⌂ Home</a>
<a class="nav-link nav-tools" href="{{ url_for('tools') }}">⚙ Tools</a>
{% if me['role']=='admin' %}<a class="nav-link nav-admin" href="{{ url_for('admin') }}">♟ Admin</a>{% endif %}
<form method="POST" action="{{ url_for('logout') }}" style="display:inline"><input type="hidden" name="csrf" value="{{ csrf() }}"><button class="nav-btn nav-logout" type="submit">↪ Logout</button></form>
{% else %}<a class="nav-link" href="{{ url_for('login') }}">Login</a><a class="nav-link" href="{{ url_for('signup') }}">Signup</a>{% endif %}
</div></div></nav>
<div class="wrap">{% with ms=get_flashed_messages(with_categories=true) %}{% for cat,msg in ms %}<div class="alert {{cat}}">{{msg}}</div>{% endfor %}{% endwith %}{{content|safe}}</div>
<footer>RAX FF INFO STORE • Testing Portal</footer></body></html>'''


def page(content, title=APP_NAME):
    return render_template_string(BASE, content=content, title=title, me=me())


@app.route('/')
def index():
    return redirect(url_for('dashboard' if me() else 'login'))


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if me():
        return redirect('/dashboard')
    err = ''
    if request.method == 'POST':
        if not csrf_ok():
            return 'Invalid request', 400
        email = request.form.get('email', '').strip().lower()
        pw = request.form.get('password', '')
        if not re.fullmatch(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', email):
            err = 'Valid email enter karo.'
        elif len(pw) < 6:
            err = 'Password minimum 6 characters hona chahiye.'
        else:
            conn = db()
            try:
                cur = conn.execute(
                    'INSERT INTO users(email,password_hash,credits,role,status,joined_at) VALUES(?,?,?,?,?,?)',
                    (email, generate_password_hash(pw), 0, 'user', 'active', now())
                )
                user_id = cur.lastrowid
                conn.commit()
                conn.close()
                session.clear()
                session['uid'] = user_id
                session['csrf'] = secrets.token_urlsafe(24)
                flash('Account successfully create ho gaya. Welcome!', 'success')
                return redirect('/dashboard')
            except sqlite3.IntegrityError:
                conn.close()
                err = 'Ye email already registered hai.'

    alert = ('<div class="alert error">' + err + '</div>') if err else ''
    content = f'''<div class="card auth-card"><div class="center"><div class="badge" style="margin:auto">FF</div><h1>Create Account</h1><p class="small">RAX FF INFO STORE account create karo.</p></div>{alert}<form method="POST"><input type="hidden" name="csrf" value="{csrf()}"><label>Email</label><input type="email" name="email" placeholder="you@example.com" autocomplete="email" required><label>Password</label><div class="password-wrap"><input id="signup-password" type="password" name="password" minlength="6" placeholder="Minimum 6 characters" autocomplete="new-password" required><button type="button" class="password-toggle" aria-label="Show password" onclick="toggleSignupPassword()"><span id="signup-eye-open">&#128065;</span><span id="signup-eye-closed" style="display:none">&#128128;</span></button></div><button class="green full">CREATE ACCOUNT</button></form><p class="small center">Already account hai? <a href="/login">Login</a></p></div><script>function toggleSignupPassword(){{const i=document.getElementById('signup-password'),o=document.getElementById('signup-eye-open'),c=document.getElementById('signup-eye-closed');const show=i.type==="password";i.type=show?"text":"password";o.style.display=show?"none":"inline";c.style.display=show?"inline":"none";document.querySelector('.password-toggle').setAttribute('aria-label',show?"Hide password":"Show password")}}</script>'''
    return page(content, 'Signup')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if me():
        return redirect('/dashboard')
    err = ''
    if request.method == 'POST':
        if not csrf_ok():
            return 'Invalid request', 400
        email = request.form.get('email', '').strip().lower()
        pw = request.form.get('password', '')
        conn = db(); user = conn.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone(); conn.close()
        if user and check_password_hash(user['password_hash'], pw):
            if user['status'] != 'active':
                err = 'Account suspended hai.'
            else:
                session.clear(); session['uid'] = user['id']; session['csrf'] = secrets.token_urlsafe(24)
                return redirect('/dashboard')
        else:
            err = 'Email ya password incorrect hai.'

    content = f'''<div class="card auth-card"><div class="center"><div class="badge" style="margin:auto">FF</div><h1>RAX FF INFO STORE</h1><p class="small">Garena Free Fire Tools & Account Portal</p></div>{('<div class="alert error">'+err+'</div>') if err else ''}<form method="POST"><input type="hidden" name="csrf" value="{csrf()}"><label>Email Address</label><input type="email" name="email" placeholder="user@example.com" autocomplete="email" required><label>Password</label><div class="password-wrap"><input id="login-password" type="password" name="password" placeholder="Password" autocomplete="current-password" required><button type="button" class="password-toggle" aria-label="Show password" onclick="togglePassword()"><span id="eye-open">👁</span><span id="eye-closed" style="display:none">🙈</span></button></div><button class="green full">LOGIN</button></form><p class="small center">Don't have an account yet? <a href="/signup">Sign Up</a></p></div><script>function togglePassword(){{const i=document.getElementById('login-password'),o=document.getElementById('eye-open'),c=document.getElementById('eye-closed');const show=i.type==="password";i.type=show?"text":"password";o.style.display=show?"none":"inline";c.style.display=show?"inline":"none";document.querySelector('.password-toggle').setAttribute('aria-label',show?"Hide password":"Show password")}}</script>'''
    return page(content, 'Login')


@app.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return redirect('/login')


@app.route('/dashboard')
@login_required
def dashboard():
    user = me()
    content = f'''
    <div class="card hero"><h2>RAX FF INFO STORE</h2><p class="small">Garena Free Fire Tools & Account Services</p></div>
    <div class="card"><div class="small">ACCOUNT BALANCE</div><h1>{user['credits']} <span style="font-size:13px;color:#00d7ff">CREDITS</span></h1><div class="grid"><a class="btn green" href="/buy-credits">BUY CREDITS</a><a class="btn dark" href="/history">TRANSACTIONS</a></div></div>
    <div class="card"><h3>DIRECT CONTACT HELP & SUPPORT</h3><p class="small">Need help? Direct call ya WhatsApp support use karo.</p><div class="support-actions"><a class="btn green" href="tel:{SUPPORT_PHONE}">☎ CALL {SUPPORT_PHONE}</a><a class="btn dark" href="https://wa.me/{SUPPORT_WHATSAPP}" target="_blank" rel="noopener">◉ WHATSAPP</a></div></div>
    <div class="card"><h3>AVAILABLE TOOLS</h3>
      <div class="tool"><div class="row"><b>01 SSO Double Unsub OTP</b><span class="pill">1 CR</span></div><div class="small">Garena-style test mode • 6-digit test code</div><a class="btn green full" href="/otp">OPEN TOOL</a></div>
      <div class="tool"><div class="row"><b>02 Check Security Code</b><span class="pill">1 CR</span></div><div class="small">Garena-style test mode • 6-digit test code</div><a class="btn orange full" href="/security">OPEN TOOL</a></div>
    </div>'''
    return page(content, 'Dashboard')


@app.route('/tools')
@login_required
def tools():
    return redirect('/dashboard')


@app.route('/buy-credits')
@login_required
def buy():
    user = me()
    display_id = 1000 + int(user['id'])
    message = (f"Hello, I want to buy RAX FF INFO STORE credits.\n\n"
               f"My Registered Email: {user['email']}\n"
               f"My User ID: #{display_id}\n\n"
               "Please share payment details.")
    from urllib.parse import quote
    wa_url = f"https://wa.me/{SUPPORT_WHATSAPP}?text={quote(message)}"
    return page(f'''<div class="card buy-card"><div class="buy-title"><span class="wa-icon">◉</span><div><h2>BUY CREDITS</h2><p class="small">Choose credits and contact support on WhatsApp.</p></div></div><div class="credit-offer"><div><b>1 CREDIT — ₹99</b><div class="small">Payment details will be shared by admin.</div></div><span class="price">₹99</span></div><div class="whatsapp-box"><div class="wa-icon big">◉</div><h3>BUY VIA WHATSAPP</h3><p class="small">WhatsApp support: <b>{SUPPORT_PHONE}</b></p><div class="support-number">☎ {SUPPORT_PHONE}</div><a class="btn green full whatsapp-direct" href="{wa_url}" target="_blank" rel="noopener">◉ BUY CREDIT ON WHATSAPP DIRECT →</a><p class="small center">Your registered email and User ID will be included automatically.</p></div><a class="btn dark full" href="/dashboard">BACK TO HOME</a></div>''', 'Buy Credits')


@app.route('/history')
@login_required
def history():
    user = me(); conn = db()
        rows = conn.execute(
        """SELECT action, amount, old_credits, new_credits, reason, created_at
           FROM credit_history
           WHERE user_id=?
           ORDER BY id DESC""",
        (user["id"],)
    ).fetchall()
    conn.close()

    items = ""
    for row in rows:
        items += f"""
        <tr>
          <td>{row["action"]}</td>
          <td>{row["amount"]}</td>
          <td>{row["old_credits"]} → {row["new_credits"]}</td>
          <td>{row["reason"]}</td>
          <td>{row["created_at"]}</td>
        </tr>
        """

    if not items:
        items = """
        <tr>
          <td colspan="5" class="small">No transactions yet.</td>
        </tr>
        """

    content = f"""
    <div class="card">
      <h2>TRANSACTION HISTORY</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Action</th>
              <th>Amount</th>
              <th>Credits</th>
              <th>Reason</th>
              <th>Date</th>
            </tr>
          </thead>
          <tbody>{items}</tbody>
        </table>
      </div>
      <a class="btn dark full" href="/dashboard">BACK TO HOME</a>
    </div>
    """

    return page(content, "History")
