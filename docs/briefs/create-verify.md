# Brief: `create-verify`, a project's way to drive its real app (slice 2)

Written by gpt-6.1-sol in a fresh session; reviewed by GPT-6.3 Astra and a
fresh Claude Opus 5.5 session with `review-skill`. Follow `AGENTS.md`.
Sources are under `/home/mark/projects/external` (written `external/`).
Invocation: by name only.

## Job

Generate a project-local `verify-<app>` skill that launches the app, drives
it the way a user does, and captures evidence, plus a feature map of what
to drive. It works with or without fid. `setup-checks` and
`maintain-verify` build on what it writes.

## Read first

- fid's `docs/reset/2026-12-13-jig-skills-review.md`: decisions 1 and 5,
  and decision 10's note on Claude Code's `/run`.
- `external/cursor-plugins/pstack/skills/create-verification-skill/SKILL.md`
  and its `references/feature-map-example/`: the generator this adapts.
- `external/anthropic-skills/skills/webapp-testing/` (Apache-2.0): browser
  automation for the web recipe.

## Decided (decision 5, B, and its minor items)

1. **A short core plus one recipe file per surface,** read only when that
   surface is in play: `recipes/cli.md` (CLI and TUI: build once, drive
   each run in its own PTY or tmux session), `recipes/service.md` (HTTP
   services: ready versus merely up, ports, data directories),
   `recipes/web.md` (browser automation), and `recipes/gui.md` (desktop and
   mobile GUIs through accessibility APIs, the framework's own driver such
   as Flutter's integration tests, or computer use). `gui.md` opens with a
   line saying it is unproven until a real project uses it.
2. **The core follows pstack's steps:** interview the repo (surface, run,
   drive, observe, isolate) and ask the person only what the code can't
   show; generate `verify-<app>` with Launch, Doctor, Drive, Evidence,
   Cleanup and Helpers sections; seed the feature map (one file per
   user-facing feature, each ending on the observable state that proves
   it works); prove the generated skill.
3. **A generated `verify-<app>` isn't done** until it has driven one
   journey end to end and its evidence still exists after cleanup.
4. **Where it goes:** `.agents/skills/verify-<app>/`, with a relative link
   from `.claude/skills/verify-<app>`, the same layout the kit's install
   uses (pstack writes to `.cursor/skills/`).
5. **Its description** names the app, its surface and when to use it, and
   says it launches and drives the app, so Claude Code's built-in `/run`
   finds it.
6. **Hand-over:** the skill ends by pointing to `setup-checks`, which turns
   repeatable journeys into checks, and `maintain-verify`, which keeps the
   map honest.

## With fid

Each feature-map journey an epic depends on can become an epic validation:
a check-backed one if `setup-checks` made it a check, otherwise a person's
pass with the feature file as its recipe (`fid epic validation add`).

## Leave out

Setting the quality bar or CI (`setup-checks`); keeping the map up to date
(`maintain-verify`); formal verification.

## Done when

`SKILL.md`, the four recipe files and `SOURCES.md` exist, and the PR shows
the outline of the `verify-<app>` skill the core would write for a small
CLI, without running it on a real project (kauri does that in 3.4).
