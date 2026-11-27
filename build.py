"""
Build thesis.pdf from thesis.toml and the thesis/ folder.

Usage:
    python build.py            regenerate metadata, compile, copy thesis.pdf to the root
    python build.py --clean    same, then remove auxiliary files from build/
    python build.py --init     create build/ and thesis/ from the template (once)

build/ holds the LaTeX machinery (losalamos Academic template + overlay/);
thesis/ holds the author content, found by latexmk via TEXINPUTS
(see overlay/latexmkrc). Auxiliary files stay in build/ so rebuilds
are incremental.
"""

import argparse
import re
import shutil
import sys

from losalamos.documents import Academic, DocumentTeX, LatexCompileError

import references
from thesiskit import ROOT, load_config, missing_data

FILE_PDF = ROOT / "thesis.pdf"
FOLDER_BUILD = ROOT / "build"  # LaTeX machinery, never edited by hand
FOLDER_THESIS = ROOT / "thesis"  # author content
FOLDER_OVERLAY = ROOT / "overlay"
FILE_METADATA = FOLDER_BUILD / "definitions" / "metadata.tex"
FILE_BIB = FOLDER_BUILD / "references.bib"  # generated from references/library

# Template entries moved from build/ to thesis/ at init (the template's
# references.bib stays in build/ and is overwritten by the library on build)
CONTENT = ["chapters", "frontmatter", "content.tex", "appendix.tex", "images"]

KINDS = ("phd", "master", "bachelor")
ROLES = {
    "advisor": r"\trAdvisor",
    "coadvisor": r"\trCoAdvisor",
    "examiner": r"\trExaminer",
}


# FUNCTIONS -- Metadata
# =======================================================================


def tex(value):
    """Escape bare &, %, # and _ outside $...$ math (already-escaped ones are left alone)."""
    parts = re.split(r"((?<!\\)\$.*?(?<!\\)\$)", str(value))
    return "".join(
        part if part.startswith("$") else re.sub(r"(?<!\\)([&%#_])", r"\\\1", part)
        for part in parts
    )


def tex_bool(value):
    return "true" if value else "false"


def render_committee(members, university):
    lines = []
    for member in members:
        role = member.get("role", "examiner")
        lines.append(
            "    \\committeemember{{{}}}{{{}}}{{{}}}%".format(
                tex(member["name"]),
                tex(member.get("institution", university)),
                ROLES.get(role.lower(), tex(role)),
            )
        )
    return "\n".join(lines)


def render_metadata(config):
    doc = config["document"]
    author = config["author"]
    inst = config["institution"]
    sup = config["supervision"]
    dates = config.get("dates", {})
    extras = config.get("extras", {})
    catalog = config.get("catalog", {})
    chapters = config.get("chapters", {})
    pages = config.get("pages", {})  # every page shown unless switched off

    if doc["kind"] not in KINDS:
        raise SystemExit(f"thesis.toml: [document].kind must be one of {KINDS}, got {doc['kind']!r}")

    for key in chapters:
        if not key.isalpha():
            raise SystemExit(f"thesis.toml: [chapters] key {key!r} must be letters only")

    subjects = " ".join(
        f"{i}. {tex(s)}." for i, s in enumerate(catalog.get("subjects", []), start=1)
    )
    chapter_lines = "\n".join(
        f"\\newcommand{{\\Chapter{key}Title}}{{{tex(title)}}}" for key, title in chapters.items()
    )

    return METADATA_TEMPLATE.format(
        draft=tex_bool(doc.get("draft", False)),
        line_numbers=tex_bool(doc.get("line_numbers", True)),
        show_catalog=tex_bool(pages.get("catalog", True)),
        show_source_code=tex_bool(pages.get("source_code", True)),
        show_chapter_covers=tex_bool(pages.get("chapter_covers", True)),
        kind=doc["kind"],
        title=tex(doc["title"]),
        subtitle=tex(doc.get("subtitle", "")),
        keywords=tex("; ".join(doc.get("keywords", []))),
        keywords_alt=tex("; ".join(doc.get("keywords_alt", []))),
        first_names=tex(author["first_names"]),
        last_name=tex(author["last_name"]),
        university=tex(inst["university"]),
        institute=tex(inst.get("institute", "")),
        program=tex(inst["program"]),
        logo=inst.get("logo", ""),
        advisor=tex(sup["advisor"]),
        coadvisor=tex(sup.get("coadvisor", "")),
        committee=render_committee(config.get("committee", []), inst["university"]),
        city=tex(inst.get("city", "")),
        year=tex(dates.get("year") or r"\the\year"),
        date=tex(dates.get("date") or r"\DTMtoday"),
        approval=tex(dates.get("approval", "")),
        dedication=tex(extras.get("dedication", "")),
        epigraph_quote=tex(extras.get("epigraph_quote", "")),
        epigraph_author=tex(extras.get("epigraph_author", "")),
        repository=extras.get("repository", ""),
        catalog_image=catalog.get("image", ""),
        catalog_subjects=subjects,
        chapters=chapter_lines,
        file_id=tex(doc.get("file_id", "")),
        version=tex(doc.get("version", "")),
    )


def write_metadata(config=None):
    if config is None:
        config = load_config()
    FILE_METADATA.write_text(render_metadata(config), encoding="utf-8")


# FUNCTIONS -- Commands
# =======================================================================


def init():
    for folder in (FOLDER_BUILD, FOLDER_THESIS):
        if folder.exists():
            sys.exit(f"'{folder.name}/' already exists -- init runs only once. Nothing changed.")

    doc = Academic(name="thesis")
    doc.new(folder=ROOT, name=FOLDER_BUILD.name, template_overlay=FOLDER_OVERLAY)

    # Content must leave build/: files in the compile folder would shadow thesis/
    # --------------------------------------------------
    FOLDER_THESIS.mkdir()
    for entry in CONTENT:
        shutil.move(FOLDER_BUILD / entry, FOLDER_THESIS / entry)

    write_metadata()

    print(f"Created {FOLDER_THESIS} (your writing) and {FOLDER_BUILD} (machinery)")
    print("Next: edit thesis.toml, then run  python build.py")


def build(clean=False):
    if not FOLDER_BUILD.exists():
        sys.exit("No build/ folder yet. Run  python build.py --init  first.")

    config = load_config()
    write_metadata(config)

    # Inbox -> library -> references.bib
    # --------------------------------------------------
    references.ingest()
    n_refs = references.write_bib(FILE_BIB)
    print(f"Bibliography: {n_refs} references from references/library", flush=True)

    # Warn only: the PDF may not need every dataset
    # --------------------------------------------------
    for key, path in missing_data(config).items():
        print(f"Warning: [data] {key} not found: {path}", flush=True)

    doc = DocumentTeX(name="thesis")
    doc.load_data(FOLDER_BUILD / "main.tex")
    try:
        doc.to_pdf(cleanup=clean)
    except LatexCompileError as exc:
        print(f"\nBuild failed: {exc}", file=sys.stderr)
        if exc.log_path:
            print(f"See the log: {exc.log_path}", file=sys.stderr)
        sys.exit(1)

    # Copy rather than move: latexmk reruns everything when main.pdf is missing
    # --------------------------------------------------
    try:
        shutil.copy2(FOLDER_BUILD / "main.pdf", FILE_PDF)
    except PermissionError:
        sys.exit(f"Built, but could not overwrite {FILE_PDF.name} -- close it in your PDF viewer and rerun.")

    print(f"\nPDF ready: {FILE_PDF}")


def main():
    parser = argparse.ArgumentParser(description="Build thesis.pdf from thesis.toml and thesis/.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--init", action="store_true", help="create build/ and thesis/ from the template (once)")
    group.add_argument("--clean", action="store_true", help="remove auxiliary files after building")
    args = parser.parse_args()

    if args.init:
        init()
    else:
        build(clean=args.clean)


# Mirrors the Academic template's metadata.tex (losalamos 1.3.21), with the
# fixed committee slots replaced by \DocCommittee (overlay/partials/approval.tex).
# Literal braces are doubled for str.format
METADATA_TEMPLATE = r"""% ==============================================================
% metadata.tex — GENERATED from thesis.toml by build.py
% Do not edit: changes are overwritten on every build.
% ==============================================================

% --------------------------------------------------------------
% Switches
\newcommand{{\IsDraft}}{{{draft}}}
\newcommand{{\ShowLineNumbers}}{{{line_numbers}}}
\newcommand{{\ShowCatalog}}{{{show_catalog}}}
\newcommand{{\ShowSourceCode}}{{{show_source_code}}}
\newcommand{{\ShowChapterCovers}}{{{show_chapter_covers}}}
\newcommand{{\DocKind}}{{{kind}}}

% --------------------------------------------------------------
% Content
\newcommand{{\DocTitle}}{{{title}}}
\newcommand{{\DocSubtitle}}{{{subtitle}}}
\newcommand{{\DocKeywords}}{{{keywords}}}
\newcommand{{\DocKeywordsAlt}}{{{keywords_alt}}}

% --------------------------------------------------------------
% Authorship
\newcommand{{\DocAuthorName}}{{{first_names}}}
\newcommand{{\DocAuthorLastName}}{{{last_name}}}
\newcommand{{\DocAuthor}}{{\DocAuthorName\ \DocAuthorLastName}}

% --------------------------------------------------------------
% Institution
\newcommand{{\DocInstitution}}{{{university}}}
\newcommand{{\DocInstitute}}{{{institute}}}
\newcommand{{\DocProgram}}{{{program}}}
\newcommand{{\DocLogo}}{{{logo}}}

% --------------------------------------------------------------
% Type and degree, resolved from \DocKind
\ifdefstring{{\DocKind}}{{phd}}{{%
    \newcommand{{\DocType}}{{\trTypePhd}}
    \newcommand{{\DocDegree}}{{\trDegreePhd}}
}}{{}}
\ifdefstring{{\DocKind}}{{master}}{{%
    \newcommand{{\DocType}}{{\trTypeMaster}}
    \newcommand{{\DocDegree}}{{\trDegreeMaster}}
}}{{}}
\ifdefstring{{\DocKind}}{{bachelor}}{{%
    \newcommand{{\DocType}}{{\trTypeBachelor}}
    \newcommand{{\DocDegree}}{{\trDegreeBachelor}}
}}{{}}
\providecommand{{\DocType}}{{[Unknown kind: \DocKind]}}
\providecommand{{\DocDegree}}{{[Unknown kind: \DocKind]}}

\newcommand{{\DocNature}}{{\DocType\ submitted to the \DocProgram\ of the \DocInstitution, in partial fulfillment of the requirements for the degree of \DocDegree.}}

% --------------------------------------------------------------
% Supervision
\newcommand{{\DocAdvisor}}{{{advisor}}}
\newcommand{{\DocCoAdvisor}}{{{coadvisor}}}

% --------------------------------------------------------------
% Committee -- \committeemember is defined in partials/approval.tex
\newcommand{{\DocCommittee}}{{%
{committee}
}}

% --------------------------------------------------------------
% Context
\newcommand{{\DocCity}}{{{city}}}
\newcommand{{\DocYear}}{{{year}}}
\newcommand{{\DocDate}}{{{date}}}
\newcommand{{\DocApprovalDate}}{{{approval}}}

% --------------------------------------------------------------
% Front matter extras
\newcommand{{\DocDedication}}{{{dedication}}}
\newcommand{{\DocEpigraphQuote}}{{{epigraph_quote}}}
\newcommand{{\DocEpigraphAuthor}}{{{epigraph_author}}}
\newcommand{{\DocRepository}}{{{repository}}}

% --------------------------------------------------------------
% Catalog record
\newcommand{{\DocCatalogImage}}{{{catalog_image}}}
\newcommand{{\DocCatalogSubjects}}{{{catalog_subjects}}}

% --------------------------------------------------------------
% Chapter titles
{chapters}

% --------------------------------------------------------------
% Identifiers
\newcommand{{\DocFileID}}{{{file_id}}}
\newcommand{{\DocVersion}}{{{version}}}

% --------------------------------------------------------------
% Draft watermark
\ifdefstring{{\IsDraft}}{{true}}{{
    \usepackage{{draftwatermark}}
}}{{}}
"""


if __name__ == "__main__":
    main()
