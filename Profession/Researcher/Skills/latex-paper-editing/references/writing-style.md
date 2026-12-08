# Paper-writing conventions

## Source conventions

- Put one sentence on each source line and separate paragraphs with a blank line.
- Preserve the project's coauthor comment macros, such as `\authornote{...}`, until explicitly resolved.
- Preserve `%`-commented draft history unless cleanup is requested.
- Use existing tool and method macros. Define a new macro in the project's macro file instead of hard-coding a repeated tool name.
- Use a non-breaking space before citations: `~\cite{key}`. Combine multiple keys in one citation command.
- Follow the project's `\Cref` and `\cref` convention instead of introducing bare `\ref`.
- Match the surrounding convention for identifiers, signals, and inline code; do not mix `\texttt` and `{\tt ...}` styles arbitrarily.
- Put technical percentages, equations, and symbolic quantities in math mode; leave ordinary prose counts as text.
- Reserve `\emph{...}` for introducing a term, not for rhetorical emphasis.
- Avoid contractions in formal prose.
- Keep large figures and tables in separate source files and include them using the project's existing structure.
- Match the list environment already used in the file.

## Prose

- Write direct, declarative, technical English with the claim near the start of the sentence.
- Prefer plain verbs such as “use” and “show” over ornate synonyms.
- Support quantitative background claims with citations.
- State what was measured and what was not as facts; do not add defensive qualifiers.
- Use first-person plural for methodological choices.
- Compare tools with specific measurements, never with editorial judgments.
- Avoid filler, repeated re-introductions, and unsupported terms such as “novel”, “powerful”, or “state of the art”.
- The words “rather than”, “and not”, “instead of”, and the shape “not X but Y” are banned outright. Do not replace one with another. State the positive fact and stop: write “The controller retains a request until the receiver acknowledges it.” A contrast clause only pre-empts a misreading; the positive sentence carries the logic by itself.
- Avoid stacking protective qualifiers: no “to be fair”, “admittedly”, “we note that”, “it should be noted”, “arguably”, “in principle”, “strictly speaking”, “merely”. One plain declarative sentence per fact.

## Common paper structure

For an introduction, prefer this progression when it fits the existing paper:

1. domain importance;
2. gap or challenge;
3. existing approaches and concrete limitations;
4. the paper's approach, introduced with its macro;
5. evaluation headline and contributions.

For an evaluation section:

1. record implementation details, versions, solvers, simulators, and benchmark provenance;
2. describe baselines and any conversion needed for fair comparison;
3. organize results by metric;
4. state quantitative results before interpretation;
5. discuss underperforming cases honestly.

For an abstract, aim for four to six sentences: problem, limitation of existing approaches, introduced method, and headline empirical result.

Do not move sections or subsections without explicit confirmation because venue limits and review history may constrain the structure.
