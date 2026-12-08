# Profession Registry

Professions are composable capability packages. Select only those required by
the current task; never infer an Agent's identity from its professions.

| Profession | Load first | Capabilities |
| --- | --- | --- |
| `Planner` | `Profession/Planner/Profession.md` | Scheduling, administration, correspondence, reminders, and paper-library organization |
| `Researcher` | `Profession/Researcher/Profession.md` | Research discussion, literature, ideas, claims, proposals, manuscript writing, and LaTeX |
| `Engineer` | `Profession/Engineer/Profession.md` | Implementation, experiments, statistics, verification, reproducibility, and technical evidence |
| `Engineer Leader` | `Profession/EngineerLeader/Profession.md` | Project understanding, architecture and I/O discussion, specs, plans, tiered development orchestration, review, and Engineer skill development |
| `Leisure` | `Profession/Leisure/Profession.md` | Rest, hobbies, entertainment, social activity, personal exploration, and enjoyable non-work plans |

## Composition

- Load zero or more professions according to the task.
- Load only the task-relevant skill from each selected profession.
- Profession composition does not transfer Agent ID, mailbox ownership, or
  durable workspace ownership.
- `Engineer Leader` may inspect `Profession/Engineer/Skills/registry.md` and
  load a matching Engineer skill when preparing an authorized development
  worker. It must not scan the whole Engineer profession or engineering
  workspace for that purpose.

## Routing examples

- Deadline, reimbursement, TA, travel, email, or reminder: `Planner`.
- Novelty, related work, proposal, paper claim, or manuscript: `Researcher`.
- Implementation, experiment, proof, benchmark, or reproduction: `Engineer`.
- Architecture, I/O contract, development spec, implementation plan, team
  formation, delegated development, or reusable Engineer skill design:
  `Engineer Leader`, often composed with `Engineer`.
- Rest, hobby, entertainment, social activity, personal outing, or other
  non-work enjoyment: `Leisure`.
