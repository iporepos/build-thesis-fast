---
name: check
description: Check the thesis before sending it to the advisor or depositing it - build errors, undefined references and citations, duplicate labels, missing files, template placeholders and filler, TODO notes, figures never referred to, lines in the margin, reference library issues. Use when the user asks to check, review for errors, or get the thesis ready to send.
argument-hint: [final]
---

# /check

Find what is wrong or unfinished in the thesis, and explain it in plain words.
Arguments: `$ARGUMENTS` (`final` = also flag settings that must change for the
final deposit: draft watermark, line numbers).

## 1. Build, then check

1. `.venv/Scripts/python build.py`. A failed build is fine: the log still says why.
2. `.venv/Scripts/python .claude/skills/check/check_thesis.py` (add `--final` for
   `final`). It prints MUST / SHOULD / INFO findings with `file:line` locations,
   and exits 1 when something MUST be fixed.

Do not change anything in this step.

## 2. Report

Explain the findings to the author, most important first, in plain words. Keep
it short and group what belongs together:

- **MUST**: one line each, with location and what it means for the PDF ("the
  text says 'Figure ??' here"). For each, say the likely cause and the fix:
  - undefined reference: probably a typo; name the closest existing `\label`;
  - unknown citation: name the closest key in `references/library/`, or say
    the paper must go into `references/inbox/` and through `python parse_refs.py`;
  - duplicate label: which two places, and that one must be renamed;
  - LaTeX error: the line and what it means, not the raw message.
- **SHOULD**: summarize repeated kinds instead of listing them all ("template
  sample text is still in 9 files", "14 placeholders left in thesis.toml: your
  name, the committee, ..."). List `% TODO` notes and figures or tables never
  referred to one by one: they need the author's decisions.
- **INFO**: two or three lines at most.

End with the overall state in one sentence (for example "Ready to send once the
two broken references are fixed") and offer to fix what can be fixed.

## 3. Fixing (only after the author agrees)

- Take a snapshot first: `.venv/Scripts/python snapshot.py "before check fixes"`.
- Fix mechanically only what has one right answer: a mistyped `\ref` or `\cite`
  key (when the intended target is clear), a duplicate label (rename the newer
  one and update its references), placeholders whose value the author gives you.
- A figure or table never referred to needs a sentence in the author's voice:
  propose one and let the author accept it. Never write claims about results.
- Lines in the margin: suggest rewording or a break point (`\allowbreak`, `\-`,
  `\url{}` for long addresses); a long unbreakable word may need `\-` hyphens.
- Never remove `% TODO(claude)` notes or filler text on your own: they mark
  content only the author can write.
- After fixing, run steps 1 and 2 again and report what is left.
