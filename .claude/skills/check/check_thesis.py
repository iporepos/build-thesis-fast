"""
Pre-submission check of the thesis: one report of what needs fixing.

Reads the last build (build/main.log, build/main.blg), the sources in
thesis/, the reference library and thesis.toml. Run python build.py
first: the log describes the PDF as it was last built.

Findings come in three levels:
    MUST    the PDF is wrong (errors, undefined references or citations,
            duplicate labels, missing files)
    SHOULD  worth fixing before sending (template placeholders and filler,
            TODO notes, figures or tables never referred to, lines running
            into the margin, unverified reference details)
    INFO    worth knowing (references never cited or not yet read,
            small overflows, draft settings)

Usage
-----
    python .claude/skills/check/check_thesis.py [--final] [--root PATH]

    --final   draft watermark and line numbers become SHOULD: they must be
              off for the final deposit
    --root    project folder (default: the one this script lives in)

Exit code 1 when something MUST be fixed, 0 otherwise.
"""

import argparse
import re
import sys
import tomllib
from datetime import datetime
from pathlib import Path

LEVELS = ("MUST", "SHOULD", "INFO")
MAX_PER_KIND = 12  # longer lists are cut with "+N more"

REF = re.compile(r"\\(?:[cC]ref|[cC]pageref|ref|eqref|autoref|pageref|nameref|vref)\*?\{([^}]*)\}")
CITE = re.compile(r"\\[a-zA-Z]*cite[a-zA-Z]*\*?(?:\[[^\]]*\])*\{([^}]*)\}")
LABEL = re.compile(r"\\label\{([^}]*)\}")
FILLER = re.compile(r"\\lipsum|\\blindtext|\\Blindtext|example-image")
TODO = re.compile(r"(?<!\\)%.*?\b(TODO|FIXME|XXX)\b(.*)")
PLACEHOLDER = re.compile(r"\[[A-Z][^\[\]]*\]")  # "[Advisor Name]", "[City]"


class Report:
    def __init__(self):
        self.items = []

    def add(self, level, kind, where, message):
        self.items.append((LEVELS.index(level), kind, where, message))

    def count(self, level):
        return sum(1 for item in self.items if item[0] == LEVELS.index(level))

    def print(self, header):
        print(header)
        for i, level in enumerate(LEVELS):
            items = sorted(set(item for item in self.items if item[0] == i), key=_sort_key)
            if not items:
                continue
            print(f"\n{level} ({len(items)})")
            shown = {}
            for _, kind, where, message in items:
                shown[kind] = shown.get(kind, 0) + 1
                if shown[kind] <= MAX_PER_KIND:
                    print(f"  {where:42s} {message}" if where else f"  {message}")
            for kind, n in shown.items():
                if n > MAX_PER_KIND:
                    print(f"  ... +{n - MAX_PER_KIND} more: {kind}")
        totals = ", ".join(f"{self.count(level)} {level.lower()}" for level in LEVELS)
        print(f"\nSummary: {totals}")


def _sort_key(item):
    level, kind, where, message = item
    match = re.match(r"(.*?):(\d+)$", where)
    return (level, kind, match.group(1) if match else where, int(match.group(2)) if match else 0, message)


# FUNCTIONS -- Sources
# =======================================================================


def strip_comment(line):
    return re.sub(r"(?<!\\)%.*", "", line)


def scan_sources(root):
    """{relative path: [lines]} for every .tex in thesis/."""
    return {
        f.relative_to(root).as_posix(): f.read_text(encoding="utf-8", errors="replace").splitlines()
        for f in sorted((root / "thesis").rglob("*.tex"))
    }


def occurrences(sources, pattern):
    """[(key, "file:line")] for every key inside pattern's braces, comments ignored."""
    found = []
    for path, lines in sources.items():
        for n, line in enumerate(lines, start=1):
            for match in pattern.finditer(strip_comment(line)):
                for key in match.group(1).split(","):
                    if key.strip():
                        found.append((key.strip(), f"{path}:{n}"))
    return found


def check_sources(sources, library, report):
    labels = occurrences(sources, LABEL)
    refs = {key for key, _ in occurrences(sources, REF)}
    cites = occurrences(sources, CITE)

    for key, where in labels:
        if key.startswith(("fig:", "tbl:")) and key not in refs:
            kind = "figure" if key.startswith("fig:") else "table"
            report.add("SHOULD", "unreferenced", where, f"{kind} {key} is never referred to in the text")

    for key, where in cites:
        if key != "*" and key not in library:
            report.add("MUST", "unknown citation", where,
                       f"\\cite key {key} is not in references/library")

    cited = {key for key, _ in cites}
    for key, info in sorted(library.items()):
        if key not in cited:
            report.add("INFO", "uncited", "", f"{key} is in the library but never cited")
        else:
            if not info["pdf"]:
                report.add("INFO", "no pdf", "", f"{key} is cited but has no PDF in the library")
            elif not info["read"]:
                report.add("INFO", "unread", "", f"{key} is cited but not read yet (/read-paper {key})")

    for path, lines in sources.items():
        filler = [n for n, line in enumerate(lines, start=1) if FILLER.search(strip_comment(line))]
        if filler:
            report.add("SHOULD", "filler", f"{path}:{filler[0]}",
                       f"template filler text or sample images on {len(filler)} line(s)")
        for n, line in enumerate(lines, start=1):
            todo = TODO.search(line)
            if todo:
                report.add("SHOULD", "todo", f"{path}:{n}", f"{todo.group(1)}{todo.group(2).rstrip()}")
    return labels


# FUNCTIONS -- Build logs
# =======================================================================


def _where(path, line=None):
    path = path.replace("\\", "/")
    path = re.sub(r"^(\./)?\.\./", "", path)  # ../thesis/x.tex -> thesis/x.tex
    if not path.startswith("thesis/"):
        path = "build/" + re.sub(r"^\./", "", path)
    return f"{path}:{line}" if line else path


def check_log(root, sources, labels, library, report):
    file_log = root / "build" / "main.log"
    if not file_log.exists():
        report.add("MUST", "build", "", "no build log: run  python build.py  first")
        return None
    text = file_log.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()

    newest_source = max(
        [f.stat().st_mtime for f in (root / "thesis").rglob("*.tex")] + [(root / "thesis.toml").stat().st_mtime]
    )
    if newest_source > file_log.stat().st_mtime:
        report.add("INFO", "build", "", "sources changed after the last build: rerun python build.py for an exact report")

    # Errors (file-line-error format), then any other "! " error
    # --------------------------------------------------
    for match in re.finditer(r"^(\S+?\.tex):(\d+): (.+)$", text, flags=re.M):
        if "==> Fatal error" not in match.group(3):
            report.add("MUST", "error", _where(match.group(1), match.group(2)), match.group(3).strip())
    for line in lines:
        if line.startswith("! ") and "Emergency stop" not in line:
            report.add("MUST", "error", "", line[2:].strip())

    ref_sites = {}
    for key, where in occurrences(sources, REF):
        ref_sites.setdefault(key, []).append(where)
    cite_sites = {}
    for key, where in occurrences(sources, CITE):
        cite_sites.setdefault(key, []).append(where)
    label_sites = {}
    for key, where in labels:
        label_sites.setdefault(key, []).append(where)

    for key in sorted(set(re.findall(r"Reference `([^']+)' on page \d+ undefined", text))):
        for where in ref_sites.get(key, [""]):
            report.add("MUST", "undefined reference", where, f"reference {key} points to no \\label")
    # Keys missing from the library are already reported from the sources
    for key in sorted(set(re.findall(r"Citation '([^']+)' on page \d+ undefined", text)) & set(library)):
        for where in cite_sites.get(key, [""]):
            report.add("MUST", "undefined citation", where, f"citation {key} is in the library but undefined in the PDF: rebuild")
    labels_twice = {k for k in re.findall(r"Label `([^']+)' multiply defined", text) if not k.endswith("@cref")}
    for key in sorted(labels_twice):
        for where in label_sites.get(key, [""]):
            report.add("MUST", "duplicate label", where, f"label {key} is defined more than once")
    for name in sorted(set(re.findall(r"File `([^']+)' not found", text))):
        report.add("MUST", "missing file", "", f"file {name} not found")

    # Overfull lines: attribute to the last file opened before the warning
    # --------------------------------------------------
    current = None
    for line in lines:
        for opened in re.findall(r"\(((?:\.\.?/)[^\s()]+\.tex)", line):
            current = opened
        match = re.match(r"Overfull \\hbox \(([\d.]+)pt too wide\) .*?lines? (\d+)", line)
        if match and current and "thesis/" in current:
            points = float(match.group(1))
            if points >= 5:
                report.add("SHOULD", "overfull", _where(current, match.group(2)), f"line runs {points:.0f}pt into the margin")
            elif points >= 1:
                report.add("INFO", "overfull", _where(current, match.group(2)), f"line runs {points:.1f}pt into the margin")

    if "Rerun to get" in text or "Label(s) may have changed" in text:
        report.add("INFO", "build", "", "LaTeX asked for another run: rebuild before trusting page numbers")

    # Biber
    # --------------------------------------------------
    file_blg = root / "build" / "main.blg"
    if file_blg.exists():
        for line in file_blg.read_text(encoding="utf-8", errors="replace").splitlines():
            match = re.search(r"(WARN|ERROR) - (.+)", line)
            if match and "didn't find a database entry" not in match.group(2):  # unknown keys: reported above
                level = "MUST" if match.group(1) == "ERROR" else "SHOULD"
                report.add(level, "bibliography", "", f"biber: {match.group(2).strip()}")
    return datetime.fromtimestamp(file_log.stat().st_mtime)


# FUNCTIONS -- Configuration and library
# =======================================================================


def walk_strings(value, path=""):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from walk_strings(v, f"{path}.{k}" if path else k)
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from walk_strings(v, f"{path}[{i}]")
    elif isinstance(value, str):
        yield path, value


def check_config(root, final, report):
    try:
        with open(root / "thesis.toml", "rb") as f:
            config = tomllib.load(f)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        report.add("MUST", "config", "thesis.toml", f"cannot be read: {exc}")
        return

    for path, value in walk_strings({k: v for k, v in config.items() if k not in ("data", "snapshot", "backup")}):
        if PLACEHOLDER.search(value):
            report.add("SHOULD", "placeholder", "thesis.toml", f"{path} still has a placeholder: {value[:60]}")

    doc = config.get("document", {})
    for key, what in (("draft", "DRAFT watermark"), ("line_numbers", "line numbers")):
        if doc.get(key, key == "line_numbers"):
            report.add("SHOULD" if final else "INFO", "final settings", "thesis.toml",
                       f"[document].{key} = true: {what} on (turn off for the final deposit)")

    logo = config.get("institution", {}).get("logo", "")
    if logo and not (root / "thesis" / logo).exists():
        report.add("MUST", "missing file", "thesis.toml", f"[institution].logo {logo} not found in thesis/")

    for key, value in config.get("data", {}).items():
        path = Path(value).expanduser()
        if not (path if path.is_absolute() else root / path).exists():
            report.add("SHOULD", "data", "thesis.toml", f"[data] {key} not found: {value}")

    if not config.get("backup", {}).get("destination"):
        report.add("INFO", "backup", "thesis.toml", "no [backup].destination: python backup.py is not set up")


def load_library(root):
    """{key: {"pdf": bool, "read": bool, "check": bool}} from references/library."""
    library = {}
    for note in sorted((root / "references" / "library").glob("*.md")):
        text = note.read_text(encoding="utf-8", errors="replace")
        front = re.match(r"---\n(.*?)\n---", text, flags=re.S)
        library[note.stem] = {
            "pdf": note.with_suffix(".pdf").exists(),
            "read": "> - List highlights" not in text,
            "check": bool(front and "CHECK:" in front.group(1)),
        }
    return library


def check_references(root, library, report):
    inbox = root / "references" / "inbox"
    waiting = [f for f in inbox.rglob("*") if f.suffix.lower() in (".pdf", ".bib")] if inbox.exists() else []
    if waiting:
        report.add("SHOULD", "inbox", "references/inbox", f"{len(waiting)} file(s) waiting: run  python parse_refs.py")
    incoming = [f for f in (root / "inbox").glob("*") if f.name != "README.md"] if (root / "inbox").exists() else []
    if incoming:
        report.add("INFO", "inbox", "inbox", f"{len(incoming)} item(s) not sorted yet: ask Claude to sort the inbox")
    for key, info in library.items():
        if info["check"]:
            report.add("SHOULD", "reference details", f"references/library/{key}.md", "details marked CHECK: verify them")


def main():
    parser = argparse.ArgumentParser(description="Pre-submission check of the thesis.")
    parser.add_argument("--final", action="store_true", help="treat draft settings as things to fix")
    parser.add_argument("--root", default=Path(__file__).resolve().parents[3], type=Path)
    args = parser.parse_args()
    root = args.root.resolve()

    report = Report()
    sources = scan_sources(root)
    library = load_library(root)
    labels = check_sources(sources, library, report)
    built = check_log(root, sources, labels, library, report)
    check_config(root, args.final, report)
    check_references(root, library, report)

    stamp = built.strftime("%Y-%m-%d %H:%M") if built else "no build yet"
    report.print(f"THESIS CHECK{' (final)' if args.final else ''} -- last build: {stamp}")
    sys.exit(1 if report.count("MUST") else 0)


if __name__ == "__main__":
    main()
