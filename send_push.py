"""Send panel notifications that are new in this commit to every installed app (FCM topic "all")."""
import json, os, subprocess, sys
from google.oauth2 import service_account
from google.auth.transport.requests import AuthorizedSession

def notes(text):
    try:
        return json.loads(text).get('notifications') or []
    except Exception:
        return []

key = os.environ.get('FIREBASE_KEY')
if not key:
    print('FIREBASE_KEY secret is not set; nothing sent'); sys.exit(0)
before = os.environ.get('BEFORE') or 'HEAD~1'
old = subprocess.run(['git', 'show', before + ':panel.json'], capture_output=True, text=True, check=True).stdout
seen = {n.get('id') for n in notes(old)}
new = sorted((n for n in notes(open('panel.json', encoding='utf-8').read()) if n.get('id') not in seen), key=lambda n: n.get('id', 0))
if not new:
    print('no new notifications'); sys.exit(0)
info = json.loads(key)
creds = service_account.Credentials.from_service_account_info(info, scopes=['https://www.googleapis.com/auth/firebase.messaging'])
session = AuthorizedSession(creds)
for n in new[-5:]:
    r = session.post('https://fcm.googleapis.com/v1/projects/%s/messages:send' % info['project_id'], json={'message': {
        'topic': 'all', 'android': {'priority': 'HIGH', 'ttl': '86400s'},
        'data': {'id': str(n.get('id')), 'title': n.get('title', ''), 'text': n.get('text', '')}}})
    print(r.status_code, r.text[:300])
    r.raise_for_status()
