# Remove from PB (RFPB) routine scripts

Used by the scheduled task "Remove from PB → review + ✅-approved PB deletes" (`trig_01BAMjY7z9qeBfQLsnuZ7KPZ`).
The routine fetches this folder from branch `claude/quirky-dijkstra-xjc37e` and runs the scripts exactly as committed.

- `creds.py`: turns the saved pond-login sheet values into `creds.json`, deletes the raw file.
- `rfpb.py`: Keap tag → ProspectBoss search (read-only) → Keap tag swap.
- `compile.py`, `report.py`, `reviewimg.py`, `post.py`, `delold.py`: build and post the single open review list.
- `delete.py`: deletes approved rows only. Run by Miguel in his own chat, not by the unattended routine.

Never commit pond passwords or `creds.json`.
