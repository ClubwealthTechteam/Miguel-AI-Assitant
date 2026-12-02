#!/usr/bin/env python3
"""Compiles ONE review list: the open (not yet approved) list's rows from the sheet + this run's new copies to delete.
Usage: python3 -I compile.py pending.json result.json combined.json
pending.json = [{"row": <sheet row>, "vals": [A..M values]}] (the open list's "Found - to delete" rows, or []).
Writes combined.json in the same shape as result.json; prints {"old": n, "new": n, "total": n}."""
import json, sys
pend, res, out = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), sys.argv[3]
people, order, seen = {}, [], set()
def person(kid, name, phones):
    k = str(kid)
    if k not in people:
        people[k] = {'keap_id': kid, 'name': name, 'phones': phones, 'found': [], 'deleted': [], 'delete_failed': []}; order.append(k)
    return people[k]
for p in pend:
    v = [str(x) for x in (list(p['vals']) + [''] * 13)[:13]]
    try: pb_id = int(float(v[9]))
    except ValueError: continue
    if pb_id in seen: continue
    seen.add(pb_id)
    person(v[1], v[2], [v[3]])['found'].append({'pond': v[10], 'label': v[4], 'pb_id': pb_id, 'pb_name': v[12] or v[2],
                                                'group': v[5], 'created_on': v[6], 'phone': v[3]})
for q in res['people']:
    new = [h for h in q.get('found', []) if not h.get('note') and h['pb_id'] not in seen]
    if not new: continue
    t = person(q['keap_id'], q['name'], q['phones'])
    for h in new: t['found'].append(h); seen.add(h['pb_id'])
comb = {'run_at': res['run_at'], 'people': [people[k] for k in order], 'pond_errors': res.get('pond_errors', []), 'skipped': res.get('skipped', [])}
json.dump(comb, open(out, 'w'), indent=1)
total = sum(len(p['found']) for p in comb['people'])
print(json.dumps({'old': len(seen) - (total - len(pend)) if False else len([p for p in pend]), 'new': total - len(pend), 'total': total}))
