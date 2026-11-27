---
name: read-paper
description: Read a reference's PDF from references/library and write its summary, page-referenced findings and relevance to the thesis into the Overview of its note. Use when the user asks to read, summarize or take notes on a paper or reference in the library.
argument-hint: <citation key ...> | new | <subject>
---

# /read-paper

Turn a library PDF into notes Claude and the author can work from without
reopening the PDF. Arguments: `$ARGUMENTS`

## 1. Resolve which references

- One or more citation keys (`Beven_2006_a`): `references/library/<key>.md`.
- `new`: every note whose Overview still holds the template placeholder
  (`> - List highlights`) and that has a PDF.
- A subject (`hydrology`): notes whose frontmatter `subject` matches, unread ones only.
- Nothing given: ask which.

If the batch has more than 5 references, say how many and confirm before starting.
A note without a PDF (`pdf:` empty, or no `<key>.pdf` next to it): skip it and say
so. Never summarize a paper from its title or abstract alone.

## 2. Read

Read `references/library/<key>.pdf` with the Read tool, in page ranges (at most 20
pages per call) until you have covered the whole text; skim the reference list.
Also read the note's frontmatter, and the "Thesis" and "Terms" sections of
`agents/MEMORY.md` to judge relevance.

Page numbers: use the page number printed on the page. If the PDF has none, use
the PDF page and write it as `pdf p. 7`.

## 3. Write the Overview

Edit only the `# Overview` section of the note, between `# Overview` and the next
`---`. Replace the placeholder content with this structure (Obsidian callouts):

```markdown
# Overview

> [!Abstract]+ Highlights
> - <main finding, one line> (p. 12)
> - <second finding> (p. 15)

> [!Example]+ Related
> - [[Other_2019_a]]: <how they relate, one line>

## Summary

**Question.** <what the paper asks, 1-2 sentences>

**Methods.** <data, site, period, model or design, 2-4 sentences>

**Findings.**
- <finding with numbers as reported, units included> (p. 12)
- ...

**Limitations.** <as stated by the authors, plus any obvious ones, marked "(our reading)">

**Relevance to the thesis.** <where it supports, contrasts or frames the thesis,
naming chapters when clear; "unclear" if MEMORY.md gives no basis>

## Quotes

> "<verbatim sentence worth citing>" (p. 14)
```

Rules:

- Every finding and quote carries a page. Quotes are verbatim; numbers and units
  exactly as in the paper.
- Write only what the paper says. Your interpretation goes only in
  "Relevance to the thesis" and in limitations marked "(our reading)".
- Related: link only to notes that exist in `references/library/`, and only for
  a concrete reason (one cites the other, same method, opposite result). Leave
  the callout with `> - none yet` rather than guess.
- Keep the summary short: the note is a map back to the paper, not a copy.
- Write in the thesis language (`[document].language` in `thesis.toml`); quotes
  stay in the paper's language.
- Never touch the frontmatter, `# Comments` (the author's own notes),
  `# References` or `# Bibliographic information`. If the frontmatter metadata
  looks wrong (year, journal, authors), report it instead of fixing it.

If the Overview already has content that is not the placeholder, ask before
replacing it.

## 4. Report

Per reference, in plain words: one line on what it is about, its most important
finding for the thesis, and anything that needs the author's attention (metadata
issues, a skipped note, a paper that seems off-topic).
