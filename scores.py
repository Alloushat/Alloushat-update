"""Copy the scores of today's matches into the Firebase database, where the app reads them at once."""
import json, os, re, sys, datetime as dt
from google.oauth2 import service_account
from google.auth.transport.requests import AuthorizedSession

DB = 'https://alloushat-f1c04-default-rtdb.europe-west1.firebasedatabase.app'
now = dt.datetime.now(dt.timezone.utc)
scores = {}
for m in json.load(open('matches.json', encoding='utf-8'))['matches']:
    when = dt.datetime.fromisoformat(m['utc'].replace('Z', '+00:00'))
    if abs((now - when).total_seconds()) < 12 * 3600:
        key = re.sub('[^0-9A-Za-z]', '', m['utc'] + m['hc'] + m['ac'])
        scores[key] = {k: m[k] for k in ('status', 'hs', 'as') if m[k] is not None}

last = '/tmp/scores.sent'
text = json.dumps(scores, sort_keys=True)
if os.path.exists(last) and open(last).read() == text:
    sys.exit(0)
creds = service_account.Credentials.from_service_account_info(json.loads(os.environ['FIREBASE_KEY']), scopes=[
    'https://www.googleapis.com/auth/firebase.database', 'https://www.googleapis.com/auth/userinfo.email'])
r = AuthorizedSession(creds).put(DB + '/scores.json', data=text, timeout=20)
print('scores sent', len(scores), r.status_code, r.text[:120] if r.status_code != 200 else '')
r.raise_for_status()
open(last, 'w').write(text)
