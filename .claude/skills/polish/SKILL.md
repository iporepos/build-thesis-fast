---
name: polish
description: Polish the style and grammar of a thesis chapter or section in place, following agents/WRITING_STYLE.md, with the content frozen. Use when the user asks to polish, proofread, improve the writing, fix grammar or style of thesis text.
argument-hint: <chapter file or section label> [light|standard|deep]
---

# /polish

Improve the language of thesis text in place. The author owns the content; you
edit the language only. Arguments: `$ARGUMENTS`

## 1. Resolve the target and level

- Target: a chapter file (`chapter_b`, `chapters/chapter_b.tex`,
  `thesis/chapters/chapter_b.tex`), a front matter file (`abstract`), or a section
  label (`sec:b:methods`, found with Grep in `thesis/`). All targets live in
  `thesis/`. If no target is given or it is ambiguous, ask which one.
- Level: `light`, `standard` or `deep`. Default `standard`.

| Level | Applies |
|---|---|
| `light` | grammar, spelling, punctuation; WRITING_STYLE Part 1, S and A tiers |
| `standard` | + Part 1, B and C tiers; claim-first paragraph openings; one term per concept; inline glosses; plain verdicts where the author's evidence supports them |
| `deep` | + reorder sentences within a paragraph for flow |

If `agents/WRITING_STYLE.md` has been replaced and no longer has these tiers, map
the levels onto its content: `light` = its most basic corrections, `deep` = all of it.

## 2. Prepare

1. Read `agents/WRITING_STYLE.md` in full, and the "Terms" and "Writing" sections
   of `agents/MEMORY.md`. Logged terms and writing choices override the style
   guide's general advice.
2. Take a snapshot and note its file name from the output:
   `.venv/Scripts/python snapshot.py "before polish <target> <level>"`
3. Read the target file. For a section label, work from that `\section` to the
   next heading of the same or higher level.

## 3. Edit

Work one section (or a few paragraphs) at a time with the Edit tool.

Never:

- add, remove, strengthen or weaken a claim; change a number, result or unit;
- move material between sections;
- touch `\label`, `\ref`/`\cref`/`\Cref`, `\cite`, macros, math, environments,
  `\input`, `\includegraphics` (except to fix a clear error, which you report);
- replace the author's technical terms with synonyms.

Always:

- keep the author's voice;
- in `.tex`, count dashes as typed: `---` (em) and `--` (en), plus `—` and `–`;
- when something needs the author's judgment (missing citation, unsupported claim,
  unclear meaning, a WRITING_STYLE Part 2 structural issue), add a comment on its
  own line above the paragraph instead of fixing it:
  `% TODO(claude): <what the author should decide>`
- if the text is not in English, apply the spirit of Part 1; its word lists are
  English-specific.

## 4. Verify

1. Run the content check against the snapshot:
   `.venv/Scripts/python .claude/skills/polish/check_latex.py snapshots/<snapshot>.zip thesis/<path>.tex`
   If it reports changes, restore those items exactly as they were and rerun until it says OK.
2. Run the WRITING_STYLE final pass checklist on the edited text.
3. Build: `.venv/Scripts/python build.py`. If it fails, fix the cause (see `build/main.log`).

## 5. Report

Briefly, in plain words:

- what changed, by section (kinds of edits, not every edit);
- every `% TODO(claude)` added, with its line;
- terms used inconsistently in the text that `agents/MEMORY.md` does not settle yet:
  ask which one to keep, and log the answer;
- the snapshot name, and that unzipping it into the project folder restores the
  previous version.
