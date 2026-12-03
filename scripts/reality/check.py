#!/usr/bin/env python3
"""REality check (Keap read-only). The Keap key is added by the environment; never add an Authorization header.
Usage:
  python3 -I check.py problems            -> {"problems": [{"id","first","last","tagged_at"}], "checked": n}
      people tagged Recruiting Interested (22503) in the last 3 days, more than 60 min ago, with no "Intro to REality (Recruiting)" email.
  python3 -I check.py list --since <ISO>  -> writes people.json for listmail.py; prints {"count": n}
      everyone whose intro email was sent after <ISO> (and who still has the tag)."""
import json, sys, urllib.request, datetime, time
API = 'https://api.infusionsoft.com/crm/rest/v1'
SUBJECT = 'Intro to REality (Recruiting)'
def get(path):
    for i in range(4):
        try: return json.load(urllib.request.urlopen(API + path, timeout=60))
        except Exception as e:
            if i == 3: raise
            time.sleep(3 * (i + 1))
def ts(s): return datetime.datetime.fromisoformat(s.replace('Z', '+00:00')) if s else None
now = datetime.datetime.now(datetime.timezone.utc)
tagged, off = [], 0
while True:
    d = get(f'/tags/22503/contacts?limit=1000&offset={off}'); cs = d.get('contacts', [])
    tagged += cs
    if len(cs) < 1000: break
    off += 1000
def intro_sent(cid):
    ems = get(f'/emails?contact_id={cid}&limit=200').get('emails', [])
    ds = [ts(m.get('sent_date')) for m in ems if (m.get('subject') or '').strip() == SUBJECT and m.get('sent_date')]
    return max(ds) if ds else None
mode = sys.argv[1]
if mode == 'problems':
    recent = [c for c in tagged if ts(c.get('date_applied')) and now - datetime.timedelta(days=3) <= ts(c['date_applied']) <= now - datetime.timedelta(minutes=60)]
    probs = []
    for c in recent:
        if not intro_sent(c['contact']['id']):
            probs.append({'id': c['contact']['id'], 'first': c['contact'].get('first_name') or '', 'last': c['contact'].get('last_name') or '', 'tagged_at': c['date_applied']})
    print(json.dumps({'problems': probs, 'checked': len(recent)}))
elif mode == 'list':
    since = ts(sys.argv[sys.argv.index('--since') + 1])
    cand = [c for c in tagged if ts(c.get('date_applied')) and ts(c['date_applied']) >= since - datetime.timedelta(days=3)]
    people = []
    for c in cand:
        sent = intro_sent(c['contact']['id'])
        if not sent or sent <= since: continue
        x = get(f"/contacts/{c['contact']['id']}?optional_properties=company,phone_numbers,addresses,email_addresses")
        ph = (x.get('phone_numbers') or [{}])[0].get('number', '')
        ad = next((a for a in x.get('addresses') or [] if a.get('field') == 'BILLING'), (x.get('addresses') or [{}])[0])
        em = (x.get('email_addresses') or [{}])[0].get('email', '')
        people.append({'id': x['id'], 'first': x.get('given_name', ''), 'last': x.get('family_name', ''), 'company': (x.get('company') or {}).get('company_name', ''),
                       'phone': ph, 'email': em, 'city': ad.get('locality', ''), 'state': ad.get('region', ''), 'sent': sent.isoformat()})
    people.sort(key=lambda p: p['sent'])
    json.dump(people, open('people.json', 'w'), indent=1)
    print(json.dumps({'count': len(people)}))
