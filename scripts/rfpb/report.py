#!/usr/bin/env python3
"""Builds the Slack review text ONLY from combined.json (the compiled list) and result.json (this run's notes).
Usage: python3 -I report.py combined.json result.json > messages.json"""
import json, sys, datetime
from zoneinfo import ZoneInfo
comb, res = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
now = datetime.datetime.now(ZoneInfo('America/Los_Angeles'))
day = now.strftime('%a %b ') + str(now.day); hm = now.strftime('%I:%M %p').lstrip('0')
dele = []
for p in comb['people']:
    for h in p['found']:
        if not h.get('note'): dele.append((p['name'], h.get('phone') or ', '.join(p['phones']), h['label'], h['group'], h['pb_name']))
notf, dflt = [], []
for p in res['people']:
    if not p.get('found'): notf.append((p['name'], ', '.join(p['phones']) or 'no phone in Keap'))
    for h in p.get('found', []):
        if h.get('note'): dflt.append((p['name'], h.get('phone') or ', '.join(p['phones']), h['label'], h['note']))
swapped = sum(bool(p.get('keap_done')) for p in res['people'])
held = [f"{p['name']} ({p['keap_error']})" for p in res['people'] if p.get('keap_error')]
def table(rows, cols):
    w = [max(len(str(x)) for x in [c] + [r[i] for r in rows]) for i, c in enumerate(cols)]
    line = lambda r: ' | '.join(str(x).ljust(w[i]) for i, x in enumerate(r))
    return [line(cols), '-+-'.join('-' * x for x in w)] + [line(r) for r in rows]
head = [f"*Remove from PB · list · updated {day}, {hm} PT*",
        f"{len(dele)} copies to delete in {len({r[0] for r in dele})} contacts. New tagged contacts are added to this one list every hour until it is approved. NOT deleted yet. :white_check_mark: React with the green check (Completed) on THIS message to approve - the routine then deletes exactly these rows at its next hourly run. No reaction = nothing is deleted.",
        f"This run: {len(res['people'])} Keap contacts had \"Remove from PB List\" → {swapped} swapped to \"PB | Removed | 30-Day Visible\"" + (f"; held back: {'; '.join(held)}" if held else '') + '.',
        "Every row comes straight from ProspectBoss's own search results (name in PB shown so you can check it is the same person)."]
dele.sort(key=lambda r: (r[2], r[0]))
msgs, body = [], table([(r[2], r[0], r[1], r[4], r[3]) for r in dele], ['Pond', 'Keap name', 'Phone', 'Name in PB', 'PB group']) if dele else ['(nothing to delete)']
chunks = [body[i:i + 22] for i in range(0, len(body), 22)] or [[]]   # small enough that Slack never splits a message
for i, c in enumerate(chunks):
    t = ('\n'.join(head) + '\n' if i == 0 else f"*Remove from PB · list · {day} (cont.)*\n") + '```\n' + '\n'.join(c) + '\n```'
    msgs.append(t)
tail = [f"*This run ({hm} PT) · not in any pond ({len(notf)}):* " + ('; '.join(f'{n} {ph}' for n, ph in notf) if notf else 'none'),
        f"*Left alone, NOT deleted ({len(dflt)}):* " + ('; '.join(f'{r[0]} {r[1]} ({r[2]}: {r[3]})' for r in dflt) if dflt else 'none'),
        f"*Problems:* " + ('; '.join(res.get('pond_errors', []) + [s for s in res.get('skipped', []) if 'matches, not touched' in s]) or 'none'),
        "Full log: LIST MAKING CHECKLIST → tab 'RFPB Auto Log'. Reply here if anything looks wrong."]
msgs.append('\n'.join(tail))
json.dump(msgs, sys.stdout)
