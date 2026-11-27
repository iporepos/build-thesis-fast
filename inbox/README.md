# inbox/

Drop anything you bring into the project here, without worrying where it belongs:
your advisor's annotated PDF, a figure from a co-author, a spreadsheet, a Word
draft, your university's logo, a template from the graduate program.

Then ask Claude to sort it, for example: *"sort the inbox"* or *"I put my
advisor's comments in the inbox"*. Claude looks at each file, proposes where it
goes and what to do with it, and moves it only after you agree:

| What | Where it goes |
|---|---|
| figures, photos, logos | `thesis/images/` |
| data (spreadsheets, CSV, rasters...) | `data/`, registered under `[data]` in `thesis.toml` |
| papers and reports to cite | `references/inbox/`, then `python parse_refs.py` |
| advisor or committee feedback | read with you; decisions logged in `agents/MEMORY.md` |
| text drafts (Word, notes) | used as material for your chapters, with you |

Nothing here is deleted without asking. Files stay until they are sorted.
Backups (`python backup.py`) include this folder; snapshots do not.
