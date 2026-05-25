# Click-Somewhere Plan

A feature for `FrameComponent` (JQX Grid wrapper) that lets a click on a grid
cell open a templated URL in a named target — either a sibling iframe on the
same page or a new window.

The goal is to let a page show one grid plus several "detail" panels, where
clicking a row in the grid loads details about that row's symbol into one of
the panels, without spawning a fresh browser window each time.

---

## Design

### Click model

- **Row-level default.** A single `row_hook` fires on a click anywhere in the
  row.
- **Per-column overrides.** Specific columns may declare their own hook in
  `column_hooks`. When a click lands in those columns, the column hook wins
  and the row hook is suppressed for that click.
- **Single OR double click per hook.** Each individual hook declares one or
  the other. Different hooks in the same grid may use different click types;
  the framework handles the overlap correctly (see "Single + double click
  coexistence" below). Documentation should recommend one click type per
  page because mixing forces a ~250ms delay on single-click response.

### Overlap behavior (row vs column hooks)

Column hooks **shadow the row hook on a per-click-type basis**. They do
not blanket-suppress all row behavior on a column.

Worked example:

```python
row_hook = ClickHook(
    "/RowDetails?symbol={symbol}", target="frameA", on="single",
)
column_hooks = {
    "history": ClickHook(
        "/Plots/history?symbol={symbol}", target="frameB", on="double",
    ),
}
```

| Click target | Single click | Double click |
|---|---|---|
| `symbol` cell | row hook → frameA | nothing |
| `history` cell | row hook → frameA | column hook → frameB |

The column hook's `on="double"` does *not* suppress the row's `on="single"`
on the `history` column — they fire on different gestures. To silence the
row hook on a specific column, declare an explicit column hook with the
same `on` value.

### URL templating

- Templates use `{column_name}` placeholders, e.g.
  `"/Plots/price?symbol={symbol}&date={asof}"`.
- Substitution happens **client-side at click time**. The server emits one
  template per hook; the JS click handler retrieves the row data via JQX's
  row API (`grid.getrowdata(event.args.row)`) and fills the template then.
  Payload scales with hook count, not row count.
- Each substituted value is URL-encoded via JS `encodeURIComponent`
  (RFC-3986 query-value encoding), so `AT&T`, spaces, and non-ASCII
  serialize correctly. Placeholders are treated as query-value
  substitutions; for URL path segments, build the URL via a computed
  column rather than a template placeholder.
- Column names are checked at **render time** against the dataframe's
  columns. If any placeholder references a column that doesn't exist, the
  whole render fails with an error listing every missing name from every
  hook on that grid (one pass).

### Targets

- `target` is **required** on every hook. There is no default.
  - Rationale: defaulting to `_blank` would spawn a new browser window on
    every click — terrible UX in a grid you're scanning. Forcing the author
    to name a target makes them confront where output should land.
- Values use standard HTML `target` semantics:
  - `target="frameA"` → loads into the `<iframe name="frameA">` on the page.
    If no such iframe exists, the browser opens a new window named `frameA`
    and reuses that window for subsequent clicks with the same target. This
    is a feature, not a bug: it keeps repeat clicks from carpet-bombing the
    desktop.
  - `target="_blank"` → new window every click. Use sparingly.
  - `target="_self"` → replaces the current page. Almost never what you
    want from a grid.
- Typos in target names are not validated — `"frameAA"` and `"frameA"` are
  both legal, just differently-named. The browser will open whatever you
  asked for.

---

## API

```python
from dataclasses import dataclass
from typing import Literal

@dataclass
class ClickHook:
    template: str
    target: str                                  # required
    on: Literal["single", "double"] = "single"
```

```python
FrameComponent(
    df,
    ...,
    row_hook=ClickHook(
        "/Plots/price?symbol={symbol}",
        target="frameA",
    ),
    column_hooks={
        "news_link": ClickHook(
            "/News/article?symbol={symbol}",
            target="frameB",
            on="single",
        ),
        "history": ClickHook(
            "/Plots/history?symbol={symbol}",
            target="frameC",
            on="double",
        ),
    },
)
```

Both `row_hook` and `column_hooks` are optional. A `FrameComponent` with
neither parameter behaves exactly as today.

### New component: `IframeComponent`

Page authors need a way to place named iframes into the layout. A dedicated
component is cleaner than asking everyone to hand-write `<iframe>` markup
through `HtmlComponent`.

```python
IframeComponent(
    name="frameA",
    src="about:blank",     # initial content; defaults to blank
    width=None,            # CSS sizing; None = container default
    height=None,
    style=None,            # extra CSS
)
```

The `name` attribute must match the `target` value in the corresponding
`ClickHook`. No coordination beyond matching strings — the browser handles
the wiring.

---

## Implementation approach

### Rendering

All hooked cells route through JQX click handlers. There is no special
path for "renders as a real `<a>` tag": JQX's `cellsrenderer` may
sanitize cell HTML, and cell DOM nodes are recycled under virtual
scrolling, so neither cell HTML nor DOM `data-*` attributes are reliable
carriers of URL state.

The server emits one config block per grid into a single namespaced
global (no per-grid pollution of `window`):

```js
window.FLAPI_GRID_HOOKS = window.FLAPI_GRID_HOOKS || {};
window.FLAPI_GRID_HOOKS["$gridId"] = {
    row: {template: "/Plots/price?symbol={symbol}",
          target: "frameA", on: "single"},
    columns: {
        history: {template: "/Plots/history?symbol={symbol}",
                  target: "frameB", on: "double"},
    },
};
```

Payload is small — one entry per hook, not per row.

### JS click handlers

One `cellclick` and one `celldoubleclick` handler per grid, registered
only if at least one hook of that click type exists. Each handler:

1. Resolves the active hook for the clicked column (column override if
   its `on` matches this click type, otherwise the row hook if its `on`
   matches).
2. Reads row data via `grid.getrowdata(event.args.row)`.
3. Fills the template, URL-encoding each value with `encodeURIComponent`.
4. Calls `window.open(filledUrl, target)`.

```js
// Each grid gets its own closure so pendingClick is per-grid, not global.
(function setupHandlers(gridId, grid) {
    const HOOKS = window.FLAPI_GRID_HOOKS[gridId];
    let pendingClick = null;
    const DOUBLE_CLICK_DELAY_MS = 250;

    function resolveHook(event, clickType) {
        const col = event.args.column.datafield;
        const colHook = HOOKS.columns?.[col];
        if (colHook?.on === clickType) return colHook;
        if (HOOKS.row?.on === clickType) return HOOKS.row;
        return null;
    }

    function fillAndOpen(hook, rowData) {
        const url = hook.template.replace(
            /\{(\w+)\}/g,
            (_, name) => encodeURIComponent(rowData[name]),
        );
        window.open(url, hook.target);
    }

    function onSingleClick(event) {
        // Reset on every click: the timer measures from the LAST click,
        // not the first. Intentional — dblclick fires immediately after
        // the second click, so this gives it room to land.
        if (pendingClick) clearTimeout(pendingClick);
        const hook = resolveHook(event, "single");
        if (!hook) return;
        const rowData = grid.getrowdata(event.args.row);
        if (resolveHook(event, "double")) {
            pendingClick = setTimeout(() => {
                fillAndOpen(hook, rowData);
                pendingClick = null;
            }, DOUBLE_CLICK_DELAY_MS);
        } else {
            fillAndOpen(hook, rowData);   // no delay
        }
    }

    function onDoubleClick(event) {
        if (pendingClick) { clearTimeout(pendingClick); pendingClick = null; }
        const hook = resolveHook(event, "double");
        if (hook) fillAndOpen(hook, grid.getrowdata(event.args.row));
    }
})(gridId, grid);
```

`window.open(url, target_name)` matches HTML `<a target=...>` semantics:
the URL loads into the named iframe if one exists, otherwise into a new
window with that name (reused on subsequent clicks).

**Popup-blocker note.** When the single-click handler defers via
`setTimeout`, `window.open` runs outside the user-gesture context. For
named iframe targets this is usually fine. For `target="_blank"` browsers
may block the new window — don't mix single + double clicks on `_blank`
targets, and don't introduce async work between the click and
`window.open` in any path. Safari's exact behavior on deferred named-frame
opens needs to be verified (see Open questions).

### Validation

At render time, before emitting any HTML:

1. Collect all placeholder names from every hook (`row_hook` + every
   `column_hooks` value).
2. Compute `placeholders - set(df.columns)`.
3. If non-empty, raise with all missing names listed at once.

---

## Documentation

The user-facing docs must cover:

1. **One click type per page.** The framework handles single + double click
   mixing correctly (single-click action defers ~250ms to give a
   double-click a chance to land), but the delay feels sluggish. Pages
   that pick one click type for every grid on the page incur zero delay.
   Pages mixing single-click and double-click grids will feel laggy.
2. **Targets are required.** Use a named iframe target when you have one,
   `_blank` only when a new window is genuinely the goal. Don't combine
   `_blank` with both single- and double-click hooks on the same cell —
   the deferred `window.open` may hit a popup blocker.
3. **Page-level instructions** explaining what is clickable, since we are
   not styling clickable cells specially. (Cursor:pointer / underline /
   native-anchor rendering were considered for discoverability; decided
   to leave that to per-page docs.)
4. **Template syntax** — `{column_name}` references existing dataframe
   columns; missing columns are a hard error at render time. Values are
   URL-encoded in JS via `encodeURIComponent`. For URL path segments,
   build the URL via a computed column rather than a placeholder.
5. **Overlap behavior** — column hooks shadow row hooks per click type,
   not blanket. See the worked example in the design section.

---

## Demo page

The demo exists to show off the layout payoff: clicks landing in fixed
iframes feels far more polished than clicks spawning windows.

Two reference layouts, both built from existing `Container` and
`ColumnsContainer` primitives:

**Four-pane:**

```
+--------+--------+
| Grid   | frameA |
+--------+--------+
| frameB | frameC |
+--------+--------+
```

**Big-grid-on-top:**

```
+-----------------+
| Grid            |
+--------+--------+
| frameA | frameB |
+--------+--------+
```

A symbol grid in the top-left/top slot, three or two `IframeComponent`
instances in the rest. Hooks point the grid at each iframe by name.

---

## Out of scope

- Click hooks on header cells.
- Multi-frame fan-out (one click loading multiple iframes at once).
- Authoring tools for the layout — page authors compose `Container` /
  `ColumnsContainer` / `IframeComponent` themselves.
- Discoverability styling (cursor change, link underline, etc.). Page-level
  documentation covers this.
- Validation of `target` strings.

---

## Resolved decisions

- `target` is a plain `str` — most values will be user-defined iframe
  names, so an enum would mostly get in the way.
- `ClickHook` lives in `ionbus_flapi/components/dataframe.py` next to
  `FrameComponent`, re-exported from `ionbus_flapi/components/__init__.py`.
- `IframeComponent` lives in `ionbus_flapi/components/layout.py` next to
  `Container` and `ColumnsContainer`.
- Template substitution happens **client-side at click time** using JQX's
  row data API. The server emits one config block per grid (templates +
  targets), not a per-row URL lookup table. Payload scales with hook
  count, not row count.
- URL encoding uses JS `encodeURIComponent` (query-value safe).
  Path-segment placeholders are out of scope; users wanting them build
  URLs via a computed column.
- The `_blank` + mixed click types popup-blocker case is documented, not
  validated. Same for mixing click types across grids on the same page.
- `pendingClick` state is scoped per-grid via the handler closure, not a
  module-level global.

## Open questions

- **JQX `event.args.row` stability** — confirm it returns a row id that
  `grid.getrowdata()` resolves consistently under sorted/filtered views.
  Worth a small spike before implementation.
- **Safari deferred `window.open` to named iframes** — claim is that named
  iframe targets are safe even outside a user gesture (no new window
  needed). Safari has historically been aggressive about popup blocking;
  this needs a real test in the spike. If Safari blocks it, fallback would
  be `iframe.contentWindow.location = url`, which is a sizable change.
- **250ms disambiguation delay configurability** — leaning no. Anyone
  hitting the latency is violating the "one click type per page" rule.
