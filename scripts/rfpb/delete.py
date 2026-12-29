#!/usr/bin/env python3
"""Deletes ONLY approved rows. Usage: python3 -I delete.py --creds creds.json --tasks tasks.json --out deleted.json
tasks.json = [{"row": 12, "pond": "bpond023", "pb_id": 24884973, "phone": "7031234567", "name": "Jane Huelle"}, ...]
Re-checks each contact (same id + same phone + not Default group) right before deleting, then searches again to confirm it is gone.
Never signs out of a pond. Stops after 2 failed deletes."""
import json, subprocess, time, datetime, re, argparse
PB = 'https://app1.prospectboss.com/api/'
def curl(method, url, body=None, headers=()):
    a = ['curl', '-sS', '-m', '45', '-X', method, url, '-H', 'content-type: application/json', '-H', 'accept: application/json']
    for h in headers: a += ['-H', h]
    if body is not None: a += ['-d', json.dumps(body)]
    for attempt in range(6):
        r = subprocess.run(a + ['-w', '\n%{http_code}'], capture_output=True, text=True)
        out, _, code = r.stdout.rpartition('\n')
        if code.isdigit() and int(code) < 500 and code not in ('000', '429'): break
        time.sleep(60 if code == '429' else 3 * (attempt + 1))
    try: data = json.loads(out) if out.strip() else {}
    except Exception: data = {'_raw': out[:200]}
    return int(code) if code.isdigit() else 0, data
def digits10(s):
    d = re.sub(r'\D', '', s or ''); return d[-10:] if len(d) >= 10 else None
def row_phones(r):
    return {p for p in (digits10(str(r.get(k) or '')) for k in ['phonenumber'] + [f'alternatenumber{i}' for i in range(1, 11)]) if p}
def group_region(group):
    g = (group or '').strip()
    m = re.match(r'^\d{6}-([A-Za-z]+)-([A-Za-z]{2})-', g)      # 2027 names, e.g. 270106-CHAR-NC-CON-B07 -> CHAR
    if m: return m.group(1).upper()
    g = re.sub(r'^(\d{4}-\d{2}(-\d{2})?_)+(\d+_)?', '', g)       # older names, e.g. 2026-12-08_11_AZ_Conso_B02 -> AZ
    return (g.split('_')[0] if g else '').upper()
ap = argparse.ArgumentParser(); ap.add_argument('--creds', required=True); ap.add_argument('--tasks', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--regions', default='ATL,GRNVL,CHAR,GRNBR,DURH,NASH,MURF,MOBI,BIRM')   # January Set 1 + Set 2 cities (Miguel, 2026-12-29)
a = ap.parse_args()
REGIONS = {x.strip().upper() for x in a.regions.split(',') if x.strip()}
creds = dict(json.load(open(a.creds))); tasks = json.load(open(a.tasks))
today = datetime.date.today().isoformat(); fails = 0; out = []
for pond in sorted({t['pond'] for t in tasks}):
    mine = [t for t in tasks if t['pond'] == pond]
    if fails >= 2 or pond not in creds:
        out += [{**t, 'result': 'Not attempted (stopped after failures)' if fails >= 2 else 'Not attempted (no login for pond)'} for t in mine]; continue
    c, d = curl('POST', PB + 'login', {'email': pond, 'password': creds[pond]})
    tok = ((d or {}).get('authorisation') or {}).get('token'); uid = ((d or {}).get('user') or {}).get('id')
    if not tok: out += [{**t, 'result': f'Not attempted (login failed HTTP {c})'} for t in mine]; continue
    H = [f'authorization: Bearer {tok}']
    for t in mine:
        if fails >= 2: out.append({**t, 'result': 'Not attempted (stopped after failures)'}); continue
        body = {"menu": "/contacts", "count": 50, "page": 1, "field": "id", "value": "desc", "fromDate": "2015-01-01", "toDate": today,
                "agentId": uid, "groupId": [], "tagId": [], "search": str(t['phone']), "vendor": 0, "vendorGroup": 0, "updatedAgentMail": ""}
        c, d = curl('POST', PB + 'viewContact', body, H)
        if c != 200: out.append({**t, 'result': f'Not attempted (search failed HTTP {c})'}); continue
        match = [r for r in ((d.get('data') or {}).get('data') or []) if r.get('id') == int(t['pb_id'])]
        if not match: out.append({**t, 'result': 'Already gone'}); continue
        r = match[0]
        if str(t['phone']) not in row_phones(r) or (r.get('groupname') or '').strip().lower() in ('', 'default') or group_region(r.get('groupname')) not in REGIONS:
            out.append({**t, 'result': 'Not deleted (contact changed since review)'}); continue
        c2, d2 = curl('DELETE', PB + f"deleteContact/{r['id']}", None, H)
        time.sleep(1.5)
        c3, d3 = curl('POST', PB + 'viewContact', body, H)
        still = c3 != 200 or any(x.get('id') == r['id'] for x in ((d3.get('data') or {}).get('data') or []))
        if still: fails += 1; out.append({**t, 'result': f'DELETE FAILED (HTTP {c2})', 'detail': str(d2)[:150]})
        else: out.append({**t, 'result': 'Deleted', 'at': datetime.datetime.now().strftime('%Y-%m-%d %H:%M')})
        time.sleep(0.3)
    # never call logout / remove / disconnectUsers: ISAs share these logins
json.dump(out, open(a.out, 'w'), indent=1)
print(json.dumps({k: sum(1 for x in out if x['result'].startswith(k)) for k in ['Deleted', 'Already gone', 'DELETE FAILED', 'Not deleted', 'Not attempted']}))
