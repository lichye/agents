---
name: develop-engineer-skills
description: Co-design, create, revise, validate, and evaluate reusable skills under `Profession/Engineer/Skills/`. Use when the user wants Engineer Leader to develop an Engineer capability, turn repeated engineering practice into a skill, improve an existing Engineer skill, add skill references or scripts, or update the Engineer skill registry.
---

# Develop Engineer Skills

## Define the capability with the user

Use the strongest available model. Establish concrete examples, triggering
requests, expected outputs, evidence requirements, and failure modes. Decide
whether the capability belongs in a new skill, an existing skill, a project
instruction, or the Engineer profession guide.

Keep project-specific status and changing facts outside the skill. A skill
contains reusable procedural knowledge, not a project notebook.

## Inspect the existing surface

Read `Profession/Engineer/Skills/registry.md`, the one relevant existing skill
when any, and the repository's current skill-creation instructions. Inspect Git
status before editing and preserve unrelated or unknown changes. Do not scan
every Engineer skill merely for background.

## Design and implement the skill

Use lowercase hyphenated skill names and a required `SKILL.md` with only
`name` and `description` in YAML frontmatter. Put all trigger conditions in the
description. Write the body as concise imperative instructions for another
Agent.

Apply progressive disclosure:

- keep the core workflow in `SKILL.md`;
- put detailed domain guidance in one-level `references/` files;
- add `scripts/` only for repeated deterministic work and test them directly;
- add `assets/` only when the skill uses them in produced output;
- maintain matching `agents/openai.yaml` metadata when the repository uses it.

Use the available skill initializer for a new skill and the repository's
validator after editing. Update `Profession/Engineer/Skills/registry.md` with
one precise task-to-skill route.

## Evaluate without leaking the answer

After development authorization, use Builder-tier workers for bounded skill
implementation or independent review and Runner-tier workers for validation
commands. For realistic forward tests, provide the skill and a normal user
task without disclosing the intended answer or suspected defect.

Review the resulting artifact, not only the worker report. Iterate when the
skill triggers too broadly, omits necessary evidence, duplicates project
instructions, or carries unnecessary context.

## Finish

Validate the skill folder, inspect the diff, confirm the registry route, and
report concrete examples covered, validation performed, limitations, and any
remaining design decision for the user.
