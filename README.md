# Build a thesis fast

A ready-to-write thesis template built on the
[losalamos](https://pypi.org/project/losalamos/) `Academic` document,
made to be copied and worked on with Claude Code.

## What's yours

```
thesis.toml     title, author, advisor, committee, keywords...
thesis/         your writing: chapters, abstracts, references, images
thesis.pdf      the result
inbox/          drop anything you bring in (advisor's comments, figures, data,
                drafts); ask Claude to sort it into the right place
references/     drop papers in inbox/; they land in library/ as PDF + notes
data/           your light input data (originals; scripts only read from here)
scripts/        your own scripts: processing, figures, tables
agents/         how Claude helps you: WRITING_STYLE.md (replace it with your own
                style), PROMPT.md (write long requests here), MEMORY.md (decisions
                Claude logs as you go; read and edit it freely)
```

| Command | Does |
|---|---|
| `python build.py` | turns `thesis.toml` + `thesis/` into `thesis.pdf` |
| `python parse_refs.py` | files papers dropped in `references/inbox/` into the library |
| `python snapshot.py "note"` | saves a light version of your work in `snapshots/` |
| `python backup.py` | copies your work, light data included, to a safe place |

In Claude Code:

| Command | Does |
|---|---|
| `/polish chapter_b light` | improves style and grammar of a chapter or section (`light`, `standard`, `deep`), content untouched, snapshot first |
| `/prompt` | runs the request you wrote in `agents/PROMPT.md` |
| `/read-paper Beven_2006_a` | reads a reference's PDF and writes its summary into the note (`new`: all unread) |
| `/check` | builds and lists what's wrong or unfinished: broken references and citations, leftover placeholders, TODO notes, figures never mentioned... (`/check final` before the deposit) |

Everything else is machinery: `cache/` (fast intermediate data written by
scripts, safe to delete), `snapshots/`, `build/`, `overlay/`, `thesiskit.py`
and `pyproject.toml`. Leave it alone.

## Setup (once)

You need two engines (Python and TeX Live), an editor (PyCharm or VS Code) and
Claude Code. Plan an afternoon: TeX Live alone takes about an hour to install.

### 1. Python

Install **Python 3.13** from [python.org](https://www.python.org/downloads/): scroll
to the list of releases and pick the newest 3.13.x, not the big download button.
Python 3.14 does not work yet: some geospatial libraries have no 3.14 version.

- **Windows:** in the installer, tick **"Add python.exe to PATH"**.
- **macOS:** the python.org 3.13 installer, or `brew install python@3.13`.
- **Linux:** your package manager (`sudo apt install python3.13 python3.13-venv`).

Check in a new terminal: `python --version` (on macOS/Linux: `python3.13 --version`)
shows 3.13.
On Windows, if `python` opens the Microsoft Store, the installer's PATH box was not
ticked: reinstall with it ticked.

### 2. TeX Live

Install TeX Live from [tug.org/texlive](https://tug.org/texlive/acquire-netinstall.html)
(on macOS, [MacTeX](https://tug.org/mactex/), which is TeX Live). Choose the
**full scheme**: it is large (about 8 GB) but includes every package and font the
template uses, plus `latexmk` and `biber`. Smaller schemes fail with missing packages.

Check in a new terminal:

```
latexmk -v
biber --version
```

On Linux, prefer the tug.org installer over distribution packages, which are often
old and split `biber` and `latexmk` into separate packages.

### 3. The project

Copy this project folder (download the ZIP, or clone it) to where you keep your work.
Open a terminal **in the project folder** and run:

```
python -m venv .venv               # macOS/Linux: python3.13 -m venv .venv
.venv\Scripts\activate             # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

On Windows with several Pythons installed, create the venv with
`py -3.13 -m venv .venv` to make sure it uses 3.13.

From here on, with the venv active, `python` works on every system. The install is large (geospatial and data libraries) and takes a few minutes. Then
check that everything works by building the sample thesis:

```
python build.py
```

A `thesis.pdf` appears in the project folder.

- **PowerShell says "running scripts is disabled"** when activating: run
  `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then activate again.
- **Moved or renamed the project folder?** Run `pip install -r requirements.txt` again
  from the new place, so your scripts keep finding `thesiskit`.

### 4. Editor (pick one)

Whichever you pick, build with `python build.py`, never with the editor's own
LaTeX build (it doesn't know where `thesis/` lives and fails).

**PyCharm** (the free version is enough)

1. *File > Open* the project folder.
2. Python interpreter: *Settings > Project > Python Interpreter > Add Interpreter >
   Add Local Interpreter > Select existing*, and pick `.venv\Scripts\python.exe`
   (macOS/Linux: `.venv/bin/python`). PyCharm often detects it by itself.
3. LaTeX: *Settings > Plugins > Marketplace*, install **TeXiFy IDEA**.
4. Build: right-click `build.py` > *Run 'build'*, or type `python build.py` in
   PyCharm's terminal. Don't use TeXiFy's run buttons in the `.tex` files.
5. Viewing the PDF: open `thesis.pdf` in any viewer. To see it inside PyCharm,
   also install the **PDF Viewer** plugin. On Windows, SumatraPDF is a good
   external viewer: unlike Acrobat, it doesn't lock the file while a build
   replaces it.

**VS Code**

1. *File > Open Folder* the project folder.
2. Extensions: install **Python** (Microsoft) and **LaTeX Workshop** (James Yu).
3. Python interpreter: `Ctrl+Shift+P` > *Python: Select Interpreter* > the one in
   `.venv`. New terminals then activate it automatically.
4. Turn off LaTeX Workshop's build on save: create `.vscode/settings.json` with

   ```json
   {
     "latex-workshop.latex.autoBuild.run": "never"
   }
   ```

5. Build: `python build.py` in VS Code's terminal. Open `thesis.pdf` in a VS Code
   tab (LaTeX Workshop includes a PDF viewer) or in any external viewer.

### 5. Claude Code

Install Claude Code following [claude.com/claude-code](https://claude.com/claude-code).
It has extensions for both PyCharm and VS Code, or runs in the editor's terminal:
open a terminal in the project folder and type `claude`. It reads `CLAUDE.md` and
knows how this project works; ask it in plain words, or use `/polish` and `/prompt`.

## Write and build

1. Fill in `thesis.toml`.
2. Write in `thesis/chapters/`. Chapter order lives in `thesis/content.tex`.
3. Build:

```
python build.py
```

Open `thesis.pdf`. Rebuild whenever you like; only what changed is recompiled.

### In `thesis/`

| Path | What it is |
|---|---|
| `chapters/` | one `.tex` file per chapter |
| `content.tex` | chapter order (add/remove `\input{chapters/...}` lines) |
| `frontmatter/` | abstract, second-language abstract, acknowledgements |
| `appendix.tex` | appendices |
| `images/` | logo and figures (`\includegraphics{images/...}`) |

## References

Drop files into `references/inbox/papers/`, `reports/` or `misc/` (subfolders
become subjects, e.g. `papers/hydrology/`), then file them into the library:

```
python parse_refs.py
```

It prints what was added, attached, skipped or left in the inbox (and why). What works:

- a **PDF + `.bib` with the same name**: always works;
- a **PDF alone**: works when it shows a DOI (details come from doi.org);
- a **`.bib` alone**, even a whole Zotero or Mendeley export: notes without PDFs.
  Drop the PDFs later and they attach by DOI or title.

Each reference becomes two files in `references/library/`: `Beven_2006_a.pdf` and
`Beven_2006_a.md` (details + room for your notes). The file name is the citation
key: `\cite{Beven_2006_a}`. `python build.py` rebuilds the bibliography from the
library every time (and reminds you if the inbox has files waiting); to fix a
reference, edit the top section of its `.md` file.

In Claude Code, `/read-paper Beven_2006_a` reads the PDF and fills the note's
Overview: highlights, summary, findings and quotes with page numbers, and how the
paper relates to your thesis. `/read-paper new` does it for every unread paper.
Your own notes go under *Comments*; Claude never touches them.

### Language and citation style

The thesis can be in English or Brazilian Portuguese. In `thesis.toml`:

```toml
[document]
language = "pt-BR"        # main text: en | pt-BR
language_alt = "en"       # the second abstract
citation_style = ""       # empty: ABNT for pt-BR, IEEE for en; or ieee | abnt | apa | authoryear | numeric
```

Everything the template prints follows: headings (Sumário, Resumo, Referências),
the title page (Dissertação apresentada ao...), "Figura 2.1", `\Cref` ("Capítulo 2",
"Tabela 3.1"), dates and hyphenation. The *Resumo* comes before the *Abstract*.
Your own text, chapter titles (`[chapters]`) and abstracts are yours to write in
the language you choose.

Portuguese titles agree with gender: set `gender = "m"` or `"f"` for the author
(Doutor/Doutora, Mestre/Mestra), `advisor_gender` / `coadvisor_gender`
(Orientador/Orientadora) and each committee member (Examinador/Examinadora).

The title-page statement reads "...apresentada ao [program] da [university]...". If
your institution's name is masculine (Instituto...) or your program wants other
wording, write the whole sentence in `[document].nature`.

### Tips

- Values in `thesis.toml` with a backslash need single quotes: `title = 'Effects of $\alpha$'`.
- Committee size is free: add or remove `[[committee]]` blocks.
- Don't need the catalog record (ficha catalográfica), the source-code page or the
  chapter cover pages? Set them to `false` under `[pages]`.
- `python build.py --clean` removes the auxiliary files after building.

## Data in your scripts

List every dataset under `[data]` in `thesis.toml`, light or heavy, file or folder:

```toml
[data]
survey = "data/survey.xlsx"               # light: inside data/
landcover = "D:/gis/landcover_2020.tif"   # heavy: stays where it is
```

Then in any script:

```python
import pandas as pd
from thesiskit import data, cached

df = cached("survey_clean",
            lambda: pd.read_excel(data("survey")).dropna(),
            sources=[data("survey")])
```

`data("survey")` gives the path. `cached(...)` stores the result in `cache/` and reuses it
until the source file changes, so plots redraw instantly. On another computer, only
`[data]` needs editing. `build.py` warns about any `[data]` path that doesn't exist.

## Versions and backups

**Snapshots** are light versions of your work (`thesis.toml`, `thesis/`, `scripts/`, `agents/`,
reference notes; no data, no reference PDFs):

```
python snapshot.py "before polishing chapter 3"
```

They go to `snapshots/thesis_YYYY-MM-DD-HH-mm_<note>.zip`. Take one before big changes
(and before asking Claude to polish a chapter). To go back, unzip one into the project folder.

**Backups** protect against a lost or broken computer. They copy the current state, light
`data/`, `inbox/` and all of `references/` included, to a folder outside the project. Set it once in `thesis.toml`:

```toml
[backup]
destination = "C:/Users/you/OneDrive/thesis-backups"
```

then run `python backup.py` now and then. The newest 10 are kept (`keep`). Heavy data and
`cache/` are never copied. Both `[snapshot]` and `[backup]` let you tune what's included.

## Starting over

`build/` and `thesis/` are created by `python build.py --init`, which
refuses to run if they already exist. To regenerate the machinery, delete
`build/` and `thesis/` (take a snapshot first!) and rerun it.
