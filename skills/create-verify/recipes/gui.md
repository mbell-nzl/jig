Unproven until a real project uses this recipe.

# Desktop and mobile GUI recipe

Read when the user drives a native desktop or mobile interface.

## Find a real driver

Inspect the repo's existing integration harness and the tools available on
the target platform. Prefer accessibility APIs with stable control names,
the framework's app driver (for example, Flutter integration tests), or
computer use. Choose a route that runs the actual app and operates its
controls. A widget test or direct call into application state does not
establish that a user can complete the journey.

Name the driver invocation and required permissions, platform, device or
emulator. If those are unavailable, report the missing setup and keep the
skill draft until the real driver can be used.

## Identify the target

Launch a known build in a disposable profile or app data area on a named
device or desktop session. Record the app identifier, build, process or
session handle, and window or device ID. Require the expected initial
screen after initialization, with a bounded wait.

Doctor confirms those identities and the active app, access to its control
tree or current screen, and isolation from the person's session. If the
platform cannot provide disposable state or a separate session, ask the
person how to proceed before driving; resetting their app data is not
verification setup.

## Drive and retain proof

Use stable accessibility names or framework selectors. For computer use,
inspect a fresh screenshot before acting and recheck the screen after
each transition; any coordinates belong to that screen and device size.
Record gestures, keyboard input, dialogs and permission prompts needed by
the journey. Wait for observable control or screen states with timeouts.

Save screenshots or recordings with the action log, control-tree snapshots
where available, driver results and relevant app logs. Confirm stored
changes by reopening the feature or another read-only view. Record device
and platform constraints beside the journey so a desktop pass is not
reported as a mobile pass.

Cleanup closes only the launched app or session and removes its disposable
profile. Export artifacts first if they live on the device. Finish when
the run's resources are closed and its actions and final state can still
be reviewed; a run on one target leaves other targets unproven.
