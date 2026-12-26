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
from highlights import link
key = os.environ.get('YOUTUBE_KEY')

def yt(path, **q):
    q['key'] = key
    url = 'https://www.googleapis.com/youtube/v3/%s?%s' % (path, urllib.parse.urlencode(q))
    return json.load(urllib.request.urlopen(url, timeout=20))

known = {(m['utc'], m['hc'], m['ac']): m for m in old or []}
for m in matches:
    o = known.get((m['utc'], m['hc'], m['ac']), {})
    if o.get('bein') and ('noembed' in o or o.get('checked')):
        m['yt'] = m['bein'] = o['bein']
        m['checked'] = 1
        if o.get('noembed'):
            m['noembed'] = True

todo = [m for m in matches if m['status'] == 'FINISHED' and not m.get('yt')]
if key and todo:
    try:
        playlist = yt('channels', part='contentDetails', forHandle='@beINSPORTS')['items'][0]['contentDetails']['relatedPlaylists']['uploads']
        videos, page, oldest = [], '', min(m['utc'] for m in todo)
        for _ in range(10):
            r = yt('playlistItems', part='snippet', playlistId=playlist, maxResults=50, pageToken=page)
            videos += [(i['snippet']['resourceId']['videoId'], i['snippet']['title'], i['snippet']['publishedAt']) for i in r['items']]
            page = r.get('nextPageToken')
            if not page or videos[-1][2] < oldest:
                break
        link(todo, videos)
        found = [m['bein'] for m in todo if m.get('bein')]
        print('uploads read', len(videos), 'linked', len(found), 'of', len(todo))
        if found:
            st = yt('videos', part='status,contentDetails', id=','.join(found[:50]))['items']
            closed = {v['id'] for v in st if not v['status']['embeddable']}
            for m in todo:
                if m.get('bein'):
                    m['checked'] = 1
                if m.get('bein') in closed:
                    m['noembed'] = True
            print('embeddable', sum(v['status']['embeddable'] for v in st), 'of', len(st),
                  'region', [v['contentDetails'].get('regionRestriction') for v in st][:3])
    except Exception as e:
        print('youtube failed', repr(e))

if matches != old:
    # only rewrite when a match really changed: every commit restarts the website build (GitHub Pages),
    # and commits every few seconds meant the panel settings never got published
    try:
        same = json.load(open('matches.json', encoding='utf-8'))['matches'] == json.loads(json.dumps(matches))
    except Exception:
        same = False
    if not same:
        json.dump({'updated': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'matches': matches},
                  open('matches.json', 'w', encoding='utf-8'), ensure_ascii=False)
# highlights enabled
