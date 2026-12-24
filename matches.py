import io, json, os, urllib.parse, urllib.request, datetime as dt
from teams_ar import AR
NAMES = {'CL':'دوري أبطال أوروبا','PL':'الدوري الإنكليزي','PD':'الدوري الإسباني','SA':'الدوري الإيطالي','BL1':'الدوري الألماني',
         'FL1':'الدوري الفرنسي','ELC':'دوري الدرجة الأولى الإنكليزي','WC':'كأس العالم','EC':'كأس أمم أوروبا'}
today = dt.datetime.now(dt.timezone.utc).date()
def fetch(a, b):
    url = 'https://api.football-data.org/v4/matches?competitions=%s&dateFrom=%s&dateTo=%s' % (','.join(NAMES), a, b)
    req = urllib.request.Request(url, headers={'X-Auth-Token': os.environ['FOOTBALL_TOKEN']})
    return json.load(urllib.request.urlopen(req, timeout=30))['matches']

found = {m['id']: m for m in fetch(today - dt.timedelta(9), today + dt.timedelta(1)) + fetch(today, today + dt.timedelta(9))}
team = lambda t: AR.get(t.get('shortName')) or AR.get(t.get('name')) or t.get('shortName') or t.get('name') or '?'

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

# Optional: with a YOUTUBE_KEY secret, link each finished match to its highlights on the beIN SPORTS (Arabic) channel.
key = os.environ.get('YOUTUBE_KEY')

def yt(path, **q):
    q['key'] = key
    url = 'https://www.googleapis.com/youtube/v3/%s?%s' % (path, urllib.parse.urlencode(q))
    return json.load(urllib.request.urlopen(url, timeout=20))['items']

known = {(m['utc'], m['hc'], m['ac']): m for m in old or []}
for m in matches:
    o = known.get((m['utc'], m['hc'], m['ac']), {})
    for f in ('yt', 'ytt', 'ytn'):
        if o.get('ytn') and f in o:  # only keep links found on the beIN channel
            m[f] = o[f]

now = int(dt.datetime.now(dt.timezone.utc).timestamp())
todo = [m for m in sorted(matches, key=lambda m: m['utc'], reverse=True)
        if m['status'] == 'FINISHED' and not m.get('yt') and m.get('ytn', 0) < 3 and now - m.get('ytt', 0) > 6 * 3600]
if key and todo:
    try:
        ch = yt('channels', part='snippet', forHandle='@beINSPORTS')[0]
        print('channel:', ch['snippet']['title'], ch['id'])
        for m in todo[:8]:
            q = dict(part='snippet', type='video', channelId=ch['id'], maxResults=3, publishedAfter=m['utc'],
                     q='ملخص مباراة %s و %s' % (m['home'], m['away']))
            items = yt('search', videoEmbeddable='true', **q)
            m['ytt'], m['ytn'] = now, m.get('ytn', 0) + 1
            items = [i for i in items if 'ملخص' in i['snippet']['title'] or 'أهداف' in i['snippet']['title']]
            if items:
                m['yt'] = items[0]['id']['videoId']
            print(m['home'], '-', m['away'], '->', items[0]['snippet']['title'] if items else 'none')
    except Exception as e:
        print('youtube failed', e)

if matches != old:
    json.dump({'updated': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'matches': matches},
              open('matches.json', 'w', encoding='utf-8'), ensure_ascii=False)
# highlights enabled
if key:
    for h in ('@beINSPORTS', '@beINSPORTSarabic', '@beINSPORTSArabia', '@beINSPORTSMENA', '@beINSPORTSNews'):
        try:
            c = yt('channels', part='snippet,statistics,contentDetails', forHandle=h)[0]
            print('DBG', h, c['id'], c['snippet']['title'], c['statistics'].get('subscriberCount'))
            for i in yt('playlistItems', part='snippet', playlistId=c['contentDetails']['relatedPlaylists']['uploads'], maxResults=25):
                print('DBG   ', i['snippet']['publishedAt'], i['snippet']['title'])
        except Exception as e:
            print('DBG', h, 'x', repr(e))
