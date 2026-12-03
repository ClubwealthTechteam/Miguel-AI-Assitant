#!/usr/bin/env python3
"""Posts a PNG with a message to Miguel's DM (D0C8KPYD4E6). Usage: python3 -I post.py image.png "message text" [thread_ts]
Prints {"ok": true}. The Slack token is added by the environment proxy."""
import json, sys, os, urllib.request
img, text = sys.argv[1], sys.argv[2]; thread = sys.argv[3] if len(sys.argv) > 3 else None
def call(method, data):
    req = urllib.request.Request('https://slack.com/api/' + method, data=json.dumps(data).encode(), headers={'Content-Type': 'application/json; charset=utf-8'})
    r = json.load(urllib.request.urlopen(req, timeout=60))
    if not r.get('ok'): raise SystemExit(f'slack {method} failed: {r.get("error")}')
    return r
size = os.path.getsize(img)
u = json.load(urllib.request.urlopen(f'https://slack.com/api/files.getUploadURLExternal?filename=eod.png&length={size}', timeout=30))
if not u.get('ok'): raise SystemExit(f'upload url failed: {u.get("error")}')
urllib.request.urlopen(urllib.request.Request(u['upload_url'], data=open(img, 'rb').read(), method='POST'), timeout=60)
d = {'files': [{'id': u['file_id'], 'title': 'EOD Report'}], 'channel_id': 'D0C8KPYD4E6', 'initial_comment': text}
if thread: d['thread_ts'] = thread
call('files.completeUploadExternal', d); print(json.dumps({'ok': True}))
