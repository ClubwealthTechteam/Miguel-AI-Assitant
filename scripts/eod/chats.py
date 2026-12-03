#!/usr/bin/env python3
"""Pulls today's (PT, from 6:00 AM) human messages and Claude replies out of saved list_events results.
Usage: python3 -I chats.py <session_id> "<session title>" <events_file> [<events_file> ...]  -> appends to chats.json
Each events file = one list_events result (kinds ["user","assistant"]) saved as text.
Prints {"kept": n, "oldest": "<ISO created_at of the oldest event in the files>", "page_back": true/false}
page_back = true when every event in the files is from today, so an older page may still hold today's events."""
import json, sys, os, datetime, zoneinfo
PT = zoneinfo.ZoneInfo('America/Los_Angeles')
sid, title, files = sys.argv[1], sys.argv[2], sys.argv[3:]
start = datetime.datetime.now(PT).replace(hour=6, minute=0, second=0, microsecond=0)
out = json.load(open('chats.json')) if os.path.exists('chats.json') else []
seen = {(x['session'], x['at']) for x in out}
kept, oldest = 0, None
for f in files:
    s = open(f).read(); d = json.loads(s[s.find('{'):s.rfind('}') + 1])
    for e in (d.get('ccr') or d).get('data', []):
        at = datetime.datetime.fromisoformat(e['created_at'].replace('Z', '+00:00'))
        oldest = at if oldest is None or at < oldest else oldest
        if at < start: continue
        kind = next((k for k in e if k != 'created_at'), None); v = e.get(kind) or {}
        m = v.get('internal_anthropic_catchall', v); msg = m.get('message') or {}
        if m.get('isSynthetic'): continue
        c = msg.get('content')
        if isinstance(c, str): text = c
        elif isinstance(c, list): text = '\n'.join(b.get('text', '') for b in c if isinstance(b, dict) and b.get('type') == 'text')
        else: text = ''
        text = text.strip()
        if not text or text.startswith('<') and kind == 'user': continue
        key = (sid, e['created_at'])
        if key in seen: continue
        seen.add(key); kept += 1
        out.append({'session': sid, 'title': title, 'at': e['created_at'], 'time': at.astimezone(PT).strftime('%-I:%M %p'),
                    'who': 'Miguel' if kind == 'user' else 'Claude', 'text': text[:1200]})
out.sort(key=lambda x: (x['session'], x['at']))
json.dump(out, open('chats.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps({'kept': kept, 'oldest': oldest.isoformat() if oldest else None, 'page_back': bool(oldest and oldest >= start)}))
