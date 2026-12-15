import re
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import pytest
from routing_demo import create_app
from routing_demo.router import choose
from routing_demo.store import Store, initialize, PermissionDenied

@pytest.fixture
def store(tmp_path):
    path = tmp_path / 'routing.sqlite'
    initialize(path, {'coordinator': 'test-coordinator', 'technician': 'test-technician'}, backlog=False)
    return Store(path)

@pytest.fixture
def app(store):
    return create_app(store.path.parent, testing=True)

def login(client, name='coordinator', password='test-coordinator'):
    page = client.get('/login')
    token = re.search(rb'name="csrf" value="([^"]+)"', page.data).group(1).decode()
    return client.post('/login', data={'csrf': token, 'username': name, 'password': password})

def csrf(client):
    with client.session_transaction() as session:
        return session['csrf']

def test_minimum_count_and_duty_filter(store):
    store.duty('coordinator', 'T02', False)
    result = store.create('coordinator', 'REQ-01', 'access')
    assert result['assignee'] == 'T01'
    assert 'T02=' not in result['reason']

def test_fixed_tie_and_live_workload(store):
    a = store.create('coordinator', 'REQ-01', 'access')
    b = store.create('coordinator', 'REQ-02', 'access')
    assert (a['assignee'], b['assignee']) == ('T01', 'T02')
    assert 'T01=1' in b['reason']

def test_rotation_ignores_duty_and_advances(store):
    store.duty('coordinator', 'T01', False)
    a = store.create('coordinator', 'REQ-01', 'access', 'rotation')
    b = store.create('coordinator', 'REQ-02', 'access', 'rotation')
    assert (a['assignee'], b['assignee']) == ('T01', 'T02')

def test_review_then_override_and_history(store):
    for tech in ['T03', 'T04', 'T05', 'T06']:
        store.duty('coordinator', tech, False)
    t = store.create('coordinator', 'REQ-01', 'network')
    assert t['status'] == 'review' and t['assignee'] is None
    store.duty('coordinator', 'T03', True)
    store.reassign('coordinator', 'REQ-01', 'T03', 'Qualified coverage restored.')
    assert store.read('SELECT assignee FROM ticket')[0]['assignee'] == 'T03'
    assert len(store.read("SELECT * FROM audit WHERE ticket_id='REQ-01'")) == 2

def test_ineligible_override_keeps_original(store):
    a = store.create('coordinator', 'REQ-01', 'access')
    for tid in ['T03', 'T05']:
        with pytest.raises(ValueError):
            store.reassign('coordinator', 'REQ-01', tid, 'Testing eligibility checks.')
    assert store.read('SELECT assignee FROM ticket')[0]['assignee'] == a['assignee']
    assert len(store.read('SELECT * FROM audit')) == 1

def test_failed_audit_creation_rolls_back_pointer_and_ticket(store):
    with pytest.raises(sqlite3.IntegrityError):
        store.create('coordinator', 'REQ-01', 'access', 'rotation', fail_audit=True)
    assert not store.read('SELECT * FROM ticket')
    assert not store.read('SELECT * FROM audit')
    assert store.read("SELECT pointer FROM rotation WHERE category='access'")[0]['pointer'] == 0

def test_failed_audit_override_rolls_back_assignment(store):
    store.create('coordinator', 'REQ-01', 'access')
    with pytest.raises(sqlite3.IntegrityError):
        store.reassign('coordinator', 'REQ-01', 'T02', 'Testing transactional rollback.', fail_audit=True)
    assert store.read('SELECT assignee FROM ticket')[0]['assignee'] == 'T01'
    assert len(store.read('SELECT * FROM audit')) == 1

def test_duplicate_retry_is_idempotent_and_input_conflict_rejected(store):
    original = store.create('coordinator', 'REQ-01', 'access')
    again = store.create('coordinator', 'REQ-01', 'access')
    assert original == again
    assert len(store.read('SELECT * FROM audit')) == 1
    with pytest.raises(ValueError):
        store.create('coordinator', 'REQ-01', 'network')

@pytest.mark.parametrize('bad', ['x', 'a b', "';DROP TABLE ticket;--", 'x'*33, ''])
def test_malformed_id_no_write(store, bad):
    with pytest.raises(ValueError):
        store.create('coordinator', bad, 'access')
    assert not store.read('SELECT * FROM ticket')

def test_invalid_category_no_write(store):
    with pytest.raises(ValueError):
        store.create('coordinator', 'REQ-01', 'invented')
    assert not store.read('SELECT * FROM ticket')

def test_service_enforces_role_even_without_web_layer(store):
    with pytest.raises(PermissionDenied):
        store.create('technician', 'REQ-01', 'access')
    assert not store.read('SELECT * FROM ticket')

def test_two_connections_use_fresh_counts(store):
    barrier = Barrier(2)
    def assign(key):
        barrier.wait()
        return Store(store.path).create('coordinator', key, 'access')['assignee']
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(assign, key) for key in ['REQ-01', 'REQ-02']]
        results = [f.result(timeout=5) for f in futures]
    assert sorted(results) == ['T01', 'T02']
    assert len(store.read('SELECT * FROM audit')) == 2

def test_missing_qualification_returns_review():
    assert choose('network', [], 'rotation')['assignee'] is None
    assert choose('network', [], 'workload')['assignee'] is None

def test_passwords_hashed_and_not_in_web(app, store):
    stored = store.read('SELECT password_hash FROM account')[0]['password_hash']
    assert stored.startswith('scrypt:') and stored != 'test-coordinator'
    assert b'test-coordinator' not in app.test_client().get('/login').data

def test_auth_csrf_and_technician_isolation(app, store):
    store.create('coordinator', 'REQ-01', 'access')
    store.create('coordinator', 'REQ-02', 'access')
    client = app.test_client()
    assert client.get('/').status_code == 302
    assert client.post('/tickets', data={}).status_code == 403
    login(client, 'technician', 'test-technician')
    page = client.get('/')
    assert b'REQ-01' in page.data and b'REQ-02' not in page.data
    assert client.get('/tickets/REQ-02').status_code == 403
    token = csrf(client)
    assert client.post('/tickets/REQ-01/reassign', data={'csrf': token, 'technician': 'T02', 'reason': 'Forged coordinator action.'}).status_code == 403
    assert store.read("SELECT assignee FROM ticket WHERE id='REQ-01'")[0]['assignee'] == 'T01'
    assert 'role_denied' in (store.path.parent / 'security.log').read_text()

def test_logout_invalidates_old_cookie(app):
    client = app.test_client()
    login(client)
    client.get('/')
    cookie = client.get_cookie('session').value
    client.post('/logout', data={'csrf': csrf(client)})
    client.set_cookie('session', cookie)
    assert client.get('/').status_code == 302

def test_login_throttles(app):
    client = app.test_client()
    for _ in range(5):
        login(client, password='incorrect')
    assert login(client).status_code == 200  # correct password still blocked during cooldown
    assert client.get('/').status_code == 302

def test_coordinator_ui_real_writes_and_environment(app, store):
    client = app.test_client()
    login(client)
    client.get('/')
    result = client.post('/tickets', data={'csrf': csrf(client), 'ticket_id': 'REQ-01', 'category': 'access', 'rule': 'workload'})
    assert result.status_code == 302
    detail = client.get('/tickets/REQ-01')
    assert b'WORKLOAD:' in detail.data and b'Business audit history' in detail.data
    assert b'Database connection: successful' in client.get('/environment').data
    assert b'Event simulator planned' in client.get('/architecture').data

def test_rejections_logged_without_new_assignment(app, store):
    client = app.test_client(); login(client);client.get('/')
    client.post('/tickets', data={'csrf': csrf(client), 'ticket_id': 'bad id', 'category': 'access'})
    assert not store.read('SELECT * FROM ticket')
    assert 'ticket_rejected_or_failed' in (store.path.parent / 'security.log').read_text()

def test_stored_explanation_survives_later_changes(store):
    first = store.create('coordinator', 'REQ-01', 'access')
    store.create('coordinator', 'REQ-02', 'access')
    assert store.read("SELECT reason FROM ticket WHERE id='REQ-01'")[0]['reason'] == first['reason']

def test_failed_audit_survives_new_connection(store):
    store.create('coordinator', 'REQ-01', 'access')
    with pytest.raises(sqlite3.IntegrityError):
        store.reassign('coordinator', 'REQ-01', 'T02', 'Fail before audit commit.', fail_audit=True)
    reopened = Store(store.path)
    assert reopened.read('SELECT assignee FROM ticket')[0]['assignee'] == 'T01'

def test_complete_web_review_and_override_flow(app, store):
    client = app.test_client(); login(client);client.get('/')
    for tid in ['T03', 'T04', 'T05', 'T06']:
        response = client.post(f'/duty/{tid}', data={'csrf': csrf(client), 'on_duty': '0'}, follow_redirects=True)
        assert response.status_code == 200
    response = client.post('/tickets', data={'csrf': csrf(client), 'ticket_id': 'REQ-01', 'category': 'network', 'rule': 'workload'}, follow_redirects=True)
    assert response.status_code == 200 and b'Coordinator review' in response.data
    client.post('/duty/T03', data={'csrf': csrf(client), 'on_duty': '1'})
    response = client.post('/tickets/REQ-01/reassign', data={'csrf': csrf(client), 'technician': 'T03', 'reason': 'Duty restored; coverage available.'}, follow_redirects=True)
    assert response.status_code == 200 and b'COORDINATOR_OVERRIDE:' in response.data
    assert store.read('SELECT assignee FROM ticket')[0]['assignee'] == 'T03'
    assert len(store.read("SELECT * FROM audit WHERE ticket_id='REQ-01'")) == 2
