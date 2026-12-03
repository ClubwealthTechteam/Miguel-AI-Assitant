#!/usr/bin/env python3
"""Reads today's (PT) messages from Miguel in his DM with CW Assistant, plus the bot's EOD markers.
Usage: python3 -I collect.py > today.json
Output: {"date": "Thursday, December 3, 2026", "updates": [{"time": "9:42 AM", "ts": "...", "text": "...", "thread": bool}],
         "preview_ts": ts or null, "sent": bool}
The Slack token is added by the environment proxy; never add it yourself."""
import json, urllib.request, datetime, zoneinfo
DM, MIGUEL = 'D0C8KPYD4E6', 'U0C6BGGHY3C'
PT = zoneinfo.ZoneInfo('America/Los_Angeles')
now = datetime.datetime.now(PT); start = now.replace(hour=0, minute=0, second=0, microsecond=0)
def api(method, **q):
    url = 'https://slack.com/api/' + method + '?' + '&'.join(f'{k}={v}' for k, v in q.items())
    r = json.load(urllib.request.urlopen(url, timeout=30))
    if not r.get('ok'): raise SystemExit(f'slack {method} failed: {r.get("error")}')
    return r
msgs, cur = [], ''
while True:
    r = api('conversations.history', channel=DM, oldest=f'{start.timestamp():.6f}', limit=200, **({'cursor': cur} if cur else {}))
    msgs += r['messages']; cur = (r.get('response_metadata') or {}).get('next_cursor', '')
    if not cur: break
preview = next((m for m in msgs if m.get('user') != MIGUEL and 'EOD preview' in (m.get('text') or '')), None)
sent = any(m.get('user') != MIGUEL and 'EOD sent' in (m.get('text') or '') for m in msgs)
allm = [m for m in msgs if m.get('user') == MIGUEL]
if preview and preview.get('reply_count'):
    allm += [dict(m, _thread=True) for m in api('conversations.replies', channel=DM, ts=preview['ts'])['messages'][1:] if m.get('user') == MIGUEL]
fmt = lambda ts: datetime.datetime.fromtimestamp(float(ts), PT).strftime('%-I:%M %p')
out = sorted(({'time': fmt(m['ts']), 'ts': m['ts'], 'text': m.get('text', ''), 'thread': bool(m.get('_thread'))} for m in allm), key=lambda x: float(x['ts']))
print(json.dumps({'date': now.strftime('%A, %B %-d, %Y'), 'updates': out,
                  'preview_ts': preview['ts'] if preview else None, 'sent': sent}, ensure_ascii=False, indent=1))
