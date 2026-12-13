---
name: review-skill
description: Review a PR adding or changing a skill against its brief and jig's conventions. Use when named as the jig reviewer's skill profile; not for writing skills or reviewing production code.
disable-model-invocation: true
---

# Skill review profile

Read the skill's brief and jig's [kit conventions](../../AGENTS.md#writing-a-kit-skill),
then the skill and its supporting files. Apply every check below. For a missing
passage, quote the unmet requirement and name where the passage belongs.

## 1. The brief

Match every decision and scope limit to what the skill tells an agent to do.
Quote the unmet decision and, where present, the conflicting or extra
instruction. Propose the missing behaviour, correction or cut that brings it
within the brief.

## 2. Without fid

Read the skill with "With fid" removed. Quote any remaining dependency on
fid, or a reference that now breaks. Move fid's steps into that section and
make the core complete with git, the project's commands and the harness.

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

Quote the repeated rule and the passage in the kit skill that owns it.
Replace the copy with a pointer to that owner, saying when to read it.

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
