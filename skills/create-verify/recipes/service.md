# HTTP service recipe

Read when a user drives an HTTP API, or when another surface needs a local
service. Use these details in Launch, Doctor and API feature journeys.

## Start an isolated instance

Use the project's startup command, with a run-specific data directory,
database or namespace, and explicit bind address and port. Prefer loopback
for local verification. Record the actual address, process handles, build
and data locations for the service and any dependencies started for it.
If a port is occupied, choose another supported port or report the conflict;
an unrelated listener is not the verification instance. If the app cannot
isolate its state, stop for a plan from the person before driving shared
data.

Start from empty data with the real migrations and supported seed route.
Write a bounded readiness check that exercises a usable app state after
initialization. A listening socket or database health response can precede
migrations or seed completion. On timeout, preserve startup logs and report
which readiness condition failed.

Doctor confirms the listener belongs to the launched instance, the expected
build and data location, and valid access to a read-only app route.

## Request and confirm

Prefer the existing client or harness; otherwise use HTTP requests with
repo-grounded routes, methods, payloads and auth. Record request details
without credentials, response status, headers and body, and client exit
status. Handle an unexpected HTTP error as a failed step even if the client
process exits successfully.

For a mutation, follow with a read through the public API or another
read-only view of the stored result. Poll asynchronous work for its named
completed state with a deadline. Seed scaffolding can prepare a journey;
the journey itself uses the same routes a user uses.

Before teardown, retain relevant service logs and responses outside the
data directory. Cleanup stops only the recorded processes and dependencies
and removes only this run's disposable state. Finish with its listeners
closed and the request, response and resulting state still available.
