"""Actual installed controller -> Docker runtime -> Spry, disposable host only."""
import base64
import fcntl
import hashlib
import http.cookiejar
import json
from pathlib import Path
import secrets
import ssl
import subprocess
import time
import urllib.error
import urllib.request
import yaml

context = ssl.create_default_context(cafile='/etc/archipelago/ssl/ca.crt')
cookies = http.cookiejar.CookieJar()
client = urllib.request.build_opener(urllib.request.HTTPSHandler(context=context),
                                   urllib.request.HTTPCookieProcessor(cookies))


class RpcError(RuntimeError):
    def __init__(self, method, error):
        super().__init__(f'{method} failed: {error.get("message", "RPC error")}')
        self.code = error.get('code')


def rpc(method, params=None, origin=None):
    headers = {'Content-Type': 'application/json'}
    if origin:
        headers['Origin'] = origin
    for cookie in cookies:
        if cookie.name == 'csrf_token':
            headers['X-CSRF-Token'] = cookie.value
    request = urllib.request.Request('https://127.0.0.1/rpc/v1',
        json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params}).encode(), headers)
    with client.open(request, timeout=30) as response:
        value = json.load(response)
    if value.get('error') is not None:
        raise RpcError(method, value['error'])
    return value.get('result')


def require_fresh_authorization_refusal(method, params):
    try:
        rpc(method, params)
    except RpcError as error:
        assert error.code == -32041, f'Unexpected authorization refusal: {error.code}'
    else:
        raise AssertionError(f'{method} accepted without an unused fresh authorization')


def require_foreign_origin_refusal(method, params):
    try:
        rpc(method, params, origin='https://unrelated.invalid')
    except urllib.error.HTTPError as error:
        assert error.code == 403, f'Unexpected origin refusal: {error.code}'
    else:
        raise AssertionError(f'{method} accepted from an unrelated website')


def wait(check, description):
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        try:
            if check():
                return
        except Exception:
            pass
        time.sleep(1)
    raise RuntimeError(description)


assert rpc('health')['status']


def lifecycle_idle():
    # systemd/HTTP readiness precedes the controller's startup recovery.
    # Observe its existing advisory lock; never remove or bypass it.
    lock = Path('/var/lib/archipelago/update-transactions/lock')
    if not lock.exists():
        return False
    with lock.open('r') as file:
        try:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        fcntl.flock(file, fcntl.LOCK_UN)
    return True


wait(lifecycle_idle, 'Controller startup recovery did not finish')
rpc('seed.generate')  # Never print generated recovery material.
password = secrets.token_urlsafe(32)
rpc('auth.setup', {'password': password})
rpc('auth.login', {'password': password})
identity = rpc('identity.create', {'name': 'Generated Docker owner', 'purpose': 'personal'})
assert identity['nostr_pubkey']
wait(lambda: subprocess.run(['systemctl', 'is-active', '--quiet', 'archipelago-fips'],
                           check=False).returncode == 0, 'Seeded FIPS did not start')
manifest = yaml.safe_load(Path(
    '/opt/archipelago/web-ui/archipelago-runtime/apps/spry/manifest.yml').read_text())
wait(lifecycle_idle, 'Controller lifecycle remained busy before install')
rpc('package.install', {'id': 'spry', 'dockerImage': manifest['app']['container']['image']})


def running():
    value = subprocess.check_output(['docker', 'inspect', 'spry'], stderr=subprocess.DEVNULL)
    return json.loads(value)[0]['State']['Running'] is True


wait(running, 'Archipelago did not install Spry through Docker')
inspection = json.loads(subprocess.check_output(['docker', 'inspect', 'spry']))[0]
assert inspection['HostConfig']['NetworkMode'] == 'host'
assert inspection['HostConfig']['Privileged'] is False
assert inspection['HostConfig']['ReadonlyRootfs'] is True
assert not inspection['HostConfig']['CapAdd']
assert 'ALL' in inspection['HostConfig']['CapDrop']
assert 'no-new-privileges' in inspection['HostConfig']['SecurityOpt']
assert inspection['HostConfig']['Memory'] == 128 * 1024 * 1024
environment = dict(item.split('=', 1) for item in inspection['Config']['Env'])
node_url = f'https://{environment["SPRY_RELAY_IP"]}:3744'


def ready():
    with client.open(node_url + '/v1/status', timeout=5) as response:
        state = json.load(response)
    return state.get('ready') is True and state.get('privateRelay') is True


wait(ready, 'Installed Spry did not become ready on the seeded mesh')
dropin = Path('/etc/fips/fips.d/86-spry.nft')
wait(dropin.is_file, 'Spry installation did not configure its mesh firewall rule')
wait(lifecycle_idle, 'Spry installation did not finish')
rules = subprocess.check_output(['nft', 'list', 'ruleset'], text=True)
assert any('iifname "fips0"' in line and 'tcp dport 3745 accept' in line
           for line in rules.splitlines())
# Manifest-driven apps use the selected runtime for normal dashboard controls.
wait(lifecycle_idle, 'Controller lifecycle remained busy before stop')
rpc('package.stop', {'id': 'spry'})
wait(lambda: not running(), 'Spry did not stop through the dashboard RPC')
wait(lifecycle_idle, 'Controller lifecycle remained busy before start')
rpc('package.start', {'id': 'spry'})
wait(running, 'Spry did not start through the dashboard RPC')
wait(ready, 'Spry did not recover readiness after start')
started_at = json.loads(subprocess.check_output(['docker', 'inspect', 'spry']))[0]['State']['StartedAt']
wait(lifecycle_idle, 'Controller lifecycle remained busy before restart')
rpc('package.restart', {'id': 'spry'})
wait(lambda: running() and json.loads(subprocess.check_output(
    ['docker', 'inspect', 'spry']))[0]['State']['StartedAt'] != started_at,
    'Spry did not restart through the dashboard RPC')
wait(ready, 'Spry did not recover readiness after restart')
# From v2.1.34 an app's event needs the owner's session and the dashboard's own
# origin, plus the consent prompt there, but no password each time. Signing an
# arbitrary message still needs a fresh authorization, usable once.
message = {'id': identity['id'], 'message': 'Generated Docker host check'}
require_fresh_authorization_refusal('identity.sign', message)
grant = rpc('auth.reauthenticate', {
    'method': 'identity.sign', 'params': message,
    'password': password, 'code': '',  # Generated owner has no TOTP enrolment.
})
authorized = dict(message, reauth_token=grant['reauth_token'])
assert rpc('identity.sign', authorized)['signature']
require_fresh_authorization_refusal('identity.sign', authorized)
# The dashboard can launch by LAN address while the owner proof uses mDNS.
# Both are this node's UI; an unrelated website still receives no access.
for origin in [f'https://{environment["SPRY_RELAY_IP"]}:3744', environment['SPRY_OWNER_URL']]:
    request = urllib.request.Request(node_url + '/v1/pairings',
        headers={'Origin': origin}, method='OPTIONS')
    with client.open(request, timeout=5) as response:
        assert response.status == 204
        assert response.headers['Access-Control-Allow-Origin'] == origin
    with client.open(node_url + '/v1/status', timeout=5) as response:
        state = json.load(response)
    body = b'{}'
    event = {'kind': 27235, 'created_at': int(time.time()), 'content': '', 'tags': [
        ['u', state['endpoint'].rstrip('/') + '/v1/pairings/list'], ['method', 'POST'],
        ['payload', hashlib.sha256(body).hexdigest()], ['nonce', secrets.token_urlsafe(32)],
        ['aud', state['audience']]]}
    signing = {'id': identity['id'], 'event': event}
    require_foreign_origin_refusal('identity.nostr-sign', signing)
    proof = rpc('identity.nostr-sign', signing)
    header = 'Nostr ' + base64.b64encode(json.dumps(proof).encode()).decode()
    request = urllib.request.Request(node_url + '/v1/pairings/list', body,
        {'Origin': origin, 'Content-Type': 'application/json', 'Authorization': header})
    with client.open(request, timeout=5) as response:
        assert json.load(response)['pairings'] == []
    try:
        client.open(request, timeout=5)
        raise AssertionError('Owner proof replay was accepted')
    except urllib.error.HTTPError as error:
        assert error.code == 401
request = urllib.request.Request(node_url + '/v1/pairings',
    headers={'Origin': 'https://unrelated.invalid'}, method='OPTIONS')
try:
    client.open(request, timeout=5)
    raise AssertionError('Foreign owner-control origin was accepted')
except urllib.error.HTTPError as error:
    assert error.code == 403
with client.open(node_url + '/', timeout=5) as response:
    assert 'Pair with KithMoot' in response.read().decode()
assert dropin.is_file()
wait(lifecycle_idle, 'Controller lifecycle remained busy before uninstall')
rpc('package.uninstall', {'id': 'spry'})
wait(lambda: not dropin.exists() and subprocess.run(
    ['docker', 'inspect', 'spry'], stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL).returncode != 0, 'Spry uninstall left its container or rule')
print(json.dumps({'passed': True, 'scope': 'fresh-debian-docker-host-install',
    'realRustController': True, 'existingDockerRuntime': True, 'seededFips': True,
    'spryReady': True, 'ownerPairingScreen': True, 'spryUninstall': True,
    'ownerLanAndMdnsOrigins': True, 'foreignOriginRefused': True,
    'realNodeOwnerApprovals': True, 'ownerProofReplayRefused': True,
    'appSigningForeignOriginRefused': True,
    'freshSigningAuthorization': True, 'authorizationTokenReplayRefused': True,
    'dashboardStopStartRestart': True,
    'physicalHomeNetwork': False, 'dockerDesktopQualified': False}))
