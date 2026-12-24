import json, os, urllib.request, datetime as dt
NAMES = {'CL':'دوري أبطال أوروبا','PL':'الدوري الإنكليزي','PD':'الدوري الإسباني','SA':'الدوري الإيطالي','BL1':'الدوري الألماني',
         'FL1':'الدوري الفرنسي','ELC':'دوري الدرجة الأولى الإنكليزي','WC':'كأس العالم','EC':'كأس أمم أوروبا'}
today = dt.datetime.now(dt.timezone.utc).date()
url = 'https://api.football-data.org/v4/matches?competitions=%s&dateFrom=%s&dateTo=%s' % (
    ','.join(NAMES), today - dt.timedelta(2), today + dt.timedelta(8))
req = urllib.request.Request(url, headers={'X-Auth-Token': os.environ['FOOTBALL_TOKEN']})
data = json.load(urllib.request.urlopen(req, timeout=30))
team = lambda t: t.get('shortName') or t.get('name') or '?'
matches = [{'utc': m['utcDate'], 'comp': NAMES.get(m['competition']['code'], m['competition']['name']), 'status': m['status'],
            'home': team(m['homeTeam']), 'away': team(m['awayTeam']),
            'hs': m['score']['fullTime']['home'], 'as': m['score']['fullTime']['away']} for m in data['matches']]
order = list(NAMES.values())
matches.sort(key=lambda m: (order.index(m['comp']) if m['comp'] in order else 99, m['utc']))
try:
    old = json.load(open('matches.json', encoding='utf-8'))['matches']
except Exception:
    old = None
if matches != old:
    json.dump({'updated': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'matches': matches},
              open('matches.json', 'w', encoding='utf-8'), ensure_ascii=False)
