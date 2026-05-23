# Browser Access Debugging

This note records the working browser-control path for this repo so future
Codex sessions do not have to rediscover it.

## Goal

Use Chrome to inspect and test local Flapi pages such as:

```bash
http://localhost:5050/Example_Flapi/Forms/Javascript_Form
```

## What Did Not Work

### Browser plugin

The Browser plugin instructions require a Node REPL JavaScript tool, usually
named `mcp__node_repl__js` or similar. In this session, tool discovery did not
expose that execution tool, so the in-app Browser plugin could not be used.

Before giving up on it in a future session, run tool discovery for:

```text
node_repl js JavaScript execution browser-client mcp__node_repl__js
```

If a real Node REPL `js` execution tool appears, use the Browser plugin skill.
If not, use the Chrome DevTools Protocol fallback below.

### Computer Use controlling Chrome

Computer Use against Chrome failed with:

```text
Apple event error -1743
```

macOS TCC logs showed the request coming indirectly through VS Code and being
refused because VS Code does not include an `NSAppleEventsUsageDescription`
entry. Resetting permissions with:

```bash
tccutil reset AppleEvents com.microsoft.VSCode
```

did not fix it. Do not spend another session looping on Computer Use unless the
macOS app/permission situation has changed.

## Working Path: Chrome DevTools Protocol

Launch a separate Chrome profile with remote debugging enabled:

```bash
open -na "Google Chrome" --args \
  --remote-debugging-port=9222 \
  --user-data-dir=/private/tmp/codex-chrome-profile \
  --no-first-run \
  --no-default-browser-check \
  about:blank
```

Check that Chrome is listening:

```bash
curl --noproxy "*" -4 http://127.0.0.1:9222/json/version
```

Expected result: JSON containing a `webSocketDebuggerUrl`, for example:

```json
{
  "Browser": "Chrome/...",
  "Protocol-Version": "1.3",
  "webSocketDebuggerUrl": "ws://127.0.0.1:9222/devtools/browser/..."
}
```

## Codex Sandbox Note

Connecting to `127.0.0.1:9222` from Node inside the default Codex sandbox can
fail with an `EPERM` connection error. The workaround is to run the CDP Node
script outside the sandbox with an approval request.

Use this execution pattern from Codex:

```text
sandbox_permissions="require_escalated"
justification="Do you want to allow the local Node script to connect to Chrome's localhost debugging port?"
prefix_rule=["node"]
```

After the `node` prefix is approved, future CDP checks can reuse it.

## Minimal CDP Probe

Save this as a temporary `.mjs` file, then run it with Node outside the sandbox:

```javascript
const versionResponse = await fetch(
  "http://127.0.0.1:9222/json/version",
);
const version = await versionResponse.json();

const ws = new WebSocket(version.webSocketDebuggerUrl);
await new Promise((resolve, reject) => {
  ws.addEventListener("open", resolve, { once: true });
  ws.addEventListener("error", reject, { once: true });
});

let nextId = 1;
const pending = new Map();

ws.addEventListener("message", (event) => {
  const msg = JSON.parse(event.data);
  if (!msg.id || !pending.has(msg.id)) {
    return;
  }
  const { resolve, reject } = pending.get(msg.id);
  pending.delete(msg.id);
  if (msg.error) {
    reject(new Error(`${msg.error.code}: ${msg.error.message}`));
  } else {
    resolve(msg.result ?? {});
  }
});

function send(method, params = {}, sessionId = undefined) {
  const id = nextId++;
  const payload = { id, method, params };
  if (sessionId) {
    payload.sessionId = sessionId;
  }
  const promise = new Promise((resolve, reject) => {
    pending.set(id, { resolve, reject });
  });
  ws.send(JSON.stringify(payload));
  return promise;
}

const target = await send("Target.createTarget", {
  url: "about:blank",
});
const attached = await send("Target.attachToTarget", {
  targetId: target.targetId,
  flatten: true,
});
const sessionId = attached.sessionId;

await send("Page.enable", {}, sessionId);
await send("Runtime.enable", {}, sessionId);
await send("Page.navigate", {
  url: "http://localhost:5050/Example_Flapi/Forms/Javascript_Form",
}, sessionId);

const result = await send("Runtime.evaluate", {
  expression: "document.title",
  returnByValue: true,
}, sessionId);

console.log(result.result.value);
await send("Target.closeTarget", { targetId: target.targetId });
ws.close();
```

## Verified Form Layout Check

For the JavaScript form layout bug, the useful browser-side assertions were:

```javascript
(() => {
  const form = document.querySelector('form[id^="FormComponent_"]');
  const table = form?.querySelector("table");
  const response = document.querySelector("#response");
  return {
    formContainsTable: Boolean(form && table && form.contains(table)),
    formContainsResponse: Boolean(form && response && form.contains(response)),
    responseInsideTable: Boolean(table && response && table.contains(response)),
    tableWidth: table?.getBoundingClientRect().width,
    freeTextX: document.querySelector("#freeText")
      ?.getBoundingClientRect().x,
    submitButtonX: document.querySelector("#submitButton")
      ?.getBoundingClientRect().x,
  };
})()
```

After the fix and server restart, the important result was:

```json
{
  "formContainsTable": true,
  "formContainsResponse": true,
  "responseInsideTable": false
}
```

The table width and input/button x-positions should stay the same before and
after submit.

## Quick Checklist

1. Start or confirm the local Flapi server is running.
2. Launch isolated Chrome with `--remote-debugging-port=9222`.
3. Confirm `curl --noproxy "*" -4 http://127.0.0.1:9222/json/version`.
4. Use a Node CDP script, run outside the Codex sandbox if needed.
5. Navigate to the localhost page through CDP.
6. Fill fields, click submit, and evaluate DOM/layout state through CDP.
7. If source code changed, restart the debugger/server before testing live HTML.
