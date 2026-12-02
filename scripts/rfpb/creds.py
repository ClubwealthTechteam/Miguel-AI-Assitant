#!/usr/bin/env python3
"""Turns the saved get_values result for 'Remove From PB'!A6:B30 into creds.json [["bpond01","pw"],...] and deletes the raw file.
Usage: python3 -I creds.py creds_raw.json creds.json   (prints only the pond count, never a password)
creds_raw.json may be the values array itself or the full get_values result ({"values": [...]})."""
import json, sys, os
raw = json.load(open(sys.argv[1]))
vals = raw.get('values', []) if isinstance(raw, dict) else raw
rows = [[str(r[0]).strip(), str(r[1])] for r in vals if len(r) >= 2 and str(r[0]).strip().lower().startswith('bpond') and str(r[1])]
json.dump(rows, open(sys.argv[2], 'w'))
os.remove(sys.argv[1])
print(json.dumps({'ponds': len(rows)}))
