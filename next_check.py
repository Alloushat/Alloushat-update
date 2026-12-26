"""Seconds to wait before looking at the scores again. Prints nothing when no match is near."""
import json, datetime as dt

now = dt.datetime.now(dt.timezone.utc)
waits = []
for m in json.load(open('matches.json', encoding='utf-8'))['matches']:
    if m['status'] in ('FINISHED', 'POSTPONED', 'CANCELLED', 'AWARDED', 'SUSPENDED'):
        continue
    left = (dt.datetime.fromisoformat(m['utc'].replace('Z', '+00:00')) - now).total_seconds()
    if -4 * 3600 < left < 8 * 3600:
        waits.append(25 if left < 900 else int(left - 600))
if waits:
    print(max(25, min(waits)))
# waits between 25 seconds and several hours
