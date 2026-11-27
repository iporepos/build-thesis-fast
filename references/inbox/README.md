# references/inbox/

Drop references here, then run `python parse_refs.py` to move them into
`references/library/`. (`python build.py` reminds you when files are waiting.)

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

Anything that can't be processed stays here, and `parse_refs.py` tells you why.
