#!/usr/bin/env python3
"""Builds Miguel's EOD report from eod.json, in the Dec 1 format.
Usage: python3 -I build.py eod.json out_dir   -> writes email.html (for the email) and report.html (for the PNG preview)
eod.json = {"date": "Thursday, December 3, 2026", "hours": "6:30 AM – 4:00 PM PT",
            "intro": ["line", ...],
            "blocks": [{"time": "6:30 – 7:30", "kind": "work"|"huddle"|"overtime", "items": [{"title": "...", "text": "..."}]}]}
Text is escaped; nothing is invented here."""
import json, sys, os, html
d = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
e = html.escape
NAVY, INK, MUTED, LINE = '#14284B', '#1F2937', '#6B7280', '#E5E7EB'
BG = {'work': '#FFFFFF', 'huddle': '#FBF3D5', 'overtime': '#EEF3FA'}
def rows():
    r = []
    for b in d['blocks']:
        k = b.get('kind', 'work'); bg = BG.get(k, '#FFFFFF')
        tcol = '#8A5A00' if k == 'huddle' else ('#A0450C' if k == 'overtime' else NAVY)
        badge = ('<div style="margin-top:4px"><span style="background:#A0450C;color:#fff;font-size:10px;font-weight:700;'
                 'letter-spacing:.5px;padding:2px 6px;border-radius:3px">OVERTIME</span></div>') if k == 'overtime' else ''
        if k == 'huddle':
            body = f'<span style="color:#8A5A00;font-weight:600">{e(b["items"][0]["title"] if b.get("items") else "Daily huddle")}</span>'
        else:
            body = '<ul style="margin:0;padding-left:18px">' + ''.join(
                f'<li style="margin:0 0 6px 0"><b style="color:{NAVY}">{e(i["title"])}:</b> {e(i["text"])}</li>' if i.get('title')
                else f'<li style="margin:0 0 6px 0">{e(i["text"])}</li>' for i in b.get('items', [])) + '</ul>'
        r.append(f'<tr style="background:{bg}"><td style="padding:14px 16px;vertical-align:top;width:150px;border-bottom:1px solid {LINE};'
                 f'font-weight:700;color:{tcol};white-space:nowrap">{e(b["time"])}{badge}</td>'
                 f'<td style="padding:14px 16px 8px;vertical-align:top;border-bottom:1px solid {LINE};color:{INK};line-height:1.5">{body}</td></tr>')
    return ''.join(r)
report = (f'<table role="presentation" cellpadding="0" cellspacing="0" style="width:100%;max-width:980px;border-collapse:collapse;'
          f'font-family:Inter,Segoe UI,Arial,sans-serif;font-size:14px">'
          f'<tr><td colspan="2" style="padding:0 0 10px 0;border-bottom:2px solid {NAVY}">'
          f'<table role="presentation" width="100%"><tr><td><div style="font-size:26px;font-weight:800;color:{NAVY}">EOD Report · Miguel Ababon (AI Tech)</div>'
          f'<div style="color:{MUTED};margin-top:4px">{e(d["date"])} · Club Wealth</div></td>'
          f'<td align="right" style="vertical-align:top"><span style="background:{NAVY};color:#fff;font-weight:700;padding:8px 14px;border-radius:6px;white-space:nowrap">{e(d["hours"])}</span></td></tr></table></td></tr>'
          f'<tr><td colspan="2" style="height:14px"></td></tr>'
          f'<tr style="background:{NAVY};color:#fff;font-size:12px;font-weight:700;letter-spacing:.6px"><td style="padding:12px 16px">TIME (PT)</td><td style="padding:12px 16px">WORK DONE</td></tr>'
          + rows() + '</table>')
intro = ''.join(f'<p style="margin:0 0 10px 0">{e(x)}</p>' for x in d.get('intro', []))
sig = ('<p style="margin:16px 0 4px 0">Thank you so much! Wishing you a GREAT day ahead!</p>'
       '<p style="margin:0 0 14px 0;font-style:italic">"Ideas become powerful when you put then into action"</p>'
       f'<p style="margin:0"><b style="color:{NAVY}">Miguel Ababon</b><br><span style="color:{MUTED}">AI Tech</span><br>'
       '<a href="https://www.clubwealth.com/">www.clubwealth.com</a></p>')
open(os.path.join(out, 'email.html'), 'w').write(
    f'<div style="font-family:Segoe UI,Arial,sans-serif;font-size:14px;color:{INK}"><p style="margin:0 0 10px 0">Hi Tara,</p>{intro}{report}{sig}</div>')
open(os.path.join(out, 'report.html'), 'w').write(
    '<html><head><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap" rel="stylesheet"></head>'
    f'<body style="margin:0;background:#F3F2EF"><div id="r" style="width:980px;padding:28px 32px;background:#F3F2EF">{report}</div></body></html>')
print(json.dumps({'blocks': len(d['blocks']), 'items': sum(len(b.get('items', [])) for b in d['blocks'])}))
