# data/

Your input data: spreadsheets, CSVs, measurements, downloads, anything your
scripts read. Use subfolders freely.

- Treat files here as originals: scripts read from `data/`, never write to it.
- Included in `python backup.py` by default. If your data is very large, remove
  `"data"` from `[backup].include` in `thesis.toml` and keep a copy elsewhere.
