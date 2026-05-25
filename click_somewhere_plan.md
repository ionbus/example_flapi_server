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
- **Single OR double click per hook, not both.** Mixing single and double on
  the same cell forces the browser to wait ~250ms after every single click to
  confirm it isn't actually a double — which feels laggy. Pages should pick
  one and document the choice. This is a documentation rule, not enforced in
  code (different hooks in the same grid can use different click types).

### URL templating

- Templates use `{column_name}` placeholders, e.g.
  `"/Plots/price?symbol={symbol}&date={asof}"`.
- Substitution happens **server-side at render time**, once per row. The
  rendered HTML contains literal filled URLs — JS does not do string
  substitution at click time.
- Column names are matched against the dataframe's columns. If any
  placeholder references a column that doesn't exist, the whole render fails
  with an error listing every missing name from every hook on that grid (one
  pass, so all mistakes surface together rather than one per attempt).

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

For each hook, decide the cell's rendered form:

| Hook level | Click type | Cell rendering |
|---|---|---|
| Column   | single | `<a href="{filled_url}" target="{target}">{value}</a>` |
| Column   | double | Plain cell, JS double-click handler reads `data-url`/`data-target` attrs on the cell |
| Row      | single | Plain cells, one row-level JS click handler reads `data-url`/`data-target` from the row |
| Row      | double | Plain cells, one row-level JS double-click handler reads attrs from the row |

The native-`<a>` path is preferred whenever it works because the browser
provides middle-click, Ctrl-click, and right-click "open in new tab" for
free. JS handlers lose those behaviors.

### JS

One JQX `cellclick` and one `celldoubleclick` handler per grid, registered
only if at least one row/column hook exists for that click type. Handlers do
nothing more than:

```js
function on_click(event) {
    const row = event.args.row;
    const col = event.args.column.datafield;
    const url = lookup_url(row, col);     // from data-* attrs
    const target = lookup_target(row, col);
    if (url) window.open(url, target);
}
```

`window.open(url, target_name)` is the JS equivalent of clicking an `<a>`
with the same `href` and `target`, so iframe / new-window / reuse semantics
are identical.

### Validation

At render time, before emitting any HTML:

1. Collect all placeholder names from every hook (`row_hook` + every
   `column_hooks` value).
2. Compute `placeholders - set(df.columns)`.
3. If non-empty, raise with all missing names listed at once.

---

## Documentation

The user-facing docs must cover:

1. **Pick single or double, not both** on cells with overlapping hooks.
   Document the ~250ms double-click ambiguity.
2. **Targets are required.** Use a named iframe target when you have one,
   `_blank` only when a new window is genuinely the goal.
3. **Page-level instructions** explaining what is clickable, since we are
   not styling clickable cells specially. (We considered cursor:pointer /
   underline / native-anchor rendering for discoverability; decided to
   leave it to per-page docs.)
4. **Template syntax** — `{column_name}` references existing dataframe
   columns; missing columns are a hard error at render time.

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

## Open questions

- Should `target` be a `str` or a small enum-with-string-fallback so common
  values (`_blank`, `_self`, `_parent`, `_top`) get autocompletion? Probably
  just `str` to keep it simple, since most targets will be user-defined
  iframe names anyway.
- Where does the `ClickHook` dataclass live? Likely
  `ionbus_flapi/components/dataframe.py` next to `FrameComponent`, exported
  from `ionbus_flapi.components.__init__`.
- Does `IframeComponent` belong in `ionbus_flapi/components/layout.py` (with
  `Container` / `ColumnsContainer`) or `ionbus_flapi/components/base.py`
  (with `Html` / `Plotly` / `Image`)? Probably `layout.py`.
