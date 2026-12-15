"""M1–M3: local Flask UI, session authentication, validation."""
import hmac
import importlib.metadata
import json
import logging
import secrets
import sqlite3
import sys
import time
from datetime import timedelta
from functools import wraps
from pathlib import Path
from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash
from .router import CATEGORIES
from .store import Store, PermissionDenied, initialize

def create_app(instance=None, testing=False):
    folder = Path(instance or Path(__file__).resolve().parents[2] / 'instance').resolve()
    folder.mkdir(parents=True, exist_ok=True)
    secret_path = folder / 'session.key'
    if not secret_path.exists():
        secret_path.write_text(secrets.token_hex(32))
        secret_path.chmod(0o600)
    app = Flask(__name__, instance_path=str(folder))
    app.config.update(SECRET_KEY=secret_path.read_text().strip(), TESTING=testing,
                      MAX_CONTENT_LENGTH=16 * 1024, SESSION_COOKIE_HTTPONLY=True,
                      SESSION_COOKIE_SAMESITE='Strict', PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
                      TRUSTED_HOSTS=['127.0.0.1', 'localhost'])
    store = Store(folder / 'routing.sqlite')
    passwords = initialize(store.path)
    if passwords:
        target = folder / 'demo_credentials.txt'
        target.write_text('LOCAL SYNTHETIC DEMO ONLY\n' + '\n'.join(f'{k}: {v}' for k, v in passwords.items()))
        target.chmod(0o600)
    app.extensions['store'] = store
    log = logging.getLogger(f'routing-security-{folder}')
    log.setLevel(logging.INFO)
    if not log.handlers:
        handler = logging.FileHandler(folder / 'security.log', encoding='utf-8')
        handler.setFormatter(logging.Formatter('%(asctime)s %(message)s'))
        log.addHandler(handler)
        (folder / 'security.log').chmod(0o600)
    def security(event):
        log.info(json.dumps({'event': event, 'actor': session.get('user', 'anonymous'), 'path': request.path}))
    def token():
        if 'csrf' not in session:
            session['csrf'] = secrets.token_hex(24)
        return session['csrf']
    app.jinja_env.globals.update(csrf_token=token, categories=CATEGORIES)
    @app.before_request
    def identify():
        g.user = None
        if session.get('user'):
            rows = store.read('SELECT id,role,technician_id,nonce FROM account WHERE id=?', (session['user'],))
            if rows and hmac.compare_digest(rows[0]['nonce'], session.get('nonce', '')):
                g.user = rows[0]
            else:
                session.clear()
        if request.method == 'POST':
            supplied = request.form.get('csrf', '')
            if not supplied or not hmac.compare_digest(session.get('csrf', ''), supplied):
                security('csrf_rejected')
                abort(403)
    @app.after_request
    def headers(response):
        response.headers['Cache-Control'] = 'no-store'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Content-Security-Policy'] = "default-src 'self'; style-src 'self'; img-src 'self' data:; frame-ancestors 'none'; form-action 'self'; base-uri 'self'"
        return response
    def authorized(role=None):
        def deco(fn):
            @wraps(fn)
            def wrapped(*args, **kwargs):
                if not g.user:
                    security('login_required')
                    return redirect(url_for('login'))
                if role and g.user['role'] != role:
                    security('role_denied')
                    abort(403)
                return fn(*args, **kwargs)
            return wrapped
        return deco
    @app.errorhandler(403)
    def forbidden(error):
        return render_template('error.html', title='Access denied', message='Your account is not allowed to perform this action.'), 403
    @app.errorhandler(404)
    def not_found(error):
        return render_template('error.html', title='Not found', message='This item does not exist or is not available to your account.'), 404
    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if request.method == 'POST':
            username = request.form.get('username', '').strip()[:64]
            password = request.form.get('password', '')[:256]
            key = username + '|' + (request.remote_addr or '')
            with store.write() as con:
                attempt = con.execute('SELECT * FROM login_attempt WHERE key=?', (key,)).fetchone()
                locked = attempt and attempt['until'] > time.time()
                account = con.execute('SELECT * FROM account WHERE id=?', (username,)).fetchone()
                valid = not locked and account and check_password_hash(account['password_hash'], password)
                if valid:
                    nonce = secrets.token_hex(16)
                    con.execute('UPDATE account SET nonce=? WHERE id=?', (nonce, username))
                    con.execute('DELETE FROM login_attempt WHERE key=?', (key,))
                elif not locked:
                    count = (attempt['failures'] if attempt and attempt['until'] == 0 else 0) + 1
                    until = time.time() + 60 if count >= 5 else 0
                    con.execute('INSERT OR REPLACE INTO login_attempt VALUES(?,?,?)', (key, count, until))
            if valid:
                session.clear()
                session.update(user=username, nonce=nonce)
                session.permanent = True
                return redirect(url_for('dashboard'))
            security('login_failed_or_throttled')
            flash('Login failed. After five failures, wait one minute before trying again.', 'error')
        return render_template('login.html')
    @app.post('/logout')
    @authorized()
    def logout():
        with store.write() as con:
            con.execute('UPDATE account SET nonce=? WHERE id=?', (secrets.token_hex(16), g.user['id']))
        session.clear()
        return redirect(url_for('login'))
    @app.get('/')
    @authorized()
    def dashboard():
        if g.user['role'] == 'coordinator':
            tickets = store.read('SELECT * FROM ticket ORDER BY created DESC,id DESC')
            techs = store.snapshot()
        else:
            tickets = store.read('SELECT * FROM ticket WHERE assignee=? ORDER BY created DESC,id DESC', (g.user['technician_id'],))
            techs = []
        return render_template('dashboard.html', tickets=tickets, techs=techs,
                               assigned=sum(t['status'] == 'assigned' for t in tickets),
                               review=sum(t['status'] == 'review' for t in tickets))
    @app.post('/tickets')
    @authorized('coordinator')
    def new_ticket():
        try:
            ticket = store.create(g.user['id'], request.form.get('ticket_id', '').strip(), request.form.get('category'), request.form.get('rule', 'workload'))
            flash(f"{ticket['id']} saved with its explanation and audit entry.", 'success')
            return redirect(url_for('ticket_detail', ticket_id=ticket['id']))
        except (ValueError, sqlite3.Error):
            security('ticket_rejected_or_failed')
            flash('Request not saved. Check the ID, category and rule, or retry if the database is busy.', 'error')
            return redirect(url_for('dashboard'))
    @app.get('/tickets/<ticket_id>')
    @authorized()
    def ticket_detail(ticket_id):
        rows = store.read('SELECT * FROM ticket WHERE id=?', (ticket_id,))
        if not rows:
            abort(404)
        ticket = rows[0]
        if g.user['role'] != 'coordinator' and ticket['assignee'] != g.user['technician_id']:
            security('cross_account_denied')
            abort(403)
        history = store.read('SELECT * FROM audit WHERE ticket_id=? ORDER BY id', (ticket_id,))
        eligible = [t for t in store.snapshot() if t['on_duty'] and ticket['category'] in t['categories']] if g.user['role'] == 'coordinator' else []
        return render_template('ticket.html', ticket=ticket, history=history, eligible=eligible)
    @app.post('/tickets/<ticket_id>/reassign')
    @authorized('coordinator')
    def reassign(ticket_id):
        try:
            store.reassign(g.user['id'], ticket_id, request.form.get('technician'), request.form.get('reason', ''))
            flash('Assignment and audit entry committed together.', 'success')
        except (ValueError, sqlite3.Error):
            security('reassignment_rejected_or_failed')
            flash('Change not saved. Choose a qualified, on-duty technician and provide a 5–240 character reason.', 'error')
        return redirect(url_for('ticket_detail', ticket_id=ticket_id))
    @app.post('/duty/<technician>')
    @authorized('coordinator')
    def duty(technician):
        try:
            store.duty(g.user['id'], technician, request.form.get('on_duty') == '1')
            flash(f'Synthetic duty state updated for {technician}.', 'success')
        except (ValueError, sqlite3.Error):
            security('duty_rejected_or_failed')
            flash('Duty change not saved.', 'error')
        return redirect(url_for('dashboard'))
    @app.get('/architecture')
    @authorized('coordinator')
    def architecture():
        return render_template('architecture.html')
    @app.get('/environment')
    @authorized('coordinator')
    def environment():
        versions = {n: importlib.metadata.version(n) for n in ['Flask', 'Werkzeug']}
        return render_template('environment.html', python=sys.version.split()[0], versions=versions,
                               sqlite=sqlite3.sqlite_version, tables=store.read("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"))
    return app
