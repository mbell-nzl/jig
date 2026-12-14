# GitHub Actions required jobs

Read when GitHub Actions jobs should become required before merging.
Resolve the repository, default branch and actual job names from the project.

First read protection and active rules:
`gh api repos/<owner>/<repo>/branches/<branch>/protection` and
`gh api --paginate repos/<owner>/<repo>/rules/branches/<branch>` (includes
organisation rules and their ruleset IDs). List repository and parent rulesets
with `gh api --paginate repos/<owner>/<repo>/rulesets`; read applicable details
at their source and check repository and branch scope.

If those reads return HTTP 403 saying to upgrade the plan or make the
repository public, give no settings command. In `docs/quality-bar.md`, mark
each blocking CI row as relying on the person's check of CI results before
merging; GitHub cannot require jobs on this plan. Give the person the options:
upgrade to a plan supporting protection or rulesets for private repositories,
or make the repository public. Leave GitHub enforcement unavailable until
the person enables one of those options. A confirmed "Branch not protected"
response permits the absent-protection path below. Other read errors leave
settings pending; they do not confirm that protection is absent.

When inspection confirms access to settings, preserve all other settings.
For existing branch-protection status checks, add job names with `POST` to
`repos/<owner>/<repo>/branches/<branch>/protection/required_status_checks/contexts`;
extend a ruleset only within this project's scope. If it covers other
repositories, use a repository-specific addition or leave the change pending.
If neither protection nor an applicable ruleset exists and the plan supports
them, agree settings with the person and give the command creating them.
Finish with the bar reflecting available enforcement and remaining steps assigned.
