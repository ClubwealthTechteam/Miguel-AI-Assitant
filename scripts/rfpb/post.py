#!/usr/bin/env python3
"""Posts the review to one DM: the PNG as the top-level message (the one to react ✅ to), then each text message as a thread reply.
Usage: python3 -I post.py <channel> review.png messages.json   -> prints {"channel":..., "ts":...}"""
import json, subprocess, sys, time, os
ch, png, msgs = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3]))
def api(method, data=None, form=None):
    a = ['curl', '-sS', '-m', '60', '-X', 'POST', f'https://slack.com/api/{method}']
    if data is not None: a += ['-H', 'content-type: application/json; charset=utf-8', '-d', json.dumps(data)]
    for k, v in (form or {}).items(): a += ['-F', f'{k}={v}']
    return json.loads(subprocess.run(a, capture_output=True, text=True).stdout or '{}')
up = api('files.getUploadURLExternal', form={'filename': os.path.basename(png), 'length': str(os.path.getsize(png))})
if not up.get('ok'): raise SystemExit('upload url failed: ' + str(up.get('error')))
r = subprocess.run(['curl', '-sS', '-m', '120', '-X', 'POST', up['upload_url'], '-F', f'file=@{png}'], capture_output=True, text=True)
fid = up['file_id']
done = api('files.completeUploadExternal', data={'files': [{'id': fid, 'title': 'Remove from PB review'}], 'channel_id': ch,
           'initial_comment': msgs[0].split('\n')[0] + '\nReact with the green check (Completed) on THIS message to approve. No reaction = nothing deleted.'})
if not done.get('ok'): raise SystemExit('complete upload failed: ' + str(done.get('error')))
ts = None
for _ in range(15):
    time.sleep(2)
    h = api('conversations.history', data={'channel': ch, 'limit': 10})
    for m in h.get('messages', []):
        if any(f.get('id') == fid for f in m.get('files', [])): ts = m['ts']; break
    if ts: break
if not ts: raise SystemExit('posted, but could not find the message ts for the image')
for t in msgs:
    p = api('chat.postMessage', data={'channel': ch, 'thread_ts': ts, 'text': t})
    if not p.get('ok'): raise SystemExit('thread reply failed: ' + str(p.get('error')))
print(json.dumps({'channel': ch, 'ts': ts}))
