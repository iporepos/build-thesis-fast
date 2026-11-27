# references/inbox/

Drop references here. The next `python build.py` (or `python references.py`)
moves them into `references/library/`.

| Folder | For |
|---|---|
| `papers/` | journal articles |
| `reports/` | technical reports |
| `misc/` | anything else |

Subfolders become subjects: `papers/hydrology/x.pdf` is tagged *hydrology*.

What to drop:

- **A PDF and a `.bib` with the same name** (`smith.pdf` + `smith.bib`): always works.
- **A PDF alone**: works if it shows a DOI; the details come from doi.org.
- **A `.bib` alone**, even with many entries (Zotero, Mendeley export): each entry
  becomes a reference without PDF. Drop the PDFs later; they attach by DOI or title.

Anything that can't be processed stays here, and the build tells you why.
