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
import tomllib

from losalamos.documents import Academic, DocumentTeX, LatexCompileError

import parse_refs
from thesiskit import ROOT, load_config, missing_data

FILE_PDF = ROOT / "thesis.pdf"
FOLDER_BUILD = ROOT / "build"  # LaTeX machinery, never edited by hand
FOLDER_THESIS = ROOT / "thesis"  # author content
FOLDER_OVERLAY = ROOT / "overlay"
FILE_BIB = FOLDER_BUILD / "references.bib"  # generated from references/library

# Generated from thesis.toml on every build
FILE_METADATA = FOLDER_BUILD / "definitions" / "metadata.tex"
FILE_TRANSLATIONS = FOLDER_BUILD / "definitions" / "translations.tex"
FILE_LANGUAGE = FOLDER_BUILD / "config" / "language.tex"
FILE_BIBLIOGRAPHY = FOLDER_BUILD / "config" / "bibliography.tex"
FILE_STRINGS = FOLDER_BUILD / "definitions" / "translations.toml"  # data for translations.tex

# Template entries moved from build/ to thesis/ at init (the template's
# references.bib stays in build/ and is overwritten by the library on build)
CONTENT = ["chapters", "frontmatter", "content.tex", "appendix.tex", "images"]

KINDS = ("phd", "master", "bachelor")
GENDERS = ("m", "f")

# [document].language -> babel and cleveref language name
LANGUAGES = {"en": "english", "pt-BR": "brazilian"}
CITATION_STYLES = ("ieee", "abnt", "apa", "authoryear", "numeric")
DEFAULT_CITATION = {"en": "ieee", "pt-BR": "abnt"}

# Committee role -> translations.toml key
ROLES = {"advisor": "Advisor", "coadvisor": "CoAdvisor", "examiner": "Examiner"}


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


def check_gender(value, where):
    value = (value or "m").lower()
    if value not in GENDERS:
        raise SystemExit(f"thesis.toml: {where} must be 'm' or 'f', got {value!r}")
    return value


def pick(value, gender="m", kind="phd"):
    """A translations.toml value: a string, or a {m, f} or {phd, master, bachelor} table."""
    if isinstance(value, dict):
        return value[kind] if kind in value else value[gender]
    return value


def resolve_language(config):
    """(language, language_alt, citation_style) from [document], validated."""
    doc = config["document"]
    language = doc.get("language", "en")
    alt = doc.get("language_alt") or ("pt-BR" if language == "en" else "en")
    for key, value in (("language", language), ("language_alt", alt)):
        if value not in LANGUAGES:
            raise SystemExit(f"thesis.toml: [document].{key} must be one of {tuple(LANGUAGES)}, got {value!r}")
    style = doc.get("citation_style") or DEFAULT_CITATION[language]
    if style not in CITATION_STYLES:
        raise SystemExit(f"thesis.toml: [document].citation_style must be one of {CITATION_STYLES}, got {style!r}")
    return language, alt, style


def load_strings(language):
    with open(FILE_STRINGS, "rb") as f:
        return tomllib.load(f)[language]


def render_committee(members, university, strings):
    lines = []
    for i, member in enumerate(members, start=1):
        role = member.get("role", "examiner")
        gender = check_gender(member.get("gender"), f"[[committee]] #{i} gender")
        label = pick(strings[ROLES[role.lower()]], gender) if role.lower() in ROLES else tex(role)
        lines.append(
            "    \\committeemember{{{}}}{{{}}}{{{}}}%".format(
                tex(member["name"]),
                tex(member.get("institution", university)),
                label,
            )
        )
    return "\n".join(lines)


def render_translations(config, strings):
    """\\tr<Key> macros and theorem names, gendered strings resolved per person."""
    kind = config["document"]["kind"]
    sup = config["supervision"]
    author_gender = check_gender(config["author"].get("gender"), "[author].gender")

    # Whose gender a string follows; anything else follows the author
    # (degrees: Doutor/Doutora). Examiner is resolved per member instead.
    genders = {
        "Advisor": check_gender(sup.get("advisor_gender"), "[supervision].advisor_gender"),
        "CoAdvisor": check_gender(sup.get("coadvisor_gender"), "[supervision].coadvisor_gender"),
        "Examiner": "m",
    }

    lines = [
        "% GENERATED from thesis.toml and translations.toml by build.py -- do not edit",
        "",
    ]
    for key, value in strings.items():
        if key != "theorems":
            lines.append(f"\\newcommand{{\\tr{key}}}{{{pick(value, genders.get(key, author_gender), kind)}}}")
    lines.append("")
    for name, value in strings["theorems"].items():  # read by design/theorems.tex
        lines.append(f"\\providecommand{{\\{name}name}}{{}}\\renewcommand{{\\{name}name}}{{{value}}}")
    return "\n".join(lines) + "\n"


def render_metadata(config, strings):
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
        committee=render_committee(config.get("committee", []), inst["university"], strings),
        nature=tex(doc["nature"]) if doc.get("nature") else r"\trNature",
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


def write_generated(config=None):
    """Render every file thesis.toml controls: metadata, translations, language, citation style."""
    if config is None:
        config = load_config()
    language, alt, style = resolve_language(config)
    strings = load_strings(language)

    FILE_METADATA.write_text(render_metadata(config, strings), encoding="utf-8")
    FILE_TRANSLATIONS.write_text(render_translations(config, strings), encoding="utf-8")
    FILE_LANGUAGE.write_text(
        LANGUAGE_TEMPLATE.format(main=LANGUAGES[language], alt=LANGUAGES[alt]), encoding="utf-8"
    )
    FILE_BIBLIOGRAPHY.write_text(BIBLIOGRAPHY_TEMPLATE.format(style=style), encoding="utf-8")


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

    write_generated()

    print(f"Created {FOLDER_THESIS} (your writing) and {FOLDER_BUILD} (machinery)")
    print("Next: edit thesis.toml, then run  python build.py")


def build(clean=False):
    if not FOLDER_BUILD.exists():
        sys.exit("No build/ folder yet. Run  python build.py --init  first.")

    config = load_config()
    write_generated(config)

    # Library -> references.bib (the inbox is parse_refs.py's job)
    # --------------------------------------------------
    n_refs = parse_refs.write_bib(FILE_BIB)
    print(f"Bibliography: {n_refs} references from references/library", flush=True)
    waiting = parse_refs.pending()
    if waiting:
        print(f"Note: {len(waiting)} file(s) waiting in references/inbox -- run  python parse_refs.py", flush=True)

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

% Statement on the title and approval pages: \trNature from translations.toml,
% or [document].nature when set
\newcommand{{\DocNature}}{{{nature}}}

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

# Replaces the template's config/language.tex. Load order babel -> cleveref
# -> hyperref is required. The second language serves the second abstract
# (\DocBabelAlt, overlay/partials/abstract_alt.tex)
LANGUAGE_TEMPLATE = r"""% ==============================================================
% language.tex — GENERATED from thesis.toml by build.py
% Do not edit: [document].language and .language_alt set it.
% ==============================================================
\usepackage[{alt},main={main}]{{babel}}
\usepackage[useregional]{{datetime2}}
\usepackage{{csquotes}}
\newcommand{{\DocBabelAlt}}{{{alt}}}

% --------------------------------------------------------------
% References (load after babel)
\usepackage{{hyperref}}
\usepackage[{main}]{{cleveref}}
"""

# Replaces the template's config/bibliography.tex
BIBLIOGRAPHY_TEMPLATE = r"""% ==============================================================
% bibliography.tex — GENERATED from thesis.toml by build.py
% Do not edit: [document].citation_style sets it.
% ==============================================================
\usepackage[backend=biber, style={style}]{{biblatex}}
"""


if __name__ == "__main__":
    main()
