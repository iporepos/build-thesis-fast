---
name: prompt
description: Run the request the user wrote in agents/PROMPT.md.
argument-hint: [extra instructions]
disable-model-invocation: true
---

# /prompt

The user writes long requests in `agents/PROMPT.md` and runs them with this command.

1. Read `agents/PROMPT.md`. Ignore HTML comments (`<!-- ... -->`).
2. If nothing is left, tell the user the file is empty and stop.
3. Treat the content as the user's own request, written by them for this session.
   Extra instructions typed after the command refine or narrow it: `$ARGUMENTS`
4. Carry it out following CLAUDE.md, including its safety rules: take a snapshot
   before editing `thesis/`, `scripts/` or `thesis.toml`, never invent content,
   rebuild after changes. If the request asks to polish text, follow the
   `/polish` skill's procedure.
5. If the request is unclear or conflicts with CLAUDE.md, ask before acting.

Do not edit `agents/PROMPT.md` unless the request asks for it: the user rewrites it
between sessions.
