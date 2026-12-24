import io, json, os, urllib.request, datetime as dt
NAMES = {'CL':'دوري أبطال أوروبا','PL':'الدوري الإنكليزي','PD':'الدوري الإسباني','SA':'الدوري الإيطالي','BL1':'الدوري الألماني',
         'FL1':'الدوري الفرنسي','ELC':'دوري الدرجة الأولى الإنكليزي','WC':'كأس العالم','EC':'كأس أمم أوروبا'}
today = dt.datetime.now(dt.timezone.utc).date()
def fetch(a, b):
    url = 'https://api.football-data.org/v4/matches?competitions=%s&dateFrom=%s&dateTo=%s' % (','.join(NAMES), a, b)
    req = urllib.request.Request(url, headers={'X-Auth-Token': os.environ['FOOTBALL_TOKEN']})
    return json.load(urllib.request.urlopen(req, timeout=30))['matches']

found = {m['id']: m for m in fetch(today - dt.timedelta(9), today + dt.timedelta(1)) + fetch(today, today + dt.timedelta(9))}
team = lambda t: t.get('shortName') or t.get('name') or '?'

def crest(t):
    """Save the team badge as a small PNG in the repo (the app cannot draw SVG)."""
    path = 'crests/%s.png' % t.get('id')
    if os.path.exists(path):
        return path
    url = t.get('crest')
    if not url:
        return ''
    try:
        raw = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'matches-bot'}), timeout=20).read()
        os.makedirs('crests', exist_ok=True)
        if url.lower().endswith('.svg'):
            import cairosvg
            cairosvg.svg2png(bytestring=raw, write_to=path, output_width=96)
        else:
            from PIL import Image
            im = Image.open(io.BytesIO(raw)).convert('RGBA')
            im.thumbnail((96, 96))
            im.save(path)
        return path
    except Exception as e:
        print('crest failed', url, e)
        return ''

matches = [{'utc': m['utcDate'], 'comp': NAMES.get(m['competition']['code'], m['competition']['name']), 'status': m['status'],
            'home': team(m['homeTeam']), 'away': team(m['awayTeam']),
            'hc': crest(m['homeTeam']), 'ac': crest(m['awayTeam']),
            'hs': m['score']['fullTime']['home'], 'as': m['score']['fullTime']['away']} for m in found.values()]
order = list(NAMES.values())
matches.sort(key=lambda m: (order.index(m['comp']) if m['comp'] in order else 99, m['utc']))
try:
    old = json.load(open('matches.json', encoding='utf-8'))['matches']
except Exception:
    old = None
if matches != old:
    json.dump({'updated': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'matches': matches},
              open('matches.json', 'w', encoding='utf-8'), ensure_ascii=False)
