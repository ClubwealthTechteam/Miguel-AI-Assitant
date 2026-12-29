#!/usr/bin/env python3
"""RFPB: Keap 'Remove from PB List' -> search all ProspectBoss ponds (READ-ONLY, never deletes) -> Keap tag swap.
Never signs out of a pond. Usage: python3 -I rfpb.py --creds creds.json --out result.json [--keap-writes] [--test-ids 1,2]"""
import json, subprocess, sys, time, datetime, re, argparse, difflib
KEAP = 'https://api.infusionsoft.com/crm/rest/v1'
PB = 'https://app1.prospectboss.com/api/'
TAG_REMOVE, TAG_30DAY = 20459, 23526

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
    d = re.sub(r'\D', '', s or '')
    return d[-10:] if len(d) >= 10 else None

def keap_holders(test_ids):
    if test_ids:
        ids = test_ids
    else:
        ids, url = [], f'{KEAP}/tags/{TAG_REMOVE}/contacts?limit=1000'
        while url:
            c, d = curl('GET', url)
            if c != 200: raise SystemExit(f'Keap tag read failed HTTP {c}')
            got = [x['contact']['id'] for x in d.get('contacts', [])]
            ids += got
            url = d.get('next') if got and len(got) == 1000 else None
    people = []
    for cid in ids:
        c, d = curl('GET', f'{KEAP}/contacts/{cid}?optional_properties=phone_numbers,tag_ids')
        if c != 200: people.append({'keap_id': cid, 'name': '?', 'phones': [], 'error': f'HTTP {c}'}); continue
        phones = sorted({p for p in (digits10(n.get('number')) for n in d.get('phone_numbers') or []) if p})
        people.append({'keap_id': cid, 'name': f"{d.get('given_name','')} {d.get('family_name','')}".strip(),
                       'phones': phones, 'has_30day': TAG_30DAY in (d.get('tag_ids') or [])})
    return people

def pond_label(agent, group):
    n = re.sub(r'\D', '', agent or '')
    n = f'{int(n):02d}' if n else '??'
    g = (group or '').strip()
    if re.match(r'^\d{6}-', g): g = g[7:].replace('-', '_')     # 270106-CHAR-NC-CON-B07 -> CHAR_NC_CON_B07
    g = re.sub(r'^(\d{4}-\d{2}(-\d{2})?_)+(\d+_)?', '', g)
    g = re.sub(r'_B\d+$', '', g).replace('_', ' ').strip()
    return f'{n} {g}'.strip()

# January Set 1 + Set 2 lists only (Miguel, 2026-12-29): PB group city code -> city in the Drive CSV names
CITY_FILES = {'ATL': 'AtlantaGA', 'GRNVL': 'GreenvilleSC', 'CHAR': 'CharlotteNC', 'GRNBR': 'GreensboroNC', 'DURH': 'DurhamNC',   # Set 1
              'NASH': 'NashvilleTN', 'MURF': 'MurfreesboroTN', 'MOBI': 'MobileAL', 'BIRM': 'BirminghamAL'}                      # Set 2
ALLOWED_REGIONS = set(CITY_FILES)

def group_region(group):
    g = (group or '').strip()
    m = re.match(r'^\d{6}-([A-Za-z]+)-([A-Za-z]{2})-', g)      # 2027 names, e.g. 270106-CHAR-NC-CON-B07 -> CHAR
    if m: return m.group(1).upper()
    g = re.sub(r'^(\d{4}-\d{2}(-\d{2})?_)+(\d+_)?', '', g)       # older names, e.g. 2026-12-08_11_AZ_Conso_B02 -> AZ
    return (g.split('_')[0] if g else '').upper()

def name_ok(keap_name, pb_name):
    k = re.findall(r'[a-z]+', (keap_name or '').lower()); p = re.findall(r'[a-z]+', (pb_name or '').lower())
    if not k or not p: return False
    near = lambda a, b: a == b or difflib.SequenceMatcher(None, a, b).ratio() >= 0.8
    return any(near(k[-1], t) for t in p) or (len(k[0]) > 2 and any(near(k[0], t) for t in p))   # same last name, or same first name (phone already matches)

def row_phones(r):
    keys = ['phonenumber'] + [f'alternatenumber{i}' for i in range(1, 11)]
    return {p for p in (digits10(str(r.get(k) or '')) for k in keys) if p}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--creds', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--keap-writes', action='store_true')
    ap.add_argument('--test-ids', default='')
    ap.add_argument('--list-phones', action='store_true')   # Keap read only: print {phone: name} for the Drive check, then exit
    ap.add_argument('--drive', default='')                  # drive.json = {phone: [Set 1/Set 2 csv titles that contain it]}
    a = ap.parse_args()
    creds = json.load(open(a.creds))
    test_ids = [int(x) for x in a.test_ids.split(',') if x.strip()]
    people = keap_holders(test_ids)
    if a.list_phones:
        print(json.dumps({ph: p['name'] for p in people for ph in p['phones']})); return
    drive = json.load(open(a.drive)) if a.drive else None
    res = {'run_at': datetime.datetime.now().isoformat(timespec='seconds'), 'mode': {'keap_writes': a.keap_writes, 'delete': False},
           'people': people, 'pond_errors': [], 'skipped': []}
    for p in people: p.update(found=[], deleted=[], delete_failed=[])
    today = datetime.date.today().isoformat()
    if any(p['phones'] for p in people):
        for user, pw in creds:
            c, d = curl('POST', PB + 'login', {'email': user, 'password': pw})
            tok = ((d or {}).get('authorisation') or {}).get('token'); uid = ((d or {}).get('user') or {}).get('id')
            if not tok:
                res['pond_errors'].append(f'{user}: login failed (HTTP {c})')
                for p in people: p['search_error'] = True
                continue
            H = [f'authorization: Bearer {tok}']
            for p in people:
                for ph in p['phones']:
                    body = {"menu": "/contacts", "count": 50, "page": 1, "field": "id", "value": "desc", "fromDate": "2015-01-01",
                            "toDate": today, "agentId": uid, "groupId": [], "tagId": [], "search": ph, "vendor": 0,
                            "vendorGroup": 0, "updatedAgentMail": ""}
                    c, d = curl('POST', PB + 'viewContact', body, H)
                    if c != 200 or (d or {}).get('status') != 'success':
                        res['pond_errors'].append(f'{user}: search failed (HTTP {c}) for {p["name"]}'); p['search_error'] = True; continue
                    rows = [r for r in ((d.get('data') or {}).get('data') or []) if ph in row_phones(r)]
                    if len(rows) > 3:
                        res['skipped'].append(f'{p["name"]} in {user}: {len(rows)} matches, not touched'); continue
                    for r in rows:
                        hit = {'pond': user, 'label': pond_label(r.get('agent') or user, r.get('groupname')), 'pb_id': r['id'],
                               'pb_name': (r.get('fullname') or f"{r.get('firstname','')} {r.get('lastname','')}").strip(),
                               'group': r.get('groupname'), 'created_on': r.get('created_on'), 'phone': ph}
                        p['found'].append(hit)
                        if (r.get('groupname') or '').strip().lower() in ('', 'default'):
                            hit['note'] = 'Default group (likely added by an ISA) - not touched'
                            res['skipped'].append(f'{p["name"]} in {user}: Default group, not touched'); continue
                        if group_region(r.get('groupname')) not in ALLOWED_REGIONS:
                            hit['note'] = 'Not a January Set 1/2 list (' + group_region(r.get('groupname')) + ') - not touched'
                            res['skipped'].append(f'{p["name"]} in {user}: not a January Set 1/2 list, not touched'); continue
                        if not name_ok(p['name'], hit['pb_name']):
                            hit['note'] = 'NAME MISMATCH (PB name: ' + hit['pb_name'] + ') - not touched, check by hand'
                            res['skipped'].append(f'{p["name"]} in {user}: name in PB is different, not touched'); continue
                        if drive is not None:
                            pn = int(re.sub(r'\D', '', user) or 0)
                            bm = re.search(r'-B(\d+)$', (r.get('groupname') or '').strip())   # PB name B## = the pond it was uploaded to
                            city = CITY_FILES.get(group_region(r.get('groupname')), '').lower()
                            files = [t for t in drive.get(ph, []) if city and city in t.lower()] if bm and int(bm.group(1)) == pn else []
                            if not files:
                                hit['note'] = 'Not in the January Drive list for this city/pond - not touched, check by hand'
                                res['skipped'].append(f'{p["name"]} in {user}: not in the January Drive list for this city/pond, not touched'); continue
                            hit['drive'] = files[0]
                    time.sleep(0.15)
            # never call logout / remove / disconnectUsers: ISAs share these logins
    # Keap tag swap: held back (retried next run) when any pond search failed or a delete failed for that person
    for p in people:
        p['keap_done'] = False
        if p.get('search_error') or p['delete_failed']: p['keap_error'] = 'held: PB search/delete incomplete, retry next run'
        elif a.keap_writes and not p.get('error'):
            if not p.get('has_30day'):
                c, _ = curl('POST', f'{KEAP}/tags/{TAG_30DAY}/contacts', {'ids': [p['keap_id']]})
                if c >= 300: p['keap_error'] = f'apply 30-day HTTP {c}'; continue
            c, _ = curl('DELETE', f'{KEAP}/tags/{TAG_REMOVE}/contacts/{p["keap_id"]}')
            p['keap_done'] = c < 300
            if c >= 300: p['keap_error'] = f'remove tag HTTP {c}'
    rows = []
    for p in people:
        ph = ', '.join(p['phones'])
        sw = 'Yes' if p['keap_done'] else (p['keap_error'] if p.get('keap_error') else 'No')
        if not p['found']:
            rows.append([today, p['keap_id'], p['name'], ph, 'NOT FOUND', '', '', 'Not in any pond', sw, '', '', '', ''])
        for h in p['found']:
            st = h.get('note') or ('Deleted' if any(d['pb_id'] == h['pb_id'] for d in p['deleted']) else
                 'DELETE FAILED' if any(d['pb_id'] == h['pb_id'] for d in p['delete_failed']) else 'Found - to delete')
            rows.append([today, p['keap_id'], p['name'], h.get('phone') or ph, h['label'], h['group'], h['created_on'], st, sw, h['pb_id'], h['pond'], '', h['pb_name']])
    res['log_rows'] = rows   # columns A-M; L (review messages) is filled in by the routine
    json.dump(res, open(a.out, 'w'), indent=1)
    s = {'contacts': len(people), 'found_in_ponds': sum(1 for p in people if p['found']), 'hits': sum(len(p['found']) for p in people),
         'deleted': sum(len(p['deleted']) for p in people), 'delete_failed': sum(len(p['delete_failed']) for p in people),
         'not_found': [p['name'] for p in people if not p['found']], 'no_phone': [p['name'] for p in people if not p['phones']],
         'keap_swapped': sum(p['keap_done'] for p in people), 'pond_errors': res['pond_errors'], 'skipped': res['skipped']}
    print(json.dumps(s, indent=1))
main()
