"""
Parse references: file the inbox into the library.

Usage:
    python parse_refs.py      move references/inbox/ into references/library/

Drop files into references/inbox/<kind>/, optionally inside a subject
subfolder (inbox/papers/hydrology/...), where <kind> is:
    papers/    journal articles
    reports/   technical reports
    misc/      anything else

Each PDF gets its metadata from, in order:
    1. a .bib file with the same name next to it;
    2. a DOI found in the PDF, looked up at doi.org (internet needed).
A .bib without a PDF (e.g. a Zotero export with many entries) becomes
notes only; drop the PDFs later and they attach to their notes by DOI or
title. Each reference ends up in references/library/ as two sidecars,
Author_YYYY_a.pdf and Author_YYYY_a.md (metadata + notes), and
Author_YYYY_a is its citation key: \\cite{Author_YYYY_a}.

Processed files leave the inbox; files that could not be processed stay
there and are reported. Run it yourself after dropping files: build.py
never touches the inbox. It only calls write_bib() to turn the library
into the bibliography, and warns when the inbox has files waiting.
"""

import re
import shutil
import sys
import unicodedata
import urllib.request
from pathlib import Path

from thesiskit import ROOT

FOLDER_INBOX = ROOT / "references" / "inbox"
FOLDER_LIBRARY = ROOT / "references" / "library"

# Inbox subfolder -> BibTeX entry type used when a PDF has no .bib
KINDS = {"papers": "article", "reports": "techreport", "misc": "misc"}

DOI_PATTERN = re.compile(r"\b(10\.\d{4,9}/[^\s\"<>{}]+)", re.I)
TITLE_NOISE = re.compile(r"[^a-z0-9]+")


# FUNCTIONS -- BibTeX
# =======================================================================


def parse_bibtex(text):
    """
    Parse BibTeX text into a list of dicts (``entry_type``, ``name`` + fields).

    Brace-aware, so it reads multi-line exports (Zotero, Mendeley, journals)
    and single-line entries (doi.org) alike. Field names are lower-cased.
    """
    entries = []
    for match in re.finditer(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", text):
        entry_type = match.group(1).lower()
        if entry_type in ("comment", "preamble", "string"):
            continue
        body, _ = _read_braced(text, text.index("{", match.start()))
        entry = {"entry_type": entry_type, "name": match.group(2)}
        entry.update(_parse_fields(body.partition(",")[2]))
        entries.append(entry)
    return entries


def _read_braced(text, start):
    """Text inside the brace group opening at ``start``, and the index after it."""
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1 : i], i + 1
    return text[start + 1 :], len(text)


def _parse_fields(body):
    fields = {}
    pos = 0
    pattern = re.compile(r"\s*([\w-]+)\s*=\s*")
    while True:
        match = pattern.match(body, pos)
        if not match:
            break
        key, pos = match.group(1).lower(), match.end()
        if pos < len(body) and body[pos] == "{":
            value, pos = _read_braced(body, pos)
        elif pos < len(body) and body[pos] == '"':
            end = body.index('"', pos + 1)
            value, pos = body[pos + 1 : end], end + 1
        else:  # bare value: number or macro (month=Mar)
            end = re.search(r"[,}]|$", body[pos:]).start() + pos
            value, pos = body[pos:end], end
        fields[key] = re.sub(r"\s+", " ", value).strip()
        pos = body.find(",", pos)
        if pos < 0:
            break
        pos += 1
    return fields


def clean_doi(value):
    if not value:
        return None
    match = DOI_PATTERN.search(value)
    return match.group(1).rstrip(".,;)") if match else None


def lookup_doi(doi):
    """BibTeX entry for ``doi`` from doi.org, or None when offline or not found."""
    request = urllib.request.Request(
        f"https://doi.org/{doi}",
        headers={"Accept": "application/x-bibtex", "User-Agent": "build-thesis-fast"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            entries = parse_bibtex(response.read().decode("utf-8"))
    except OSError:
        return None
    return entries[0] if entries else None


def find_doi(file_pdf):
    """DOI from the PDF's embedded metadata or its first two pages, or None."""
    from losalamos.ingestion import Ingester

    doi = clean_doi(Ingester.parse_pdf_metadata(file_pdf).get("doi"))
    if doi:
        return doi
    try:
        return clean_doi(Ingester.parse_pdf_pages(str(file_pdf), n_pages=2))
    except Exception:  # unreadable or scanned PDF
        return None


# FUNCTIONS -- Library
# =======================================================================


def citation_key(entry):
    """``Surname_YYYY_x``: first author (or institution), plain ASCII, next free suffix."""
    author = (entry.get("author") or "Anonymous").split(" and ")[0]
    surname = author.split(",")[0] if "," in author else author
    surname = unicodedata.normalize("NFKD", surname).encode("ascii", "ignore").decode()
    surname = re.sub(r"[^A-Za-z0-9]", "", surname) or "Anonymous"  # "World Bank" -> WorldBank
    year = re.sub(r"\D", "", str(entry.get("year") or "")) or "nd"

    taken = {f.stem.rsplit("_", 1)[-1] for f in FOLDER_LIBRARY.glob(f"{surname}_{year}_*.md")}
    suffix = "a"
    while suffix in taken:
        suffix = _next_suffix(suffix)
    return f"{surname}_{year}_{suffix}"


def _next_suffix(suffix):
    from losalamos.references import Reference

    return Reference._increment_suffix(None, suffix)


def read_note(file_note):
    """Frontmatter of a library note as a dict of strings (None for empty fields)."""
    text = file_note.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---", text, flags=re.S)
    meta = {}
    for line in (match.group(1) if match else "").splitlines():
        key, sep, value = line.partition(":")
        if sep and not line.startswith((" ", "-")):
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] == '"':
                value = value[1:-1]
            meta[key.strip()] = value or None
    return meta


def library_index():
    """{normalized doi or title: note path} for duplicate detection."""
    index = {}
    for file_note in FOLDER_LIBRARY.glob("*.md"):
        meta = read_note(file_note)
        for value in (clean_doi(meta.get("doi")), _title_key(meta.get("title"))):
            if value:
                index[value.lower()] = file_note
    return index


def _title_key(title):
    return TITLE_NOISE.sub("", (title or "").lower())[:80] or None


def find_existing(entry, index):
    for value in (clean_doi(entry.get("doi")), _title_key(entry.get("title"))):
        if value and value.lower() in index:
            return index[value.lower()]
    return None


def add_to_library(entry, file_pdf=None, subject=None):
    """Create Key.md (+ Key.pdf) in the library from a BibTeX entry dict; returns the key."""
    from losalamos.notes import NoteReference
    from losalamos.references import Reference

    entry = dict(entry)
    entry["doi"] = clean_doi(entry.get("doi"))
    ref = Reference.get_by_entry(entry_type=entry["entry_type"])
    ref.setup_data(data=entry)
    key = citation_key(ref.data)

    note = NoteReference()
    note.load_new(file_note=FOLDER_LIBRARY / f"{key}.md", metadata=ref.data)
    if subject:
        note.metadata["subject"] = f'"[[{subject}]]"'
    if file_pdf is None:
        note.metadata["pdf"] = None
    else:
        shutil.copy2(file_pdf, FOLDER_LIBRARY / f"{key}.pdf")
    note.save()
    return key


def attach_pdf(file_note, file_pdf):
    """Give an existing note its PDF; False if it already has one."""
    target = file_note.with_suffix(".pdf")
    if target.exists():
        return False
    shutil.copy2(file_pdf, target)
    text = file_note.read_text(encoding="utf-8")
    text = re.sub(r"(?m)^pdf:.*$", f'pdf: "[[{target.name}]]"', text, count=1)
    file_note.write_text(text, encoding="utf-8")
    return True


# FUNCTIONS -- Commands
# =======================================================================


def ingest(verbose=True):
    """Process the inbox; returns {"added": [...], "attached": [...], "skipped": [...], "failed": [...]}."""
    report = {"added": [], "attached": [], "skipped": [], "failed": []}
    FOLDER_LIBRARY.mkdir(parents=True, exist_ok=True)
    index = library_index()

    for kind, default_type in KINDS.items():
        folder = FOLDER_INBOX / kind
        if not folder.is_dir():
            continue
        for file_bib in sorted(folder.rglob("*.bib")):
            _ingest_bib(file_bib, folder, index, report)
        for file_pdf in sorted(folder.rglob("*.pdf")):
            _ingest_pdf(file_pdf, folder, default_type, index, report)
        _remove_empty_dirs(folder)

    if verbose:
        _print_report(report)
    return report


def _subject(path, kind_folder):
    return path.parent.name if path.parent != kind_folder else None


def _ingest_bib(file_bib, kind_folder, index, report):
    entries = parse_bibtex(file_bib.read_text(encoding="utf-8", errors="replace"))
    if not entries:
        report["failed"].append(f"{file_bib.name}: no BibTeX entries found")
        return
    file_pdf = file_bib.with_suffix(".pdf")
    paired = len(entries) == 1 and file_pdf.exists()

    unusable = [e["name"] for e in entries if not e.get("title")]
    if unusable:
        report["failed"].append(f"{file_bib.name}: entries without a title {unusable} -- fix the .bib")
        return

    for entry in entries:
        existing = find_existing(entry, index)
        if existing:
            if paired and attach_pdf(existing, file_pdf):
                report["attached"].append(existing.stem)
            else:
                report["skipped"].append(f"{entry['name']}: already in library as {existing.stem}")
            continue
        key = add_to_library(entry, file_pdf if paired else None, _subject(file_bib, kind_folder))
        index.update({k: FOLDER_LIBRARY / f"{key}.md" for k in _index_keys(entry)})
        report["added"].append(key + ("" if paired else " (no PDF)"))

    file_bib.unlink()
    if paired:
        file_pdf.unlink()


def _ingest_pdf(file_pdf, kind_folder, default_type, index, report):
    """PDF without a .bib: find its DOI and look it up."""
    doi = find_doi(file_pdf)
    if not doi:
        report["failed"].append(f"{file_pdf.name}: no .bib and no DOI found -- add a .bib with the same name")
        return

    existing = index.get(doi.lower())
    if existing:
        if attach_pdf(existing, file_pdf):
            report["attached"].append(existing.stem)
        else:
            report["skipped"].append(f"{file_pdf.name}: already in library as {existing.stem}")
        file_pdf.unlink()
        return

    entry = lookup_doi(doi)
    if entry is None or not entry.get("title"):
        report["failed"].append(f"{file_pdf.name}: DOI {doi} lookup failed (offline?) -- try again later")
        return
    entry.setdefault("entry_type", default_type)

    existing = find_existing(entry, index)  # same work, different DOI spelling
    if existing and attach_pdf(existing, file_pdf):
        report["attached"].append(existing.stem)
    elif existing:
        report["skipped"].append(f"{file_pdf.name}: already in library as {existing.stem}")
    else:
        key = add_to_library(entry, file_pdf, _subject(file_pdf, kind_folder))
        index.update({k: FOLDER_LIBRARY / f"{key}.md" for k in _index_keys(entry)})
        report["added"].append(f"{key} (metadata from doi.org)")
    file_pdf.unlink()


def _index_keys(entry):
    return [v.lower() for v in (clean_doi(entry.get("doi")), _title_key(entry.get("title"))) if v]


def _remove_empty_dirs(kind_folder):
    for folder in sorted(kind_folder.rglob("*"), key=lambda p: len(p.parts), reverse=True):
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()


def _print_report(report):
    labels = {
        "added": "Added to library",
        "attached": "PDF attached to existing note",
        "skipped": "Skipped (duplicate)",
        "failed": "Left in inbox",
    }
    for key, label in labels.items():
        for item in report[key]:
            print(f"{label}: {item}", flush=True)


def write_bib(file_output):
    """Write every library note as one BibTeX entry; the key is the note's file name."""
    from losalamos.references import Reference

    entries = []
    for file_note in sorted(FOLDER_LIBRARY.glob("*.md")):
        meta = read_note(file_note)
        if not meta.get("entry_type"):
            continue
        ref = Reference.get_by_entry(entry_type=meta["entry_type"])
        ref.setup_data(data={k: v for k, v in meta.items() if k in _bib_fields(ref)})
        ref.data["name"] = file_note.stem
        data = ref.get_clean_data()
        fields = [
            f"  {k} = {{{_bib_escape(k, v)}}}"
            for k, v in data.items()
            if k not in ("entry_type", "name", "pdf")
        ]
        entries.append(f"@{data['entry_type']}{{{file_note.stem},\n" + ",\n".join(fields) + "\n}")

    header = "% GENERATED from references/library by build.py -- do not edit\n\n"
    Path(file_output).write_text(header + "\n\n".join(entries) + "\n", encoding="utf-8")
    return len(entries)


def _bib_fields(ref):
    return set(ref.CORE_FIELDS) | set(ref.SPECIFIC_FIELDS or {}) | {"entry_type", "name"}


MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def _bib_escape(key, value):
    """Escape bare & and % for LaTeX; URLs and DOIs stay raw; months become numbers."""
    if key in ("url", "doi"):
        return value
    if key == "month" and value[:3].lower() in MONTHS:
        return str(MONTHS.index(value[:3].lower()) + 1)
    return re.sub(r"(?<!\\)([&%])", r"\\\1", value)


def pending():
    """PDF and .bib files waiting in the inbox (build.py warns about them)."""
    if not FOLDER_INBOX.exists():
        return []
    return [f for f in FOLDER_INBOX.rglob("*") if f.suffix.lower() in (".pdf", ".bib")]


def main():
    if not FOLDER_INBOX.exists():
        sys.exit(f"No inbox at {FOLDER_INBOX}")
    report = ingest()
    if not any(report.values()):
        print("Inbox is empty.")


if __name__ == "__main__":
    main()
