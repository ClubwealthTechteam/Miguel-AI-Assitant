#!/usr/bin/env python3
"""Renders the compiled review list as a PNG ONLY from combined.json. Usage: python3 -I reviewimg.py combined.json review.png  (prints the row count)"""
import json, sys, datetime
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont
res = json.load(open(sys.argv[1])); out = sys.argv[2]
now = datetime.datetime.now(ZoneInfo('America/Los_Angeles'))
day = now.strftime('%a %b ') + str(now.day) + ', ' + now.strftime('%I:%M %p').lstrip('0') + ' PT'
rows = []
for p in res['people']:
    for h in p['found']:
        if not h.get('note'): rows.append((h['label'], p['name'], h.get('phone') or ', '.join(p['phones']), h['pb_name'], h['group']))
rows.sort(key=lambda r: (r[0], r[1]))
F = '/usr/share/fonts/truetype/dejavu/'
mono = ImageFont.truetype(F + 'DejaVuSansMono.ttf', 17); bold = ImageFont.truetype(F + 'DejaVuSansMono-Bold.ttf', 17)
title = ImageFont.truetype(F + 'DejaVuSans-Bold.ttf', 24); sub = ImageFont.truetype(F + 'DejaVuSans.ttf', 17)
cols = ['#', 'Pond', 'Keap name', 'Phone', 'Name in ProspectBoss', 'PB group']
data = [[str(i + 1)] + list(r) for i, r in enumerate(rows)]
cw = [max(mono.getlength(str(x)) for x in [c] + [r[j] for r in data]) + 28 for j, c in enumerate(cols)]
W = max(int(sum(cw)) + 48, 1100); RH = 30; top = 110
H = top + RH * (len(data) + 1) + 60
img = Image.new('RGB', (W, H), 'white'); g = ImageDraw.Draw(img)
g.text((24, 22), f'Remove from PB · list · updated {day}', font=title, fill='#1F3864')
g.text((24, 62), f'{len(rows)} copies to delete in {len({r[1] for r in rows})} contacts (January Set 1 + 2 only). New contacts are added here until approved. React with the green check (Completed) on this message to approve.', font=sub, fill='#333')
y = top; g.rectangle([24, y, W - 24, y + RH], fill='#1F3864'); x = 24
for j, c in enumerate(cols): g.text((x + 12, y + 5), c, font=bold, fill='white'); x += cw[j]
for i, r in enumerate(data):
    y += RH
    if i % 2: g.rectangle([24, y, W - 24, y + RH], fill='#EEF2F8')
    x = 24
    for j, v in enumerate(r): g.text((x + 12, y + 5), str(v), font=mono, fill='#111'); x += cw[j]
g.line([24, y + RH, W - 24, y + RH], fill='#999')
g.text((24, y + RH + 18), 'Same table as text in the thread (copyable). Full log: LIST MAKING CHECKLIST → RFPB Auto Log.', font=sub, fill='#666')
img.save(out); print(len(rows))
