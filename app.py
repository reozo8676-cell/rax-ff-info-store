import os, re, sqlite3, secrets
from functools import wraps
from datetime import datetime, timezone
from urllib.parse import quote
from flask import Flask, request, redirect, url_for, session, flash, render_template_string
from werkzeug.security import generate_password_hash, check_password_hash

APP_NAME='RAX FF INFO STORE'
SUPPORT_PHONE='9046092489'
SUPPORT_WHATSAPP='919046092489'
BASE_DIR=os.path.dirname(os.path.abspath(__file__))
DB_PATH=os.path.join(BASE_DIR,'rax.db')
app=Flask(__name__)
app.secret_key=os.environ.get('SECRET_KEY','change-this-local-secret-key')
ADMIN_EMAIL=os.environ.get('ADMIN_EMAIL','rabi.jana.co@gmail.com').strip().lower()
ADMIN_PASSWORD=os.environ.get('ADMIN_PASSWORD','8670226890')

def db():
    c=sqlite3.connect(DB_PATH); c.row_factory=sqlite3.Row; return c

def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')

def init_db():
    c=db()
    c.executescript('''
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT,email TEXT UNIQUE NOT NULL,password_hash TEXT NOT NULL,credits INTEGER NOT NULL DEFAULT 0,role TEXT NOT NULL DEFAULT 'user',status TEXT NOT NULL DEFAULT 'active',joined_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS credit_history(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,action TEXT NOT NULL,amount INTEGER NOT NULL,old_credits INTEGER NOT NULL,new_credits INTEGER NOT NULL,reason TEXT NOT NULL,created_at TEXT NOT NULL);
''')
    c.execute("UPDATE users SET role='user' WHERE LOWER(email)<>? AND role='admin'",(ADMIN_EMAIL,))
    a=c.execute('SELECT id FROM users WHERE LOWER(email)=?',(ADMIN_EMAIL,)).fetchone()
    if a:
        c.execute("UPDATE users SET password_hash=?,role='admin',status='active',credits=999999 WHERE id=?",(generate_password_hash(ADMIN_PASSWORD),a['id']))
    else:
        c.execute('INSERT INTO users(email,password_hash,credits,role,status,joined_at) VALUES(?,?,?,?,?,?)',(ADMIN_EMAIL,generate_password_hash(ADMIN_PASSWORD),999999,'admin','active',now()))
    c.commit(); c.close()

def me():
    uid=session.get('uid')
    if not uid:return None
    c=db(); u=c.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone(); c.close(); return u

def login_required(f):
    @wraps(f)
    def w(*a,**kw):
        u=me()
        if not u:return redirect(url_for('login'))
        if u['status']!='active':session.clear();flash('Account suspended hai.','error');return redirect(url_for('login'))
        return f(*a,**kw)
    return w

def admin_required(f):
    @wraps(f)
    def w(*a,**kw):
        u=me()
        if not u:return redirect(url_for('login'))
        if u['role']!='admin':return 'Access denied',403
        return f(*a,**kw)
    return w

def csrf():
    if 'csrf' not in session:session['csrf']=secrets.token_urlsafe(24)
    return session['csrf']

def csrf_ok():return request.form.get('csrf')==session.get('csrf')
app.jinja_env.globals['csrf']=csrf

def code6():return f'{secrets.randbelow(1000000):06d}'

def spend(uid,reason):
    c=db();u=c.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone()
    if not u:c.close();return False
    if u['role']=='admin':c.close();return True
    if u['credits']<1:c.close();return False
    old=u['credits'];new=old-1
    c.execute('UPDATE users SET credits=? WHERE id=?',(new,uid))
    c.execute('INSERT INTO credit_history(user_id,action,amount,old_credits,new_credits,reason,created_at) VALUES(?,?,?,?,?,?,?)',(uid,'debit',1,old,new,reason,now()))
    c.commit();c.close();return True

def add_credits(uid,amount,reason):
    if amount<=0:return False
    c=db();u=c.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone()
    if not u:c.close();return False
    old=u['credits'];new=old+amount
    c.execute('UPDATE users SET credits=? WHERE id=?',(new,uid))
    c.execute('INSERT INTO credit_history(user_id,action,amount,old_credits,new_credits,reason,created_at) VALUES(?,?,?,?,?,?,?)',(uid,'credit',amount,old,new,reason,now()))
    c.commit();c.close();return True

CSS="""*{box-sizing:border-box}:root{--bg:#020711;--panel:#091322;--line:#223452;--muted:#91a0b7;--cyan:#00cfff;--green:#00d39f;--orange:#ffad00;--red:#ff5261}body{margin:0;background:radial-gradient(circle at top,#0b1729 0,#020711 48%);color:#fff;font-family:Arial,Helvetica,sans-serif;min-height:100vh}a{color:inherit}.nav{position:sticky;top:0;z-index:10;background:rgba(5,11,22,.97);border-bottom:1px solid #1a2a42;box-shadow:0 5px 22px #0006}.nav-inner{max-width:1050px;margin:auto;padding:7px 12px;display:flex;align-items:center;justify-content:space-between;gap:10px}.logo{display:flex;align-items:center;gap:10px;color:var(--cyan);font-weight:900;font-size:18px;line-height:1.05;text-decoration:none}.badge{width:42px;height:42px;border-radius:12px;background:#211707;border:1px solid #8b5a08;display:grid;place-items:center;color:#ffae00;font-weight:900}.nav-links{display:flex;align-items:center;gap:7px}.nav-link,.nav-btn{display:inline-flex;align-items:center;justify-content:center;min-height:35px;padding:7px 11px;border:1px solid #2a3b59;border-radius:10px;background:#0b1627;color:#dce7f7;text-decoration:none;font-size:13px;font-weight:800}.nav-btn{cursor:pointer;font-family:inherit}.nav-admin{border-color:#315e8c}.nav-logout{border-color:#6c3037}.wrap{max-width:720px;margin:8px auto;padding:6px}.card{background:linear-gradient(180deg,#0c1728,#08111f);border:1px solid #1e304c;border-radius:16px;padding:13px;margin-bottom:9px;box-shadow:0 12px 35px #0005}.hero{background:linear-gradient(135deg,#071b2a,#0d1627 55%,#211506);border-color:#31516d}h1{font-size:26px;margin:0 0 9px}h2{font-size:20px;margin:0 0 9px}h3{font-size:16px;margin:0 0 7px}.small{color:var(--muted);font-size:13px;line-height:1.55}.center{text-align:center}label{display:block;color:#b9c5d7;font-size:14px;margin:8px 0 4px}input,textarea{width:100%;background:#040a14;color:#fff;border:1px solid #2a3b59;border-radius:11px;padding:10px;outline:none;font:inherit}textarea{min-height:105px;resize:vertical}button,.btn{display:inline-flex;align-items:center;justify-content:center;border:0;border-radius:11px;padding:10px 12px;margin-top:8px;font-weight:900;text-align:center;text-decoration:none;cursor:pointer;font-family:inherit}.full{width:100%}.green{background:var(--green);color:#001a14}.orange{background:var(--orange);color:#201400}.red{background:#9f1720;color:#fff}.dark{background:#17253a;color:#fff;border:1px solid #2c3e5b}.alert{padding:12px 13px;border-radius:11px;background:#132238;border:1px solid #24415f;margin-bottom:13px}.error{color:#ff808b;background:#2b0e14;border-color:#71303a}.success{color:#62e6bb;background:#082a20;border-color:#196b54}.demo{padding:12px 14px;border-radius:12px;background:#261f06;border:1px solid #755b0b;color:#ffd85c;font-weight:900;text-align:center;margin-bottom:15px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:11px}.stat,.tool{background:#07101d;border:1px solid #1c2e49;border-radius:14px;padding:15px}.stat strong{display:block;font-size:24px;margin-top:5px}.tool{margin-top:10px}.row{display:flex;align-items:center;justify-content:space-between;gap:12px}.pill{display:inline-block;padding:5px 9px;border-radius:20px;background:#073d35;color:#55e9bd;font-size:10px;font-weight:900}.blue{background:#07344a;color:#5ddcff}.codebox{margin-top:16px;padding:20px;border:1px solid #00b894;background:#041b17;border-radius:14px;text-align:center}.code{font-size:38px;font-weight:900;letter-spacing:9px;margin:12px 0 17px}.copy-btn{background:#00a9d8;color:#00131a}.password-wrap{position:relative}.password-wrap input{padding-right:52px}.password-toggle{position:absolute;right:5px;top:0;margin:0;padding:8px 10px;background:transparent;color:#dce7f7}.support-actions{display:grid;grid-template-columns:1fr 1fr;gap:10px}.table-wrap{overflow-x:auto}table{width:100%;border-collapse:collapse}th,td{border-bottom:1px solid #1b2a42;padding:11px 9px;text-align:left;font-size:13px}th{color:#9fb0c9}.code-note{margin-top:13px;color:#91a0b7;text-align:center;line-height:1.5}footer{text-align:center;color:#526077;padding:24px 14px 35px;font-size:12px}@media(max-width:650px){.nav-inner{padding:6px 9px}.logo{font-size:15px}.badge{width:36px;height:36px}.nav-links{max-width:55%;overflow-x:auto}.nav-link,.nav-btn{white-space:nowrap;padding:6px 9px}.grid,.support-actions{grid-template-columns:1fr}.wrap{padding:5px}.card{padding:12px}.code{font-size:31px;letter-spacing:7px}.admin-action{grid-template-columns:1fr}}"""

BASE="""<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>{{title}}</title><style>"""+CSS+"""</style></head><body><nav class='nav'><div class='nav-inner'><a class='logo' href="{{ url_for('dashboard') if me else url_for('login') }}"><span class='badge'>FF</span><span>RAX FF INFO STORE</span></a><div class='nav-links'>{% if me %}<a class='nav-link' href="{{url_for('dashboard')}}">⌂ Home</a><a class='nav-link' href="{{url_for('tools')}}">⚙ Tools</a>{% if me['role']=='admin' %}<a class='nav-link nav-admin' href="{{url_for('admin')}}">♟ Admin</a>{% endif %}<form method='POST' action="{{url_for('logout')}}" style='display:inline'><input type='hidden' name='csrf' value='{{csrf()}}'><button class='nav-btn nav-logout'>↪ Logout</button></form>{% else %}<a class='nav-link' href="{{url_for('login')}}">Login</a><a class='nav-link' href="{{url_for('signup')}}">Signup</a>{% endif %}</div></div></nav><div class='wrap'>{% with ms=get_flashed_messages(with_categories=true) %}{% for cat,msg in ms %}<div class='alert {{cat}}'>{{msg}}</div>{% endfor %}{% endwith %}{{content|safe}}</div><footer>RAX FF INFO STORE • Local Testing Portal</footer></body></html>"""

def page(content,title=APP_NAME):return render_template_string(BASE,content=content,title=title,me=me())

@app.route('/')
def index():return redirect(url_for('dashboard' if me() else 'login'))

@app.route('/signup',methods=['GET','POST'])
def signup():
    if me():return redirect('/dashboard')
    err=''
    if request.method=='POST':
        if not csrf_ok():return 'Invalid request',400
        email=request.form.get('email','').strip().lower();pw=request.form.get('password','')
        if not re.fullmatch(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}',email):err='Valid email enter karo.'
        elif len(pw)<6:err='Password minimum 6 characters hona chahiye.'
        else:
            c=db()
            try:
                cur=c.execute('INSERT INTO users(email,password_hash,credits,role,status,joined_at) VALUES(?,?,?,?,?,?)',(email,generate_password_hash(pw),0,'user','active',now()));uid=cur.lastrowid;c.commit();c.close();session.clear();session['uid']=uid;session['csrf']=secrets.token_urlsafe(24);flash('Account successfully create ho gaya. Welcome!','success');return redirect('/dashboard')
            except sqlite3.IntegrityError:c.close();err='Ye email already registered hai.'
    content=f'''<div class="card"><div class="center"><div class="badge" style="margin:auto">FF</div><h1>Create Account</h1><p class="small">RAX FF INFO STORE account create karo.</p></div>{('<div class="alert error">'+err+'</div>') if err else ''}<form method="POST"><input type="hidden" name="csrf" value="{csrf()}"><label>Email</label><input type="email" name="email" placeholder="you@example.com" required><label>Password</label><div class="password-wrap"><input id="sp" type="password" name="password" minlength="6" required><button type="button" class="password-toggle" onclick="document.getElementById('sp').type=document.getElementById('sp').type==='password'?'text':'password'">👁</button></div><button class="green full">CREATE ACCOUNT</button></form><p class="small center">Already account hai? <a href="/login">Login</a></p></div>'''
    return page(content,'Signup')

@app.route('/login',methods=['GET','POST'])
def login():
    if me():return redirect('/dashboard')
    err=''
    if request.method=='POST':
        if not csrf_ok():return 'Invalid request',400
        email=request.form.get('email','').strip().lower();pw=request.form.get('password','')
        c=db();u=c.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone();c.close()
        if u and check_password_hash(u['password_hash'],pw):
            if u['status']!='active':err='Account suspended hai.'
            else:session.clear();session['uid']=u['id'];session['csrf']=secrets.token_urlsafe(24);return redirect('/dashboard')
        else:err='Email ya password incorrect hai.'
    content=f'''<div class="card"><div class="center"><div class="badge" style="margin:auto">FF</div><h1>RAX FF INFO STORE</h1><p class="small">Garena Free Fire Tools & Account Portal</p></div>{('<div class="alert error">'+err+'</div>') if err else ''}<form method="POST"><input type="hidden" name="csrf" value="{csrf()}"><label>Email Address</label><input type="email" name="email" placeholder="user@example.com" required><label>Password</label><input type="password" name="password" placeholder="Password" required><button class="green full">LOGIN</button></form><p class="small center">Don't have an account yet? <a href="/signup">Sign Up</a></p></div>'''
    return page(content,'Login')

@app.route('/logout',methods=['POST'])
def logout():session.clear();return redirect('/login')

@app.route('/dashboard')
@login_required
def dashboard():
    u=me();content=f'''<div class="card hero"><h2>RAX FF INFO STORE</h2><p class="small">Garena Free Fire Tools & Account Services</p></div><div class="card"><div class="small">ACCOUNT BALANCE</div><h1>{u['credits']} <span style="font-size:13px;color:#00d7ff">CREDITS</span></h1><div class="grid"><a class="btn green" href="/buy-credits">BUY CREDITS</a><a class="btn dark" href="/history">TRANSACTIONS</a></div></div><div class="card"><h3>DIRECT CONTACT HELP & SUPPORT</h3><p class="small">Need help? Direct call ya WhatsApp support use karo.</p><div class="support-actions"><a class="btn green" href="tel:{SUPPORT_PHONE}">☎ CALL {SUPPORT_PHONE}</a><a class="btn dark" href="https://wa.me/{SUPPORT_WHATSAPP}" target="_blank">◉ WHATSAPP</a></div></div><div class="card"><h3>AVAILABLE TOOLS</h3><div class="tool"><div class="row"><b>01 SSO Double Unsub OTP</b><span class="pill">1 CR</span></div><div class="small">Local testing mode • random 6-digit test code</div><a class="btn green full" href="/otp">OPEN TOOL</a></div><div class="tool"><div class="row"><b>02 Check Security Code</b><span class="pill">1 CR</span></div><div class="small">Local testing mode • random 6-digit test code</div><a class="btn orange full" href="/security">OPEN TOOL</a></div></div>''';return page(content,'Dashboard')

@app.route('/tools')
@login_required
def tools():return redirect('/dashboard')

@app.route('/buy-credits')
@login_required
def buy():
    u=me();msg=f"Hello, I want to buy RAX FF INFO STORE credits.\n\nMy Registered Email: {u['email']}\nMy User ID: #{1000+u['id']}\n\nPlease share payment details.";wa=f'https://wa.me/{SUPPORT_WHATSAPP}?text={quote(msg)}'
    content=f'''<div class="card"><h2>BUY CREDITS</h2><p class="small">Choose credits and contact support on WhatsApp.</p><div class="tool"><div class="row"><b>1 CREDIT — ₹99</b><span class="pill">₹99</span></div><div class="small">Payment details will be shared by admin.</div></div><div class="tool"><h3>BUY VIA WHATSAPP</h3><p class="small">WhatsApp support: <b>{SUPPORT_PHONE}</b></p><a class="btn green full" href="{wa}" target="_blank">◉ BUY CREDIT ON WHATSAPP DIRECT →</a></div><a class="btn dark full" href="/dashboard">BACK TO HOME</a></div>''';return page(content,'Buy Credits')

@app.route('/history')
@login_required
def history():
    u=me();c=db();rows=c.execute('SELECT action,amount,old_credits,new_credits,reason,created_at FROM credit_history WHERE user_id=? ORDER BY id DESC',(u['id'],)).fetchall();c.close();items=''.join(f'<tr><td>{r["action"].upper()}</td><td>{r["amount"]}</td><td>{r["old_credits"]} → {r["new_credits"]}</td><td>{r["reason"]}</td><td>{r["created_at"]}</td></tr>' for r in rows) or '<tr><td colspan="5" class="small center">No transactions yet.</td></tr>'
    content=f'''<div class="card"><h2>TRANSACTION HISTORY</h2><div class="table-wrap"><table><thead><tr><th>Action</th><th>Amount</th><th>Credits</th><th>Reason</th><th>Date</th></tr></thead><tbody>{items}</tbody></table></div><a class="btn dark full" href="/dashboard">BACK TO HOME</a></div>''';return page(content,'Transaction History')

@app.route('/otp',methods=['GET','POST'])
@login_required
def otp():
    u=me();result=None;error=None
    if request.method=='POST':
        if not csrf_ok():return 'Invalid request',400
        target=request.form.get('target','').strip()
        if not target:error='Target Gmail ID enter karo.'
        elif not spend(u['id'],'Local test OTP tool'):error='1 credit required hai.'
        else:result=code6()
    result_html=f'''<div class="codebox"><div class="small">LOCAL RANDOM 6-DIGIT TEST CODE</div><div class="code">{result}</div><button class="copy-btn full" type="button" onclick="navigator.clipboard.writeText('{result}').then(()=>alert('Code copied'))">COPY CODE</button></div><p class="code-note">Local random code only. No real service was contacted.</p>''' if result else ''
    content=f'''<div class="card"><h1 class="center">01 SSO DOUBLE UNSUB OTP</h1><p class="small center">1 Credit Required</p><div class="demo">LOCAL TESTING MODE<br>No real Gmail, OTP, token or security service is contacted.</div>{('<div class="alert error">'+error+'</div>') if error else ''}<form method="POST"><input type="hidden" name="csrf" value="{csrf()}"><label>Target Gmail ID</label><input type="email" name="target" placeholder="target@example.com" required><button class="green full">GENERATE LOCAL TEST CODE (1 CREDIT)</button></form>{result_html}<a class="btn dark full" href="/dashboard">BACK TO TOOLS</a></div>''';return page(content,'SSO Double Unsub OTP')

@app.route('/security',methods=['GET','POST'])
@login_required
def security():
    u=me();result=None;error=None
    if request.method=='POST':
        if not csrf_ok():return 'Invalid request',400
        val=request.form.get('test_value','').strip()
        if not val:error='Test value enter karo.'
        elif not spend(u['id'],'Local security-code test tool'):error='1 credit required hai.'
        else:result=code6()
    result_html=f'''<div class="codebox"><div class="small">LOCAL RANDOM 6-DIGIT TEST CODE</div><div class="code">{result}</div><button class="copy-btn full" type="button" onclick="navigator.clipboard.writeText('{result}').then(()=>alert('Code copied'))">COPY CODE</button></div><p class="code-note">Local random code only. No real service was contacted.</p>''' if result else ''
    content=f'''<div class="card"><h1 class="center">02 CHECK SECURITY CODE</h1><p class="small center">1 Credit Required</p><div class="demo">LOCAL TESTING MODE<br>No real Gmail, OTP, token or security service is contacted.</div>{('<div class="alert error">'+error+'</div>') if error else ''}<form method="POST"><input type="hidden" name="csrf" value="{csrf()}"><label>Test Access Value</label><textarea name="test_value" placeholder="Paste a test value here..." required></textarea><button class="orange full">GENERATE LOCAL TEST RESULT (1 CREDIT)</button></form>{result_html}<a class="btn dark full" href="/dashboard">BACK TO TOOLS</a></div>''';return page(content,'Check Security Code')

@app.route('/admin',methods=['GET','POST'])
@admin_required
def admin():
    if request.method=='POST':
        if not csrf_ok():return 'Invalid request',400
        action=request.form.get('action','')
        try:uid=int(request.form.get('user_id','0'))
        except ValueError:uid=0
        if action=='add':
            try:amount=int(request.form.get('amount','0'))
            except ValueError:amount=0
            if amount<=0:flash('Valid credit amount enter karo.','error')
            elif add_credits(uid,amount,'Admin added credits'):flash(f'{amount} credits add ho gaye.','success')
            else:flash('User not found.','er
