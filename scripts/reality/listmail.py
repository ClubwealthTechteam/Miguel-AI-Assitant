#!/usr/bin/env python3
"""Builds the daily REality list email for Jessica (cc Mona) and its CSV.
Usage: python3 -I listmail.py people.json out_dir
people.json = [{"first","last","company","phone","email","city","state"}, ...] (from Keap; nothing invented here)
Writes out_dir/email.html and out_dir/export_REality_<MM-DD-YY>.csv; prints {"count": n, "csv": path}."""
import json, sys, os, csv, html, datetime, zoneinfo
people = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
today = datetime.datetime.now(zoneinfo.ZoneInfo('America/Los_Angeles'))
e = lambda s: html.escape(str(s or ''))
COLS = [('First Name', 'first'), ('Last Name', 'last'), ('Company Name', 'company'), ('Phone 1', 'phone'), ('Email', 'email'), ('City', 'city'), ('State', 'state')]
path = os.path.join(out, f'export_REality_{today:%m-%d-%y}.csv')
with open(path, 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow([c for c, _ in COLS]); [w.writerow([p.get(k, '') or '' for _, k in COLS]) for p in people]
TH = 'padding:8px 10px;background:#14284B;color:#ffffff;font-weight:bold;text-align:left;border:1px solid #14284B;white-space:nowrap'
TD = 'padding:8px 10px;border:1px solid #e5e5e5;vertical-align:top'
head = ''.join(f'<th style="{TH}">{c}</th>' for c, _ in COLS)
rows = ''.join('<tr style="background:%s">' % ('#ffffff' if i % 2 == 0 else '#f6f8fb') + ''.join(f'<td style="{TD}">{e(p.get(k))}</td>' for _, k in COLS) + '</tr>' for i, p in enumerate(people))
n = len(people)
body = f'''<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#ffffff;"><tr><td align="left" style="padding:24px 20px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:900px;font-family:Arial,Helvetica,sans-serif;font-size:15px;line-height:1.6;color:#222222;">
<tr><td style="padding:0 0 14px 0;">Hi Mona,</td></tr>
<tr><td style="padding:0 0 16px 0;">Here's the list of clients we emailed recently ({n} {"person" if n == 1 else "people"}). The same list is attached as a spreadsheet. Thanks!</td></tr>
<tr><td style="padding:0 0 22px 0;"><table role="presentation" cellpadding="0" cellspacing="0" style="border-collapse:collapse;font-size:13px;width:100%;"><tr>{head}</tr>{rows}</table></td></tr>
<tr><td style="padding:0 0 4px 0;">Make it a GREAT Day!</td></tr>
<tr><td style="padding:14px 0 0 0;border-top:1px solid #e5e5e5;font-size:14px;line-height:1.5;color:#444444;">
<strong style="color:#14284B;font-size:15px;">Amrissa "Am" Marbella</strong><br>Client Care · Club Wealth<br>
<a href="mailto:Admin.ClientCare@clubwealth.com" style="color:#1a5fb4;">Admin.ClientCare@clubwealth.com</a><br>(253) 242-6028<br>
<em style="color:#777777;">"No SUCCESS in the WORLD can compensate for failure in the HOME"</em></td></tr>
</table></td></tr></table>'''
open(os.path.join(out, 'email.html'), 'w').write(body)
open(os.path.join(out, 'preview.html'), 'w').write(f'<html><body style="margin:0;background:#fff"><div id="r" style="width:900px">{body}</div></body></html>')
print(json.dumps({'count': n, 'csv': path}))
