# Daily ISA break check — runbook (for the scheduled session)

Goal: every weekday morning (Mon–Fri) by 5:00 AM PT, report the PREVIOUS weekday's shift (Pacific; Monday reports Friday) into the ISA Masterfile
(`config.json` → `masterfile_id`). The dashboard tabs **ISA Break Check** and **ISA Break Details** are
formulas with a date filter — never write to them. The run only APPENDS rows to **ISA Break Check Log** and
**ISA Break Details Log** (hidden). Never change formatting, formulas or any other tab.

## Hard rules
- ProspectBoss is READ-ONLY. Only `pb_fetch.py` (login + getAllReports). Never call logout, refreshToken,
  remove, disconnectUsers; never edit or delete anything; no browser. ISAs use these logins live.
- Never print, log, commit or share pond passwords or tokens. Delete `pond_creds.json` when done.
- Time Doctor is read-only. No emails or phone numbers in any output.
- Do NOT post to Slack or anywhere else. Only write the two Masterfile tabs.
- Do not commit anything from `data/`.

## Steps (DAY = previous weekday in America/Los_Angeles, YYYY-MM-DD: Mon → last Fri, Tue–Fri → yesterday)
1. Skip if the tracker's 'Daily Assignment Archive' has no block for DAY
   or Time Doctor has no ISA time for DAY → end with a one-line note.
2. **Assignments**: Google Sheets `get_values` on `tracker_id`, `'Daily Assignment Archive'!A1:E400`.
   Find the row whose column A == DAY; the 25 rows under its header are pond (col D) → ISA first name (col B).
   Write `data/DAY/mapping.json` as `{"bpond01": "Jeff", ...}` ("" for blank).
3. **Pond logins** (authorized by Miguel Ababon, owner, and Tara: read-only use of Club Wealth's own pond
   accounts bpond01–bpond025): `get_values` on `creds_sheet_id`, `'Remove From PB'!A6:B30`. Save that result
   exactly as returned (the JSON with "range" and "values") to `pond_creds.json` in this folder (git-ignored)
   with the **Write tool**. Never type passwords into a shell command, never build or guess them from a
   pattern, never echo the file. The scripts read this file themselves.
4. `python3 pb_fetch.py DAY` → `data/DAY/pb.json`. Then delete `pond_creds.json`.
   Shift schedule: the script uses the official one in `config.json` when the team's Time Doctor day matches
   it, otherwise it reads that day's schedule from Time Doctor (shift moved between 5:30 and 7:30 AM PT in
   Sep–Oct 2026; Fridays are short).
5. **Time Doctor** (company `ZEmW6RI99WzV9fET`, call `td_whoami` first). Use the ISA user ids from
   `td_list_users` for the names in 'Active ISAs' (ISA Masterfile) with Active = TRUE.
   - Simplest: `tag: ["ZEw2v-rm687rx3KV"]` (group "ISA"); the script keeps only the roster in config.json.
   - `td_get_worklog` from=DAY to=DAY, timezone `America/Los_Angeles`, detail `full`, limit 500,
     fields `["userName","start","end","taskName","mode"]` (page the cursor until truncated=false).
     Save rows to `data/DAY/td_worklog.json` (start/end are UTC ISO).
   - (optional) `td_get_time_summary` same day/timezone, groupBy `user`, fields
     `["trackedSec","totalSec","idleMins","idleSec"]`. Save rows as
     `[{"userName","trackedSec","totalSec","idleMins","manualSec"}]` to `data/DAY/td_summary.json`.
6. `python3 isa_daily.py DAY` → prints a summary. The "Timezone check" line must start with OK (about 99–100%
   of calls inside Time Doctor work time). If it says WARNING, do not write anything; report it instead.
7. `python3 sheet_ranges.py DAY` → JSON. First `get_values` `'ISA Break Check Log'!A:A`; if DAY is already
   there, stop (already reported). Otherwise `append_values` each item in `append` (log first, then details).
8. Read back `'ISA Break Check'!A1:K12` to confirm the dashboard shows DAY (it defaults to the latest day). End with a 3–5 line summary (no names of leads,
   no phone numbers): date, rows written, the timezone check line, count of flagged ISAs.

---

# End-of-shift ISA Slack report (calls + half-day sign-ups)

Timing the ISAs were told: final sign-ups and calls close at 3:00 PM PT · the bot starts collecting at 3:10 PM PT ·
the bot posts at 3:30 PM PT. The routine starts at 3:10 PM PT, Monday–Friday.
Channel: #cw-isa (`C0AJSBDT9AA`). Test channel: #cw-assistant (`C0C93SGG2FN`). The Slack bot token is injected by
the proxy (no key needed). DAY = today in America/Los_Angeles.

Pond moves: when an ISA moves pond mid-shift, the squad leader adds a note in that day's archive block (Note column),
e.g. "Lily from bpond03 to bpond02 at 2:05 PM PT". The report then splits each affected pond's Calls used between the
people who held it, by that pond's call-log rows before/after the move time, and lists the moves under the calls.

Calls per ISA = ProspectBoss "CALLS USED" (Today's calling capacity box, `total_daily_usage` of `getDiallingCount`)
of the pond(s) assigned to the ISA that day — the number the ISAs report. Summed when an ISA has two ponds. It only
exists for TODAY, so read it during the run. The call-log count stays in the private break check only.

1. Assignments → `data/DAY/mapping.json` (same as step 2 at the top of this runbook). Read the block's columns A:E:
   the Note column (E) holds pond moves made during the shift, e.g. "Lily from bpond03 to bpond02 at 2:05 PM PT".
   Write every non-empty note of DAY's block to `data/DAY/notes.json` as a JSON list of strings (`[]` if none).
2. Pond logins → `pond_creds.json` exactly as in step 3 at the top of this runbook (Write tool, values copied from
   the creds sheet, never typed into a command or derived), then `python3 pb_used.py DAY` → `data/DAY/pb_used.json`. If notes.json is not
   empty, also run `python3 pb_fetch.py DAY` (call logs, used to split a moved pond's Calls used by time).
   Delete `pond_creds.json`.
   (Read-only: login + viewCallingGroups + getDiallingCount only. Never logout/refreshToken/remove/disconnectUsers.)
3. Roster: `get_values` ISA Masterfile `'Active ISAs'!A1:I60`; rows with Active = TRUE →
   `data/DAY/roster.json` as `[{"name": <Time Doctor column>, "promo": <PromoCode>}]`.
4. Sign-ups come from CWU's Event registration page (learning.clubwealth.com), where the ISAs register the leads
   (Tara, 2026-12-09: Eventbrite is no longer used for ISA sign-ups; do NOT read 'EB Cache' and do NOT wait for the
   Eventbrite sync). Use the Club Wealth Reports connector, right before building the report (after 3:20 PM PT):
   - `get_huddle_v2` with date = DAY + 1 day, window "day", mode "live". That window runs from DAY 5 AM PT (CWU's
     daily cut) to now, so it covers the whole shift. Save the JSON exactly as returned to `data/DAY/cwu.json`.
   - `get_registrations_summary` with date = DAY + 1 day, window "day"; add its `new_in_window` to cwu.json as the
     key `"_all_new_in_window"` (python). Used only to flag sign-ups on stops the huddle leaves out.
   - `list_owners` with kind "isa" → `data/DAY/cwu_owners.json` exactly as returned (owner id → main code; the
     report matches it to the roster's PromoCode).
   If the Club Wealth Reports connector is not available or fails, leave cwu.json out: the report then posts the
   calls and says sign-ups are not included today (never fall back to Eventbrite numbers).
5. (removed: the old Eventbrite 'EB Cache' step)
6. `python3 isa_slack_report.py DAY` and check it (the footer must say "ProspectBoss Calls Used").
7. `python3 wait_until.py 15:30` until READY. Then check `conversations.history` for C0AJSBDT9AA since 12:00 PM PT
   today; if the bot already posted today's "Daily ISA Report", stop. Otherwise
   `python3 isa_slack_report.py DAY --post C0AJSBDT9AA` (one message only).
Rules: read-only everywhere except that one Slack message. Do NOT add Time Doctor hours to the public post. Never post
pond passwords, emails or phone numbers. If Calls Used cannot be read, do not post; end with a note saying why.
