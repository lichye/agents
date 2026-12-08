---
name: latex-paper-editing
description: Edit and verify LaTeX research papers, especially Overleaf-synchronized projects that require minimal source changes, mirrored update files, reproducible compilation or latexdiff output, and consistent academic prose. Use for .tex, .bib, figures, tables, camera-ready fixes, revision diffs, abstracts, introductions, evaluation sections, and copy-pasteable Overleaf handoff artifacts.
---

# LaTeX Paper Editing

## Start safely

1. Read the repository instructions and inspect the working tree before editing.
2. Identify the canonical source, the Overleaf mirror, and any immutable archive.
3. Read the surrounding section, local macros, and nearby formatting conventions.
4. Preserve unrelated user and co-author changes.
5. For a newly supplied Overleaf archive, inspect and extract it into a fresh directory before comparing it with the existing working copy.

Read [references/overleaf-workflow.md](references/overleaf-workflow.md) when the task involves an Overleaf mirror, an `update/` handoff, a camera-ready point fix, a refreshed zip, compilation, or `latexdiff`.

Read [references/writing-style.md](references/writing-style.md) before drafting or rewriting paper prose.

## Edit the smallest sufficient scope

- Make only changes required by the user's request.
- Preserve section structure, terminology, tool macros, comment macros, and commented-out history unless explicitly asked to change them.
- Prefer local formatting controls for isolated camera-ready problems.
- Do not clean unrelated warnings, generated files, or surrounding prose.
- Put figures, tables, plots, and data beside the project's existing corresponding sources.

## Maintain the Overleaf handoff

When the project uses the mirrored `update/` convention, create a complete updated copy of every changed source file under `update/`, mirror its relative path, and append `_update` before the extension. Treat the canonical source file as authoritative and overwrite any earlier `_update` copy for the same file.

Do not create update copies for files that were only inspected or compiled.

## Verify proportionately

1. Compile through the project's normal bibliography and rerun cycle when tools are available.
2. Inspect the log for structural LaTeX failures and unresolved rerun warnings.
3. Inspect the rendered PDF or extracted PDF text when numbering, placement, overflow, or visible diff artifacts matter.
4. Search labels and references before removing a table, figure, or section.
5. Compare final output with the exact requested change; do not treat successful compilation alone as sufficient.

## Report the handoff

List:

- canonical files changed;
- matching `update/..._update.*` files, when required;
- compilation or diff checks run and their outcomes;
- remaining pre-existing warnings or limitations.
