"""
Check that polishing changed only the language of a .tex file.

Compares a file as it is now against its copy inside a snapshot zip and
reports any change to what polishing must never touch: labels, references,
citations, math, environments, inputs, graphics and numbers in the text.
Comments are ignored, so added "% TODO(claude): ..." lines are fine.

Usage
-----
    python .claude/skills/polish/check_latex.py <snapshot.zip> <file.tex>

    <file.tex> is the project-relative path, e.g. thesis/chapters/chapter_b.tex.
    Exit code 0 when everything matches, 1 when something changed.
"""

import argparse
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

# Each check: name -> regex whose matches must be identical before and after
CHECKS = {
    "labels": r"\\label\{([^}]*)\}",
    "references": r"\\(?:[cC]ref|ref|eqref|autoref|pageref|nameref)\*?\{([^}]*)\}",
    "citations": r"\\\w*cite\w*\*?(?:\[[^\]]*\])*\{([^}]*)\}",
    "environments": r"\\begin\{([^}]*)\}",
    "inputs": r"\\(?:input|include)\{([^}]*)\}",
    "graphics": r"\\includegraphics(?:\[[^\]]*\])?\{([^}]*)\}",
    "inline math": r"(?<!\\)\$(?!\$)(.+?)(?<!\\)\$",
    "display math": r"\\\[(.+?)\\\]",
}
MATH_ENVS = r"\\begin\{(equation|align|gather|multline)(\*?)\}(.+?)\\end\{\1\2\}"
NUMBER = r"(?<![\\\w])\d+(?:[.,]\d+)*"


def strip_comments(text):
    """Drop everything after an unescaped % on each line."""
    return "\n".join(re.sub(r"(?<!\\)%.*", "", line) for line in text.splitlines())


def normalize(value):
    return re.sub(r"\s+", " ", value).strip()


def extract(text):
    text = strip_comments(text)
    found = {
        name: Counter(normalize(m) for m in re.findall(pattern, text, flags=re.S))
        for name, pattern in CHECKS.items()
    }
    # One entry per key: \cite{a,b} -> a, b
    for name in ("references", "citations"):
        found[name] = Counter(
            key.strip() for group in found[name].elements() for key in group.split(",")
        )
    found["math environments"] = Counter(
        normalize(m[2]) for m in re.findall(MATH_ENVS, text, flags=re.S)
    )
    # Numbers in the prose only: remove commands with arguments and math first
    prose = re.sub(MATH_ENVS, " ", text, flags=re.S)
    prose = re.sub(CHECKS["display math"], " ", prose, flags=re.S)
    prose = re.sub(CHECKS["inline math"], " ", prose, flags=re.S)
    prose = re.sub(r"\\[a-zA-Z@]+\*?(\[[^\]]*\])*(\{[^}]*\})*", " ", prose)
    found["numbers"] = Counter(re.findall(NUMBER, prose))
    return found


def compare(before, after):
    """List of human-readable differences, empty when nothing changed."""
    problems = []
    for name in before:
        removed = before[name] - after[name]
        added = after[name] - before[name]
        if removed:
            problems.append(f"{name} removed: {sorted(removed.elements())}")
        if added:
            problems.append(f"{name} added: {sorted(added.elements())}")
    return problems


def main():
    parser = argparse.ArgumentParser(description="Check that polishing changed only the language.")
    parser.add_argument("snapshot", help="snapshot zip taken before polishing")
    parser.add_argument("file", help="project-relative path of the polished .tex file")
    args = parser.parse_args()

    member = Path(args.file).as_posix()
    with zipfile.ZipFile(args.snapshot) as zf:
        if member not in zf.namelist():
            sys.exit(f"'{member}' is not in {args.snapshot}")
        before = zf.read(member).decode("utf-8")
    after = (ROOT / member).read_text(encoding="utf-8")

    problems = compare(extract(before), extract(after))
    if problems:
        print(f"CHANGED beyond language in {member}:")
        for p in problems:
            print(f"  - {p}")
        sys.exit(1)
    print(f"OK: labels, references, citations, math, environments, inputs, graphics and numbers unchanged in {member}")


if __name__ == "__main__":
    main()
