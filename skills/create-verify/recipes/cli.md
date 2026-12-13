# CLI and TUI recipe

Read when the app is driven through a terminal. Use these details to write
the app skill and feature journeys. Follow the core's
[Evidence rules](../SKILL.md#2-write-the-app-skill).

## Prepare and identify

Launch builds the binary or prepares the project's interpreter environment
once. Record the resulting executable's path and build identity. A short
command needs no persistent server: each drive starts in its own PTY or
tmux session. Prefer a terminal harness the repo already uses; name its
required tools and the exact invocation.

Give each run a scratch working directory and explicit config and data
paths. Pass only the environment needed by the app, rather than inheriting
the person's default profile. Keep that run's data across commands in one
journey when persistence is what the journey proves. For a TUI, record the
terminal size and initial prompt or screen that means it accepts input.

Doctor identifies the prepared executable and confirms the session's working
directory, config and data paths. A noninteractive app may use a read-only
version or status command; a TUI also needs the expected starting screen.

## Drive and observe

Pair exact command arguments or keystrokes with the expected output, prompt
or screen. Wait for those states with a timeout, rather than a fixed sleep.
Include cancellation or invalid input where the feature needs it. Check
written data by reopening it through a user command or another read-only
view; a success message alone cannot prove persistence.

Capture arguments, input, terminal output and exit status, including on
timeout or failure. If a PTY merges stdout and stderr, label the transcript
as merged. For TUIs, retain screen captures at meaningful transitions and
the keys that produced them. Ensure a logging pipeline reports the app's
exit code, rather than the logger's.

Cleanup closes the recorded sessions and their children. Flush transcripts
and copy any needed output files into the evidence location before removing
the run's scratch directory. Finish when no session from the run remains
and its transcript and final observable result can still be inspected.
