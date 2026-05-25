# Browser Access Debugging

This note records the working browser-control path for this repo so future
sessions do not have to rediscover it. Confirmed working on macOS (Chrome)
and Windows ARM (Edge).

## Goal

Drive a Chromium browser via the DevTools Protocol from a Node script to
inspect and exercise local Flapi pages such as:

```text
http://localhost:5080/Example_Flapi/Layout/ClickHooks
```

The flapi server's port comes from the active config file (e.g.
`config/windows_fastapi.yaml` → port 5080). Adjust the URLs in your probe
to match whichever config you started the server with.

## What Did Not Work

### Browser plugin

The Browser plugin instructions require a Node REPL JavaScript tool, usually
named `mcp__node_repl__js` or similar. In past sessions, tool discovery did not
expose that execution tool, so the in-app Browser plugin could not be used.

Before giving up on it in a future session, run tool discovery for:

```text
node_repl js JavaScript execution browser-client mcp__node_repl__js
```

If a real Node REPL `js` execution tool appears, use the Browser plugin skill.
If not, use the Chrome/Edge DevTools Protocol fallback below.

### Computer Use controlling Chrome (macOS)

Computer Use against Chrome failed with `Apple event error -1743`. macOS TCC
logs showed the request coming indirectly through VS Code and being refused
because VS Code does not include an `NSAppleEventsUsageDescription` entry.
Resetting permissions with `tccutil reset AppleEvents com.microsoft.VSCode`
did not fix it. Do not spend another session looping on Computer Use unless
the macOS app/permission situation has changed.

## Working Path: Chrome / Edge DevTools Protocol

The DevTools Protocol is identical across Chromium browsers. On macOS use
Chrome; on Windows where Chrome isn't installed, Edge (Chromium-based) is a
drop-in replacement — same `--remote-debugging-port` flag, same protocol.

### Launch the browser with remote debugging enabled

**macOS (Chrome):**

```bash
open -na "Google Chrome" --args \
  --remote-debugging-port=9222 \
  --user-data-dir=/private/tmp/codex-chrome-profile \
  --no-first-run \
  --no-default-browser-check \
  about:blank
```

**Windows (Edge, via Git Bash):**

```bash
"/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" \
  --remote-debugging-port=9222 \
  --user-data-dir=/tmp/edge-debug-profile \
  --no-first-run \
  --no-default-browser-check \
  about:blank &
disown
```

The `&` plus `disown` keeps Edge running after the shell exits. Edge writes
`DevTools listening on ws://127.0.0.1:9222/...` to stderr when ready.

**Windows (Edge, via PowerShell):**

```powershell
Start-Process "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" `
  -ArgumentList @(
    "--remote-debugging-port=9222",
    "--user-data-dir=$env:TEMP\edge-debug-profile",
    "--no-first-run",
    "--no-default-browser-check",
    "about:blank"
  )
```

### Confirm the debugging port

```bash
curl --noproxy "*" -4 http://127.0.0.1:9222/json/version
```

Expected: JSON with a `webSocketDebuggerUrl` like
`ws://127.0.0.1:9222/devtools/browser/<uuid>`.

### Node prerequisites

Node 22+ provides a native `WebSocket` global — no `ws` package needed.

- **macOS:** `node --version` (install via `brew install node` if missing).
- **Windows ARM:** Node typically at `/c/Program Files/nodejs/node.exe`.
  Invoke it with the full path from Git Bash since it isn't on `PATH` by
  default in this repo's environment.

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

Save this as a temporary `.mjs` file, then run it with Node:

```bash
"/c/Program Files/nodejs/node.exe" probe.mjs     # Windows
node probe.mjs                                   # macOS
```

```javascript
const versionResponse = await fetch("http://127.0.0.1:9222/json/version");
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
  if (!msg.id || !pending.has(msg.id)) return;
  const { resolve, reject } = pending.get(msg.id);
  pending.delete(msg.id);
  if (msg.error) reject(new Error(`${msg.error.code}: ${msg.error.message}`));
  else resolve(msg.result ?? {});
});

function send(method, params = {}, sessionId = undefined) {
  const id = nextId++;
  const payload = { id, method, params };
  if (sessionId) payload.sessionId = sessionId;
  const promise = new Promise((resolve, reject) => {
    pending.set(id, { resolve, reject });
  });
  ws.send(JSON.stringify(payload));
  return promise;
}

const target = await send("Target.createTarget", { url: "about:blank" });
const attached = await send("Target.attachToTarget", {
  targetId: target.targetId,
  flatten: true,
});
const sessionId = attached.sessionId;

await send("Page.enable", {}, sessionId);
await send("Runtime.enable", {}, sessionId);
await send("Page.navigate", {
  url: "http://localhost:5080/Example_Flapi/Layout/ClickHooks",
}, sessionId);

// Wait for load + a small delay so JQX has time to construct the grid.
await new Promise(r => setTimeout(r, 2000));

const result = await send("Runtime.evaluate", {
  expression: "document.title",
  returnByValue: true,
}, sessionId);

console.log(result.result.value);
await send("Target.closeTarget", { targetId: target.targetId });
ws.close();
```

## Inspecting page state

The pattern that scales is: wrap an evaluation helper around
`Runtime.evaluate`, then pull whatever you want by-value:

```javascript
async function ev(expr, awaitPromise = false) {
    const r = await send("Runtime.evaluate", {
        expression: expr, returnByValue: true, awaitPromise,
    }, sessionId);
    if (r.exceptionDetails) return { __err: r.exceptionDetails.text };
    return r.result.value;
}

const state = await ev(`({
    url: location.href,
    hooks: window.FLAPI_GRID_HOOKS,
    iframes: [...document.querySelectorAll('iframe')]
        .map(f => ({name: f.name, src: f.src})),
})`);
```

**`awaitPromise: true`** is required if your `expression` returns a Promise
— otherwise you get the unresolved promise stub back (an empty `{}`). This
matters when simulating clicks where you want to wait on a `setTimeout`.

**Capturing console logs and uncaught exceptions** requires a CDP listener
on the WebSocket message stream:

```javascript
ws.addEventListener("message", (event) => {
    const msg = JSON.parse(event.data);
    if (msg.method === "Runtime.consoleAPICalled") {
        // log msg.params.type and msg.params.args
    }
    if (msg.method === "Runtime.exceptionThrown") {
        // log msg.params.exceptionDetails.text +
        //     exceptionDetails.exception.description
    }
    // ... your normal id/pending bookkeeping ...
});
```

You must call `Runtime.enable` on the session before either event fires.

## Simulating user input

### Synthetic jQuery event (fast, narrow)

Useful to verify your event handler logic in isolation, but **doesn't go
through the widget's own mouse handling**. If a widget normally constructs
`event.args` from internal state, a synthetic event has whatever args you
hand it. False positives are easy here — see the JQX warning below.

```javascript
const evt = jQuery.Event("cellclick");
evt.args = { row: 0, column: { datafield: "symbol" } };
jQuery("#gridClickHooksGrid").trigger(evt);
```

### Real mouse click (slower, accurate)

This is what you want for verifying the full widget click chain. Find a
cell's center coordinates from `getBoundingClientRect()`, then dispatch
mouse events via CDP:

```javascript
const xy = await ev(`(() => {
    for (const c of document.querySelectorAll("#gridClickHooksGrid .jqx-grid-cell")) {
        if (c.textContent.trim() === "AAPL") {
            const r = c.getBoundingClientRect();
            return {x: Math.round(r.left + r.width/2), y: Math.round(r.top + r.height/2)};
        }
    }
})()`);

await send("Input.dispatchMouseEvent", {
    type: "mousePressed", x: xy.x, y: xy.y, button: "left", clickCount: 1,
}, sessionId);
await send("Input.dispatchMouseEvent", {
    type: "mouseReleased", x: xy.x, y: xy.y, button: "left", clickCount: 1,
}, sessionId);
```

For a real double-click, dispatch press/release twice — second pair with
`clickCount: 2` — so the browser actually fires `dblclick`.

## JQX cellclick gotcha

JQX's `cellclick` / `celldoubleclick` event passes its arguments via
`event.args`. The shapes that matter:

| Property | What it actually is |
|---|---|
| `args.rowindex` | numeric row index (pass to `getrowdata`) |
| `args.row` | a JQX-internal row metadata object (keys like `setdata`, `bounddata`, `uniqueid`, `boundindex`) — **not the data and not a numeric index** |
| `args.datafield` | column field name as a string |
| `args.column.datafield` | same string, via the column descriptor |
| `args.value` | cell value (string) |

The actual row data dict is reached by calling
`$grid.jqxGrid("getrowdata", args.rowindex)`. Passing `args.row` straight
to `getrowdata` silently returns `undefined`. Bug fixed in
`ionbus_flapi/components/dataframe.py` `_CLICK_HOOK_JS_TEMPLATE`.

`JSON.stringify(args.row)` will throw a circular-reference error — the
metadata object loops back through `owner` and `parentrow`. If you're
sampling it for debug, pluck specific keys instead of serializing the whole
thing.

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

1. Start or confirm the local Flapi server is running on the expected port
   (5050 or 5080 depending on which config you launched with).
2. Launch isolated Chrome (macOS) or Edge (Windows) with
   `--remote-debugging-port=9222`.
3. Confirm `curl --noproxy "*" -4 http://127.0.0.1:9222/json/version`.
4. Use a Node CDP script (Node 22+ has native WebSocket; no `ws` package
   needed). On Codex, run outside the sandbox if needed.
5. Navigate to the localhost page through CDP, wait ~1.5–2 seconds after
   `Page.loadEventFired` so JQX has time to finish constructing widgets.
6. Inspect / click / re-inspect through `Runtime.evaluate` and
   `Input.dispatchMouseEvent`.
7. If source code changed, **kill and restart the server** before
   testing — the Python module imports are cached and a curl to
   `/shutdown/<port>` may not fully release the port. On Windows:
   `Get-NetTCPConnection -LocalPort 5080 -State Listen | % {Stop-Process -Id $_.OwningProcess -Force}`
   in PowerShell to free a stuck port.

## Cleanup

```bash
# Stop the flapi server cleanly (replace 5080 with your port)
curl -s "http://localhost:5080/Example_Flapi/shutdown/5080" -o /dev/null

# Edge / Chrome can be left running; remote-debugging mode is harmless
# while idle. Close the window manually when done.
```
