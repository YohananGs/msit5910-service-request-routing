"""M5/M6: fresh transactional state, parameterized SQL, atomic audit."""
import json
import re
import secrets
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from werkzeug.security import generate_password_hash
from .router import choose, CATEGORIES, ESTIMATES

SCHEMA = '''
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS technician(id TEXT PRIMARY KEY,on_duty INTEGER NOT NULL CHECK(on_duty IN(0,1)));
CREATE TABLE IF NOT EXISTS qualification(technician_id TEXT REFERENCES technician(id),category TEXT NOT NULL,PRIMARY KEY(technician_id,category));
CREATE TABLE IF NOT EXISTS account(id TEXT PRIMARY KEY,password_hash TEXT NOT NULL,role TEXT NOT NULL CHECK(role IN('coordinator','technician')),technician_id TEXT REFERENCES technician(id),nonce TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ticket(id TEXT PRIMARY KEY,category TEXT NOT NULL,assignee TEXT REFERENCES technician(id),status TEXT NOT NULL CHECK(status IN('assigned','review')),rule TEXT NOT NULL,reason TEXT NOT NULL,created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS rotation(category TEXT PRIMARY KEY,pointer INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT,ticket_id TEXT REFERENCES ticket(id),actor TEXT NOT NULL,action TEXT NOT NULL,before_value TEXT,after_value TEXT,reason TEXT NOT NULL,created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS login_attempt(key TEXT PRIMARY KEY,failures INTEGER NOT NULL,until REAL NOT NULL);
'''

def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')

class PermissionDenied(ValueError):
    pass

class Store:
    def __init__(self, path):
        self.path = Path(path)
    def connect(self):
        con = sqlite3.connect(self.path, timeout=.25, isolation_level=None)
        con.row_factory = sqlite3.Row
        con.execute('PRAGMA foreign_keys=ON')
        return con
    @contextmanager
    def write(self):
        con = self.connect()
        try:
            for attempt in range(4):
                try:
                    con.execute('BEGIN IMMEDIATE')
                    break
                except sqlite3.OperationalError as exc:
                    if 'locked' not in str(exc).lower() or attempt == 3:
                        raise
                    # BEGIN failed before any decision; every later read is fresh.
                    time.sleep(.025 * (attempt + 1))
            yield con
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()
    def read(self, sql, args=()):
        con = self.connect()
        try:
            return [dict(r) for r in con.execute(sql, args)]
        finally:
            con.close()
    def coordinator(self, con, actor):
        a = con.execute('SELECT * FROM account WHERE id=?', (actor,)).fetchone()
        if not a or a['role'] != 'coordinator':
            raise PermissionDenied('Coordinator permission required.')
    def state(self, con):
        ts = []
        for row in con.execute('SELECT * FROM technician ORDER BY id'):
            t = dict(row)
            t['categories'] = [r[0] for r in con.execute('SELECT category FROM qualification WHERE technician_id=?', (t['id'],))]
            rows = con.execute("SELECT category FROM ticket WHERE assignee=? AND status='assigned'", (t['id'],)).fetchall()
            t['open_count'] = len(rows)
            t['effort'] = sum(ESTIMATES[r[0]] for r in rows)
            ts.append(t)
        return ts
    def snapshot(self):
        con = self.connect()
        try:
            con.execute('BEGIN')
            return self.state(con)
        finally:
            con.close()
    def audit(self, con, actor, action, ticket, old, new, reason, fail=False):
        if fail:
            raise sqlite3.IntegrityError('Injected audit failure (test only).')
        con.execute('INSERT INTO audit(ticket_id,actor,action,before_value,after_value,reason,created) VALUES(?,?,?,?,?,?,?)',
                    (ticket, actor, action, old, new, reason, now()))
    def create(self, actor, ticket_id, category, rule='workload', fail_audit=False):
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{2,31}', ticket_id or ''):
            raise ValueError('Ticket ID must be 3–32 letters, digits, underscores or hyphens.')
        if category not in CATEGORIES or rule not in ('workload', 'rotation'):
            raise ValueError('Choose a listed category and rule.')
        with self.write() as con:
            self.coordinator(con, actor)
            prior = con.execute('SELECT * FROM ticket WHERE id=?', (ticket_id,)).fetchone()
            if prior:
                if prior['category'] == category and prior['rule'] == rule:
                    return dict(prior)  # Retry: return persisted result, no second write/audit.
                raise ValueError('Ticket ID already exists with different inputs.')
            pointer = con.execute('SELECT pointer FROM rotation WHERE category=?', (category,)).fetchone()[0]
            decision = choose(category, self.state(con), rule, pointer)
            status = 'assigned' if decision['assignee'] else 'review'
            con.execute('INSERT INTO ticket VALUES(?,?,?,?,?,?,?)',
                        (ticket_id, category, decision['assignee'], status, rule, decision['reason'], now()))
            if rule == 'rotation':
                con.execute('UPDATE rotation SET pointer=? WHERE category=?', (decision['pointer'], category))
            self.audit(con, actor, 'CREATE', ticket_id, None, decision['assignee'], decision['reason'], fail_audit)
            return dict(con.execute('SELECT * FROM ticket WHERE id=?', (ticket_id,)).fetchone())
    def reassign(self, actor, ticket_id, technician, reason, fail_audit=False):
        reason = reason.strip()
        if not 5 <= len(reason) <= 240:
            raise ValueError('Enter an override reason between 5 and 240 characters.')
        with self.write() as con:
            self.coordinator(con, actor)
            t = con.execute('SELECT * FROM ticket WHERE id=?', (ticket_id,)).fetchone()
            if not t:
                raise ValueError('Ticket not found.')
            eligible = con.execute('SELECT 1 FROM technician t JOIN qualification q ON t.id=q.technician_id WHERE t.id=? AND t.on_duty=1 AND q.category=?', (technician, t['category'])).fetchone()
            if not eligible:
                raise ValueError('The technician must be qualified and on duty.')
            if technician == t['assignee']:
                raise ValueError('Choose a different technician.')
            stored_reason = f'COORDINATOR_OVERRIDE: {reason}'
            con.execute("UPDATE ticket SET assignee=?,status='assigned',reason=? WHERE id=?", (technician, stored_reason, ticket_id))
            self.audit(con, actor, 'REASSIGN', ticket_id, t['assignee'], technician, stored_reason, fail_audit)
    def duty(self, actor, technician, on_duty):
        with self.write() as con:
            self.coordinator(con, actor)
            old = con.execute('SELECT on_duty FROM technician WHERE id=?', (technician,)).fetchone()
            if not old:
                raise ValueError('Unknown technician.')
            con.execute('UPDATE technician SET on_duty=? WHERE id=?', (int(bool(on_duty)), technician))
            self.audit(con, actor, 'DUTY', None, str(old[0]), str(int(bool(on_duty))), f'Synthetic duty control for {technician}.')

def initialize(path, credentials=None, backlog=True):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    st = Store(path)
    con = st.connect()
    try:
        con.executescript(SCHEMA)
        if con.execute("SELECT value FROM meta WHERE key='demo'").fetchone():
            return None
        passwords = credentials or {'coordinator': secrets.token_urlsafe(12), 'technician': secrets.token_urlsafe(12)}
        con.execute('BEGIN IMMEDIATE')
        for i in range(1, 7):
            tid = f'T{i:02}'
            con.execute('INSERT INTO technician VALUES(?,?)', (tid, int(i <= 4)))
            cats = ('access', 'endpoint') if i <= 2 else ('endpoint', 'network') if i <= 4 else ('access', 'network')
            con.executemany('INSERT INTO qualification VALUES(?,?)', [(tid, c) for c in cats])
        for username, password in passwords.items():
            con.execute('INSERT INTO account VALUES(?,?,?,?,?)', (username, generate_password_hash(password), username, 'T01' if username == 'technician' else None, secrets.token_hex(16)))
        con.executemany('INSERT INTO rotation VALUES(?,0)', [(c,) for c in CATEGORIES])
        if backlog:
            for i, tid in enumerate(['T01', 'T01', 'T01', 'T02'], start=1):
                key = f'SEED-{i:03}'
                con.execute('INSERT INTO ticket VALUES(?,?,?,?,?,?,?)', (key, 'access', tid, 'assigned', 'fixture', 'Synthetic starting backlog; not a measured result.', now()))
                st.audit(con, 'fixture', 'SEED', key, None, tid, 'Synthetic starting backlog.')
        con.execute("INSERT INTO meta VALUES('demo','unit4-local-v1')")
        con.commit()
        try:
            path.chmod(0o600)
        except OSError:
            pass
        return passwords
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()
