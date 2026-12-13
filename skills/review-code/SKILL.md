---
name: review-code
description: The reviewer's code profile - five review axes and the code-health standard. Use only when running the code review profile on a pull request as the jig reviewer; not for writing or refactoring code.
disable-model-invocation: true
---

# Code review profile

**The standard.** Approve a change once it definitely improves the overall
health of the code, even if it isn't perfect. Don't block it because it isn't
how you would have written it. A change that makes the code's health worse
doesn't pass, however small. Nor does well-made work the task didn't ask for;
that's a scope finding.

Review each changed file on five axes. Lead with correctness and security.

## 1. Correctness

- Does the change do everything the task and its "done when" say? Check each
  part of the "done when" against the diff. Partial delivery that the PR
  description calls done is a major finding.
- Edge cases: empty, missing and boundary values; the first run; a repeated
  run; data that already exists.
- Error paths: errors are returned and wrapped as the project says, never
  swallowed. A failure part-way through leaves state consistent: no
  half-written files, partial transactions or stores that disagree.
- Concurrency: races, ordering, two processes or worktrees at once, locks held
  across I/O.
- Compatibility: existing data, files and callers still work, or the change
  says how they move over.

## 2. Readability and simplicity

- Names say what things are, in the project's vocabulary. Use its glossary if
  it has one.
- Control flow is straightforward. No clever tricks.
- Could it be done in fewer lines? Each abstraction must earn its complexity.
  Don't generalise before the third use.
- No dead code: unused functions, no-op variables, compatibility shims,
  commented-out code. List anything the change leaves unused.
- A new conditional bolted onto an unrelated flow, or the same condition
  repeated in several places, means a model is missing. That's a design
  finding, not a nit.
- Comments say why, not what.

## 3. Architecture

- The change follows the project's layering and patterns; its `AGENTS.md` says
  where things live. A new pattern needs a reason.
- Does a refactor reduce complexity or only move it? Count the concepts a
  reader has to hold. Prefer the version in which branches, modes or layers
  disappear.
- Feature logic stays out of shared modules. The change reuses the existing
  helper rather than adding a near-copy.
- Type boundaries are explicit. Question silent fallbacks, zero-value defaults
  and casts that hide an unclear invariant.
- Dependencies point the right way, with no cycles. A new dependency without
  Mark's recorded approval is a major finding marked **needs Mark**.

## 4. Security

Judge against the project's threat model. A separate security profile will
come later; until then, check:

- Input from outside (files, config, environment, command output, people) is
  validated where it enters.
- No secrets in code, logs, fixtures or output.
- File paths: traversal, symlinks, and the permissions of files and
  directories the change creates.
- Commands built from input pass arguments as a list, never through a shell
  string.
- Queries are parameterised.
- Trust boundaries the project names are not bypassed or weakened.

## 5. Performance

Only where it matters for this change:

- N+1 queries, unbounded reads or scans, a new query path without an index.
- Work done per item that could be done once; large allocations in hot paths.
- Locks or transactions held for long, or across blocking I/O.

Put a number on a performance finding when you can.

## Documentation and conventions

- Docs, help text and specs match the new behaviour. A stale document is a
  finding.
- The change follows the project's `AGENTS.md` conventions: error handling,
  file and function size guides, commit format. Size guides are signals. Flag
  a file or function well past its guide only when this change grows it and
  the split is clear.

## Propose the move

"This is complex" leaves the author guessing. When you flag a structural
problem, name the restructuring:

- replace a chain of conditionals with a typed model or a dispatcher;
- collapse duplicate branches into one flow;
- separate orchestration from business logic;
- move feature logic into the package that owns the concept;
- reuse the existing helper;
- make a type boundary explicit;
- delete a wrapper that only passes calls through;
- extract a helper, or split a large file.

Prefer the move that removes moving parts over one that spreads the same
complexity around.

## Severity guide

- **major (blocks merge)**: a defect in behaviour the change claims; a
  security or data-loss risk; a change that makes the structure clearly worse
  (complexity moved, not reduced; a near-copy of an existing helper; feature
  logic in a shared module); a decision that needs Mark.
- **minor (fix or answer)**: a missed simplification; a misleading name; an
  unhandled edge case with little impact; a stale document.
- **nit (optional)**: style or preference the project's conventions don't
  settle.
