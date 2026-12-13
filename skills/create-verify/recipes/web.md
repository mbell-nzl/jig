# Browser recipe

Read when the app has a web interface. Also read [service.md](service.md)
when starting its backend or dev server. Follow the core's
[Evidence rules](../SKILL.md#2-write-the-app-skill).

## Choose the browser route

Reuse the project's browser harness, such as Playwright or Cypress, or the
harness's browser tool. Record the available browser, driver invocation and
required setup. If none is available, report that prerequisite before
claiming the skill can drive the app.

Launch at the recorded local URL in a fresh browser context or disposable
profile with the journey's seed data and authentication setup. Doctor
checks the intended URL, app build, usable initial page and expected
authentication state, including anonymous access where applicable. Keep
browser state separate between runs so cached credentials or storage
cannot supply missing setup.

## Inspect, act, assert

On a dynamic page, wait for an app-specific visible ready state before
inspecting the rendered DOM or accessibility tree. Use that inspection to
discover real handles, then perform the actions. Prefer accessible roles
and names, then the project's stable test IDs. Record discovered selectors
in the feature journey. A network-idle wait alone cannot establish that
the app is usable; polling or streaming pages may never become idle.

Use the driver's condition waits for visible results, enabled controls,
navigation or completed requests, with bounded timeouts. A fixed delay
does not prove completion. Drive through visible controls for a UI journey;
an API call can prepare data or confirm a side effect, but cannot replace
the UI action being proved. Reopen or reload saved data when persistence
matters.

## Capture and close

Capture the action sequence, relevant rendered state, screenshots showing
the app and result, and console or request failures. Enable logs before
the actions that might fail. Store a trace or recording when the chosen
driver supports it, without making it a prerequisite for all browsers.

Close this run's pages, context and browser connection; stop any servers it
launched using their recorded handles. Export evidence before deleting a
profile that contains it. Finish with the browser session gone and the
action, result and relevant side effects still inspectable.
