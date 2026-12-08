# Overleaf and verification workflow

## Mirrored update files

When a local project is a working mirror of an Overleaf source, leave a clear copy-pasteable artifact under its `update/` directory.

- Store the complete new file, not a patch.
- Mirror the source-relative path inside `update/` to avoid collisions.
- Append `_update` immediately before the extension.
- Overwrite the previous update copy when editing the same source again.
- Keep `_update` files only under `update/`; never edit one as the canonical source.
- Exclude generated `.aux`, `.log`, `.bbl`, `.synctex.gz`, and PDF files.

Examples:

- `paper.tex` becomes `update/paper_update.tex`.
- `section/Evaluation.tex` becomes `update/section/Evaluation_update.tex`.
- `Evaluation/main-table.tex` becomes `update/Evaluation/main-table_update.tex`.
- `refs.bib` becomes `update/refs_update.bib`.

## Camera-ready point fixes

Apply the narrowest change that resolves a publisher or formatting comment.

- Prefer a locally scoped `\allowbreak`, `\linebreak`, `\sloppy`, width adjustment, placement adjustment, or wording-preserving edit.
- Do not restructure prose or rename concepts for a local layout problem.
- Report unrelated overfull boxes separately instead of silently fixing them.
- Keep only actually changed sources in the update package.
- State exactly which sources differ from the previous submission.

## Refreshing from an Overleaf zip

1. Inspect the archive contents before extraction.
2. Extract into a fresh, clearly named directory rather than mixing it into an old build tree.
3. Compare the upload against the current working copy; a co-author may already have made part of the requested change.
4. If the upload already contains the change, say so and restrict work to compilation or verification.
5. Create a replacement archive or PDF only when the user asks for that deliverable.

## Creating a revision diff

1. Keep the original source immutable in a dedicated diff work directory.
2. Compile the latest source far enough to create its bibliography output.
3. Prefer `latexdiff --flatten` when the paper uses `\input{...}` files.
4. Reuse the project's existing diff markup style.
5. Patch only generated diff noise, such as moved-caption fragments, headings matched against comments, or diff markers placed before `booktabs` rules.
6. Compile until rerun warnings are resolved.
7. Inspect extracted PDF text for known visible artifacts and check the log for `LaTeX Error`, `Fatal error`, `Emergency stop`, `Undefined control sequence`, and `Misplaced`.
8. Copy only final requested diff artifacts from the work directory into the deliverable directory.

## Tables, figures, and plots

- Confirm final numbering from the rendered PDF, not only from commented `\input` lines.
- Search for every label reference before removing a table or figure.
- If plot points are directly labelled, prefer omitting a redundant legend.
- For `symbolic x coords`, require exact agreement between every coordinate and declared symbol.
- Follow the existing project location for figure source, plot data, and tables.
