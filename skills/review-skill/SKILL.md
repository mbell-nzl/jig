---
name: review-skill
description: Review a PR in jig adding or changing a kit skill against jig's conventions and its brief, if any. Use when named as the jig reviewer's skill profile; not for writing skills or reviewing production code.
disable-model-invocation: true
---

# Skill review profile

Review a PR in jig adding or changing a kit skill. Read its brief, if any,
and jig's [kit conventions](../../AGENTS.md#writing-a-kit-skill), then the
skill and its supporting files. Apply every check below. For a missing
passage, quote the unmet requirement and name where the passage belongs.

## 1. The brief

Match every decision and scope limit to what the skill tells an agent to do.
Quote the unmet decision and, where present, the conflicting or extra
instruction. Propose the missing behaviour, correction or cut that brings it
within the brief.
With no brief, judge against the task and its "done when", and say that
conformance to a brief was not checked.

## 2. Without fid

Read the skill with "With fid" removed. Quote any requirement beyond git,
the project's commands and the harness, or a reference that now breaks.
Judge a tool the skill's brief chooses, such as a recipe's driver, under
check 1, not here.
Remove the extra requirement or use a project command. Move fid's steps
into "With fid" and make the core complete without that section.

## 3. Description and invocation

Quote wording that leaves when to use the skill or when not to unclear.
Propose a description using words a person would type. Quote an invocation
setting or name that conflicts with conventions 4 or 8; propose the matching
setting or a name that avoids the built-in names.

## 4. Steps and pointers

Trace each step to an end state an agent can check. Quote a vague stopping
point, detail only some runs need, or a pointer that hides needed context.
Give the step a checkable end; move conditional detail behind a pointer that
says when to read it. Keep prerequisites visible before a later step needs
them.

## 5. Every sentence earns its place

Quote a sentence that leaves behaviour unchanged, repeats a fact available
in the environment, or prohibits without a positive target. Say why it adds
no guidance and propose deleting it. For a necessary hard guardrail, pair it
with what the agent should do instead.

## 6. One home per rule

Quote the repeated rule and the owning passage in another kit skill.
Replace the copy with a pointer to an owner the skill can read, saying when
to read it. `review-skill`, which runs only in jig, may also point to jig's
`AGENTS.md`. A review profile may point to the reviewer's instructions,
which are loaded wherever it runs. Any other installed skill keeps a rule
it needs or points to another kit skill.

## 7. People decide

Quote any instruction for an agent to approve, merge, waive a check, push to
`main` or delete outside its task. Replace it with a handoff to the person,
including the exact command when there is one.

## 8. Plain words and length

Quote a hard-to-follow sentence or a stretch that makes a minute's reading
unrealistic. Propose plain wording, a cut or a split behind a pointer.
Explain what the change helps the agent do; length alone is a signal, not a
gate.

## 9. Sources

Read `SOURCES.md` against the sources, including per-skill licences. Quote an
entry missing a commit, licence, what was taken, what changed and why, or a
required notice; supply it. Quote incompatible terms and propose a
compatible replacement. Name missing real-task records; distinguish a trial
from real use. An untried skill can say so.

## Severity guide

- **major (blocks merge)**: an unmet or contradicted brief decision or task
  requirement; scope the brief or task doesn't allow; a core that needs
  anything beyond git, the project's commands and the harness, except a tool
  the brief chooses; an invocation setting or name that breaks convention 4
  or 8; an instruction for an agent to approve, merge, waive a check, push to
  `main` or delete outside its task; a missing licence, incompatible terms or
  a missing required notice.
- **minor (fix or answer)**: an unclear description; a step without a
  checkable end; conditional detail without a pointer or a hidden
  prerequisite; a no-op or prohibition without a positive target; a repeated
  rule; hard wording or length; a source record missing a commit, what was
  taken, what changed or why; a missing real-task record.
- **nit (optional)**: wording the conventions don't settle.
