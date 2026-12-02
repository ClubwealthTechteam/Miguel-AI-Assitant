#!/usr/bin/env python3
"""Deletes the bot's OWN superseded review-list message and its own thread replies in one DM, after the compiled list was reposted.
Refuses if anyone reacted with a check mark (the old list is being approved). Usage: python3 -I delold.py <channel> <ts>"""
import json, subprocess, sys, urllib.parse
ch, ts = sys.argv[1], sys.argv[2]
BOT = 'U0C8DNAJ82F'
def get(method, **p):
    out = subprocess.run(['curl', '-sS', '-m', '60', f'https://slack.com/api/{method}?' + urllib.parse.urlencode(p)], capture_output=True, text=True).stdout
    return json.loads(out or '{}')
def post(method, data):
    out = subprocess.run(['curl', '-sS', '-m', '60', '-X', 'POST', f'https://slack.com/api/{method}', '-H', 'content-type: application/json; charset=utf-8', '-d', json.dumps(data)], capture_output=True, text=True).stdout
    return json.loads(out or '{}')
r = get('conversations.replies', channel=ch, ts=ts, limit=200)
if not r.get('ok'): raise SystemExit('read failed: ' + str(r.get('error')))
msgs = r.get('messages', [])
if not msgs or msgs[0].get('ts') != ts: raise SystemExit('old list message not found')
parent = msgs[0]
if parent.get('user') != BOT or not (parent.get('text') or '').startswith('*Remove from PB'): raise SystemExit('not a bot review list, not deleted')
rx = get('reactions.get', channel=ch, timestamp=ts, full='true')
names = [(x.get('name') or '').split('::')[0] for x in ((rx.get('message') or {}).get('reactions') or [])]
if any(n in ('white_check_mark', 'heavy_check_mark') for n in names):
    print(json.dumps({'deleted': 0, 'approved': True})); sys.exit(0)
gone = 0
for m in reversed(msgs):
    if m.get('user') != BOT: continue
    d = post('chat.delete', {'channel': ch, 'ts': m['ts']})
    gone += bool(d.get('ok'))
print(json.dumps({'deleted': gone, 'approved': False}))
