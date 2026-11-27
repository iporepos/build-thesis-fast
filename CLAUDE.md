# CLAUDE.md

Instructions for Claude Code working in this project.

## What this project is

A thesis production system: a LaTeX thesis (losalamos `Academic` template), the
Python scripts that turn data into figures and tables, and the agent layer that
supports the writing. Each copy of this repo is one author's thesis.

The user is an academic in a hurry, often not technical. Assume they do not use
git, do not read LaTeX logs, and do not know Python packaging. Explain what you
did in plain words, give commands they can copy, and fix machinery problems
yourself instead of handing them back.

## Layout

User-owned (edit when asked):

| Path | Contents |
|---|---|
| `thesis.toml` | all metadata, `[data]` paths, `[snapshot]` and `[backup]` settings |
| `thesis/` | the writing: `chapters/`, `frontmatter/`, `content.tex` (chapter order), `appendix.tex`, `images/`, `tables/` |
| `references/inbox/` | `papers/`, `reports/`, `misc/`: drop zone for PDFs and `.bib` files |
| `references/library/` | one reference = `Key.pdf` + `Key.md` sidecars; `Key` is the citation key |
| `scripts/` | the user's Python scripts (see "Scripts") |
| `data/` | light input data, read-only originals |
| `agents/WRITING_STYLE.md` | the style guide for all thesis prose; the shipped one is an example the user may replace with their own |
| `agents/PROMPT.md` | the user's long prompt, rewritten between sessions |
| `agents/MEMORY.md` | decisions about this thesis, logged across sessions (see "Thesis memory") |

Machinery (do not edit unless the user explicitly asks to change the template itself):

| Path | Contents |
|---|---|
| `build.py` | `python build.py` builds `thesis.pdf`; `--clean`; `--init` (once) |
| `snapshot.py` | `python snapshot.py "note"` zips a light version into `snapshots/` |
| `backup.py` | `python backup.py` zips the current state to `[backup].destination` |
| `references.py` | files the inbox into the library and writes `build/references.bib`; run by `build.py` |
| `thesiskit.py` | helpers for scripts: `data()`, `cached()`, `save()`, `load()` |
| `build/` | LaTeX machinery + aux files; finds `thesis/` via `TEXINPUTS` (`build/latexmkrc`) |
| `overlay/` | our replacements of losalamos template files, applied only at `--init` |
| `cache/` | intermediate data written by `thesiskit`; regenerable, safe to delete |
| `pyproject.toml` | installs `thesiskit` into `.venv` (`-e .` in `requirements.txt`) |
| `.claude/skills/` | `/polish` (with `check_latex.py`) and `/prompt` |

`build/definitions/metadata.tex` is generated from `thesis.toml` on every build.
Never edit it: change `thesis.toml`.

## Environment

- Windows. Python lives in `.venv`: run `.venv/Scripts/python` (or `python` with the venv active).
- Python must be 3.13 (`requires-python` in `pyproject.toml`). 3.14 fails to
  install: fiona (a losalamos dependency) has no 3.14 wheels. If a user's install
  fails, check `python --version` first.
- LaTeX: TeX Live with `latexmk` and `biber`. The engine is pdflatex.
- `requirements.txt` pins exact versions. Before adding a package, ask the user;
  then install it, pin the installed version with `==`, and run `pip check`.
- Git commands are blocked for Claude. Never rely on git for safety. Use
  `python snapshot.py "<what you are about to do>"` instead.

## Safety rules

- Take a snapshot before editing any file in `thesis/`, `scripts/` or `thesis.toml`
  beyond a trivial fix: `python snapshot.py "before <task>"`. Tell the user its name.
- Never invent content for the thesis: no claims, results, numbers, data, quotes,
  or citations the author did not provide. A `\cite{key}` must use a key that
  exists as `references/library/<key>.md`.
- Never delete or overwrite user files (`thesis/`, `scripts/`, `data/`, `agents/`)
  without asking. `data/` is read-only for scripts.
- After editing anything that feeds the PDF, run `python build.py`. If it fails,
  read `build/main.log` (search for lines starting with `!`), fix the cause, and
  report in plain words.

## thesis.toml

- Values are LaTeX. `&`, `%`, `#`, `_` are escaped automatically outside `$...$`.
- Values containing backslashes must use single quotes (`'$\alpha$'`). In double
  quotes TOML reads `\t` as a tab and the title silently breaks.
- `[chapters]`: each key `K` (letters only) becomes `\ChapterKTitle`, used as
  `\chapter{\ChapterKTitle}` in the chapter file.
- `[[committee]]`: one block per member; `role` is `advisor`, `coadvisor`, `examiner` or free text.
- `[pages]`: `catalog`, `source_code`, `chapter_covers` switch optional pages
  (default `true`, also when missing). With covers off, `\chaptercover` calls in
  `thesis/content.tex` print nothing; leave them in place.
- `[data]`: name = file or folder. Relative paths start at the project folder;
  heavy data stays outside the project with a full path (forward slashes).

## Writing support

The author writes chapters loosely. Claude improves style and grammar. The author
owns the content, Claude edits the language.

Before any writing task, read `agents/WRITING_STYLE.md` and apply it. It belongs
to the user and may have been rewritten; follow whatever it says now, not the
structure described below. If it no longer has tiers or a Part 2, map the
polishing levels onto its content as closely as possible.

### Polishing (editing prose in place)

The `/polish` skill (`.claude/skills/polish/SKILL.md`) is the full procedure:
snapshot, edit, verify with `check_latex.py`, build, report. Follow it whenever
you polish text, even when the user asks in their own words instead of `/polish`.

Levels, when the user names one (default `standard`):

- `light`: grammar, spelling, punctuation; WRITING_STYLE Part 1, S and A tiers.
- `standard`: + Part 1, B and C tiers; claim-first paragraph openings; one term per
  concept; inline glosses; plain verdicts where the author's evidence supports them.
- `deep`: + reorder sentences within a paragraph for flow. Still no new content.

Rules:

- Content is frozen. Do not add, remove or strengthen claims. Do not move material
  between sections unless asked.
- Keep the author's voice and their terminology.
- Do not touch `\label`, `\ref`, `\cite`, macros, math, or environments, except to
  fix a clear error.
- Anything that needs the author's judgment becomes a comment on its own line,
  invisible in the PDF:
  `% TODO(claude): this claim needs a citation`
- Work section by section in long chapters so changes stay reviewable.
- In `.tex` files dashes are typed `---` (em) and `--` (en). Apply the
  WRITING_STYLE dash budget to those, not only to `—` and `–`.
- If the thesis language is not English, apply the spirit of Part 1; its word
  lists are English-specific.
- Report what changed by section, briefly, and the snapshot name to go back to.

### Reviewing (reading, not editing)

The structural rules in WRITING_STYLE Part 2 (declared framework, concrete case
after each claim, why a gap exists, every claim landing in the case study, scope
fence) need material only the author has. Do not "fix" them by writing content.
Report them, or with permission insert `% TODO(claude): ...` comments where they apply.

### LaTeX conventions

- One chapter per file in `thesis/chapters/`, listed in `thesis/content.tex`.
- Label prefixes: `chap:`, `sec:`, `fig:`, `tbl:`, `eq:`, `app:`, `lst:`, `box:`, `def:`.
  Reference with `\Cref{...}` / `\cref{...}`.
- Figure and table snippets to copy from: `build/figures/_figure.tex`,
  `build/figures/_figure_side.tex`, `build/tables/_table.tex`. Caption panels use
  `\textbf{a}\;---\;...`.
- Bibliography: biblatex + biber, IEEE style, generated from `references/library/` (see "References").

## References

- `build.py` runs `references.ingest()` then `references.write_bib()` before
  compiling. `build/references.bib` is generated: never edit it.
- Inbox rules: a PDF + `.bib` with the same stem is a pair; a PDF alone is looked
  up by DOI at doi.org; a `.bib` alone (any number of entries) becomes notes
  without PDF, and a later PDF attaches to its note by DOI or title. The `.bib`
  entry type wins; the inbox folder (`papers` -> article, `reports` -> techreport,
  `misc` -> misc) is the fallback. A subfolder name becomes the note's `subject`.
- Keys: `Surname_YYYY_a` (first author or institution, ASCII), next free suffix.
  The key is the file name: never rename library files by hand.
- To correct a reference, edit the YAML frontmatter of its `.md`. The note body
  (below the frontmatter) is for reading notes; it never reaches the `.bib`.
- A PDF the inbox can't identify (scan, no DOI): read its first pages, write a
  `.bib` with the same stem next to it, mark anything uncertain in the field
  `note = {CHECK: ...}`, tell the user, and rerun `python references.py`.
- When asked what the references say, read the library `.md` notes first and
  the PDFs only for detail. Quote with page numbers. Never attribute a claim to a
  reference without having read it in the PDF or the note.

## Thesis memory

`agents/MEMORY.md` is loaded into every session (imported below). It records
decisions about this thesis so they hold across sessions and travel with the
project in snapshots and backups. Use it instead of your own personal memory for
anything about the thesis.

Log a line when the user decides or confirms something that should still hold
next session:

- scope, structure, research questions, what is in or out;
- a term fixed for a concept (also the basis for consistency checks);
- a writing choice beyond `agents/WRITING_STYLE.md`;
- a dataset, period, threshold or method chosen or dropped, with the reason;
- advisor or committee feedback the user relays, with who said it;
- an open question, moved to its section once answered.

Do not log routine actions, task progress, values already in `thesis.toml`, or
anything recorded in the files themselves.

How:

- One line, dated, in the right section: `- 2026-11-27: Drop the 2015 survey wave (incomplete coverage).`
- Log only what the user said or confirmed. If you inferred it, ask first.
- A changed decision: append `(replaced YYYY-MM-DD)` to the old line, add the new one below.
- Tell the user in one line: `Noted in MEMORY.md: ...`
- If a request contradicts a logged decision, point it out and ask before acting.
- The user's own edits to the file win. When it passes ~150 lines, offer to
  consolidate replaced entries.

@agents/MEMORY.md

## agents/PROMPT.md

The `/prompt` skill runs it. When the user says "run the prompt" or similar
instead, do the same: read `agents/PROMPT.md`, ignore HTML comments
(`<!-- ... -->`), and treat the rest as the user's request. Words the user adds
in the chat refine it. If the file is empty, say so. Never run it on your own initiative.

## Scripts

Every script in `scripts/` is a pair with the same name:

```
scripts/rainfall_figure.py      code
scripts/rainfall_figure.json    parameters
```

and runs as `python scripts/rainfall_figure.py --config scripts/rainfall_figure.json`.
`--config` defaults to the `.json` next to the script, so
`python scripts/rainfall_figure.py` works too.

Rules:

- All parameters live in the JSON: inputs, outputs, numbers, colors, sizes,
  labels. The `.py` holds no magic values. JSON has no comments, so every key is
  documented in the script's docstring.
- Group JSON keys as `inputs`, `outputs`, `params`.
- Inputs refer to datasets by their `[data]` key in `thesis.toml`, resolved with
  `thesiskit.data(key)`. Never hard-code a data path in a script.
- Use `thesiskit.cached(name, compute, sources=[...])` for slow steps so plots
  re-run fast. Never write files into `cache/` directly.
- Outputs for the thesis: figures to `thesis/images/` (PDF for vector, PNG at 300
  dpi for raster), tables to `thesis/tables/<name>.tex` (the `tabular` only;
  caption and label stay in the chapter, written by the author).
- Name the script after what it produces (`rainfall_figure.py`, `site_table.py`).

### Shared code

Code used by more than one script goes into helper modules in `scripts/`:
`scripts/utils.py` first, split into topical modules (`plots.py`, `stats.py`)
when it grows. Helpers have a header docstring, no JSON and no command line.
Never name a module after a standard library or installed package (`io.py`,
`json.py`, `pandas.py`, `build.py`).

### Header docstring (required for every .py)

```python
"""
Rainfall anomaly figure for Chapter 3.

Reads the daily rainfall series, computes monthly anomalies against the
1991-2020 baseline, and plots them as bars with the drought years shaded.

Usage
-----
    python scripts/rainfall_figure.py
    python scripts/rainfall_figure.py --config scripts/other.json

Config (rainfall_figure.json)
-----------------------------
inputs.rainfall : str
    [data] key of the daily rainfall CSV (columns: date, mm).
params.baseline : [int, int]
    First and last year of the reference period.
params.drought_years : list of int
    Years shaded in the plot.
outputs.figure : str
    Output file, relative to the project folder.

Outputs
-------
thesis/images/rainfall_anomaly.pdf
    Used in chapters/chapter_b.tex as fig:b:rainfall.
cache/rainfall_monthly
    Monthly anomaly table (regenerated when the CSV changes).

Depends on: thesiskit, utils.plot_style
"""
```

### Script skeleton

```python
import argparse
import json
from pathlib import Path

from thesiskit import ROOT, cached, data


def run(config):
    # ... uses config["inputs"], config["params"], config["outputs"]
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--config", default=Path(__file__).with_suffix(".json"))
    args = parser.parse_args()

    with open(args.config, encoding="utf-8") as f:
        config = json.load(f)
    run(config)


if __name__ == "__main__":
    main()
```

### Standalone packages (only when the user asks)

A standalone package is a subfolder in `scripts/` that works when copied anywhere,
for example to share with a colleague:

```
scripts/rainfall_anomaly/
    rainfall_anomaly.py     single file, no project imports
    rainfall_anomaly.json   parameters
    README.md               purpose, requirements, usage, config keys, outputs
```

- No imports from `thesiskit`, `utils` or any project module. Copy in the helper
  code it needs.
- Paths in its JSON are plain paths, resolved relative to the JSON file's folder.
- Only libraries from `requirements.txt`; list the ones it uses in the README.
- Same header docstring and `--config` pattern as any script.

## Template maintenance (only when explicitly asked)

- losalamos is pinned (`losalamos==1.3.21`). `Academic().new()` merges library
  template layers with `overlay/` into `build/`; `--init` then moves the author
  content to `thesis/`. Changes to `overlay/` affect only new projects.
- `build.py` renders `metadata.tex` from `METADATA_TEMPLATE`, mirroring the
  library's own file with the committee replaced by `\DocCommittee`.
- Test machinery changes in a scratch copy of the project, never on the user's thesis.
