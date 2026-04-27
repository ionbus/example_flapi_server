# FLAPI Rewrite Plan

This document outlines the plan to rewrite `example-wallrus` as `example_flapi_server`,
with the following goals:

- Replace `core_utils` with `ionbus_utils`
- Rename `wallrus` to `ionbus_flapi`
- Keep the same functionality
- Cleanup code: fewer files, cleaner layout

---

## 0. Development Environment

### Conda Environment

```bash
# Environment name: flapi_39_pd15
conda activate flapi_39_pd15

# Run Python commands with:
/c/ProgramData/anaconda3/Scripts/conda.exe run --no-capture-output -n flapi_39_pd15 python <script>

# Run tests with:
/c/ProgramData/anaconda3/Scripts/conda.exe run --no-capture-output -n flapi_39_pd15 pytest ionbus_flapi/tests/ -v
```

### Test Directory Structure

```
ionbus_flapi/tests/
├── __init__.py
├── conftest.py              # Pytest fixtures
├── test_config.py           # Tests for ionbus_flapi/config.py
├── test_request.py          # Tests for ionbus_flapi/request.py
├── test_response.py         # Tests for ionbus_flapi/response.py
├── test_routing.py          # Tests for ionbus_flapi/routing.py
├── test_app.py              # Tests for ionbus_flapi/app.py
├── test_page.py             # Tests for ionbus_flapi/page.py
└── test_components/         # Tests for components
    ├── __init__.py
    └── test_*.py            # Component tests
```

---

## 1. Current State Analysis

### example-wallrus Structure

<!-- cSpell: ignore wallject -->

```
example-wallrus/
├── app.py                      # Main entry point
├── naked_app.py                # Standalone FastAPI example
├── pyproject.toml              # Project config
├── fastapi_windows.yaml        # Windows config
├── fastapi_linux.yaml          # Linux config
├── wallrus/                    # Core framework (24 files in 5 subdirs)
│   ├── __init__.py
│   ├── core.py
│   ├── html_utils.py
│   ├── setup.py
│   ├── general/                # 4 files
│   │   ├── config.py
│   │   ├── enums.py
│   │   ├── errors.py
│   │   └── utils.py
│   ├── components/             # 11 files
│   │   ├── banner.py
│   │   ├── base_layout.py
│   │   ├── base_wallject.py
│   │   ├── build_page_args.py
│   │   ├── dataframe_wallject.py
│   │   ├── form_wallject.py
│   │   ├── js_wallject.py
│   │   ├── markdown_wallject.py
│   │   ├── pages.py
│   │   ├── wallject_container.py
│   │   └── wallrus_page.py
│   ├── routes/                 # 3 files
│   │   ├── core_routes.py
│   │   ├── routing.py
│   │   └── url.py
│   ├── responses/              # 2 files
│   │   ├── base_responses.py
│   │   └── endpoints.py
│   └── requests/               # 1 file
│       └── http_request.py
├── APIs/endpoints.py           # Endpoint modules (7 dirs)
├── Dash/endpoints.py
├── Data_Management/endpoints.py
├── Forms/endpoints.py
├── Grids/endpoints.py
├── Layout/endpoints.py
├── Plots/endpoints.py
├── core_utils/                 # Utility submodule (to be replaced)
├── static/
├── assets/
├── sampleData/
└── data/
```

### ionbus_utils Provides

| Module | Replaces core_utils... |
|--------|----------------------|
| `base_utils` | `base_utils.py` |
| `cache_utils` | `cache_utils.py` |
| `crypto_utils` | `crypto_utils/` |
| `date_utils` | `date_utils.py` |
| `enumerate` | N/A (new) |
| `exceptions` | (part of logging) |
| `file_utils` | (file operations) |
| `general` | (JSON, string utils) |
| `general_classes` | (DictClass, etc.) |
| `git_utils` | `git_utils/` |
| `group_utils` | (user/group utils) |
| `logging_utils` | `logging_utils.py` |
| `pandas_utils` | `pandas_utils.py` |
| `regex_utils` | `regex_utils.py` |
| `subprocess_utils` | `subprocess_utils.py` |
| `time_utils` | `time_utils.py` |
| `yaml_utils` | N/A (new - PDYaml for config) |

**Note:** `ionbus_utils` is available as a pip module. `ionbus_flapi` will be
published as a pip module once it is in good working order.

---

## 2. Actual Structure

### Layout (as implemented)

```
example_flapi_server/
├── app.py                      # Main entry point
├── config/                     # YAML configurations
│   ├── windows_fastapi.yaml    # FastAPI backend (port 5080)
│   ├── windows_flask.yaml      # Flask backend (port 5081)
│   ├── linux_fastapi.yaml      # FastAPI backend (port 5080)
│   └── linux_flask.yaml        # Flask backend (port 5081)
├── ionbus_flapi/                      # Core framework (consolidated)
│   ├── __init__.py             # Public API exports
│   ├── app.py                  # App initialization, serve()
│   ├── config.py               # Configuration management
│   ├── routing.py              # Route registration
│   ├── request.py              # HTTP request context
│   ├── response.py             # Response wrappers
│   ├── errors.py               # Error classes
│   ├── page.py                 # FlapiPage class
│   ├── setup_project.py        # Project scaffolding utility
│   ├── tests/                  # Test suite (102 tests)
│   └── components/             # UI components (consolidated)
│       ├── __init__.py
│       ├── base.py             # BaseComponent, Html, Plotly, Image, Dash
│       ├── form.py             # FormComponent, FormElement
│       ├── dataframe.py        # FrameComponent (tables/grids)
│       ├── text.py             # MarkdownComponent
│       └── layout.py           # Container, ColumnsContainer
├── APIs/                       # API endpoints (kept original structure)
│   └── endpoints.py
├── Forms/                      # Form endpoints (kept original structure)
│   └── endpoints.py
├── Grids/                      # Grid endpoints (kept original structure)
│   └── endpoints.py
├── Layout/                     # Layout endpoints (kept original structure)
│   └── endpoints.py
├── Plots/                      # Plot endpoints (kept original structure)
│   └── endpoints.py
├── Dash/                       # Dash endpoints (interactive charts)
│   └── endpoints.py
├── ionbus_utils/               # Utility submodule
├── static/
├── sampleData/
└── data/
```

*Note: Original plan proposed consolidating endpoints into `endpoints/` directory.
Decided to keep existing directory structure (APIs/, Forms/, etc.) for familiarity.*

### File Consolidation Summary

| Original (wallrus) | New (ionbus_flapi) | Reason |
|--------------------|-------------|--------|
| `general/config.py` | `ionbus_flapi/config.py` | Move to root of ionbus_flapi |
| `general/enums.py` | `ionbus_flapi/config.py` | Merge with config |
| `general/errors.py` | `ionbus_flapi/response.py` | Merge with responses |
| `general/utils.py` | `ionbus_flapi/utils.py` | Keep if needed, else remove |
| `routes/routing.py` | `ionbus_flapi/routing.py` | Flatten |
| `routes/core_routes.py` | `ionbus_flapi/routing.py` | Merge |
| `routes/url.py` | `ionbus_flapi/routing.py` | Merge |
| `requests/http_request.py` | `ionbus_flapi/request.py` | Flatten |
| `responses/base_responses.py` | `ionbus_flapi/response.py` | Flatten |
| `responses/endpoints.py` | `ionbus_flapi/response.py` | Merge |
| `components/*.py` (11 files) | `ionbus_flapi/components/*.py` (7 files) | Consolidate |

---

## 3. Renaming Conventions

| Original | New |
|----------|-----|
| `Wallrus` | `Flapi` |
| `wallrus` | `ionbus_flapi` |
| `WallrusApp` | `FlapiApp` |
| `WallrusPage` | `FlapiPage` |
| `WallrusEnum` | `FlapiEnum` |
| `Wallject` | `Component` |
| `BaseWallject` | `BaseComponent` |
| `FormWallject` | `FormComponent` |
| `FrameWallject` | `FrameComponent` |
| `DashWallject` | `DashComponent` |
| `*Wallject` | `*Component` |
| `WallrusContainer` | `Container` |
| `Example_Wallrus` (proxy) | `Example_Flapi` |

---

## 4. Implementation Phases

### Phase 1: Core Framework (`ionbus_flapi/`) ✅

**Tasks:**
1. ✅ Create `ionbus_flapi/__init__.py` with public API exports
2. ✅ Create `ionbus_flapi/app.py` from `wallrus/core.py`
   - Rename `WallrusApp` → `FlapiApp`
   - Update imports to use `ionbus_utils`
3. ✅ Create `ionbus_flapi/config.py` consolidating:
   - `wallrus/general/config.py`
   - `wallrus/general/enums.py`
4. ✅ Create `ionbus_flapi/routing.py` consolidating:
   - `wallrus/routes/routing.py`
   - `wallrus/routes/core_routes.py`
   - `wallrus/routes/url.py`
5. ✅ Create `ionbus_flapi/request.py` from `wallrus/requests/http_request.py`
6. ✅ Create `ionbus_flapi/response.py` consolidating:
   - `wallrus/responses/base_responses.py`
   - `wallrus/responses/endpoints.py`
   - `wallrus/general/errors.py`
7. ✅ Create `ionbus_flapi/page.py` from `wallrus/components/wallrus_page.py`

### Phase 2: Components (`ionbus_flapi/components/`) ✅

**Tasks:**
1. ✅ Create `components/__init__.py` with exports
2. ✅ Create `components/base.py` consolidating:
   - `base_wallject.py` (BaseComponent, HtmlComponent)
   - Plotly components (PlotlyComponent, ImageComponent)
   - Dash components (DashComponent)
3. ✅ Create `components/form.py` from `form_wallject.py`
4. ✅ Create `components/dataframe.py` from `dataframe_wallject.py`
5. ✅ Create `components/text.py` from `markdown_wallject.py`
6. ✅ Create `components/layout.py` consolidating:
   - `wallject_container.py`
   - `base_layout.py`
   - `banner.py`

*Note: Original plan proposed separate `chart.py` and `interactive.py` files.
Instead, Plotly/Image/Dash components were consolidated into `base.py` for
simplicity.*

### Phase 3: Endpoints

**Original Plan:** Consolidate into single `endpoints/` directory.

**Actual Implementation:** Kept existing directory structure (APIs/, Forms/,
Grids/, Layout/, Plots/) and updated imports to use ionbus_flapi. This preserves
familiarity for existing users while achieving the core goal of using the
new framework.

**Tasks Completed:**
1. ✅ Updated `APIs/endpoints.py` to use ionbus_flapi imports
2. ✅ Updated `Forms/endpoints.py` to use ionbus_flapi imports
3. ✅ Updated `Grids/endpoints.py` to use ionbus_flapi imports
4. ✅ Updated `Plots/endpoints.py` to use ionbus_flapi imports
5. ✅ Updated `Layout/endpoints.py` to use ionbus_flapi imports

### Phase 4: Configuration & Entry Point

**Tasks:**
1. ✅ Create `config/windows.yaml` and `config/linux.yaml`
2. ✅ Update `app.py` for new structure
3. ✅ Create `pyproject.toml` with dependencies
4. ✅ Update static files if needed

### Phase 5: Testing & Documentation

**Tasks:**
1. ✅ Create basic tests for core functionality (102 tests passing)
2. ⏳ Update README with new structure
3. ✅ Test all endpoints work correctly

---

## 5. Import Mapping

### core_utils → ionbus_utils

```python
# Before
from core_utils.logging_utils import logger
from core_utils.cache_utils import InMemoryCache
from core_utils.date_utils import yyyymmdd_to_date

# After
from ionbus_utils.logging_utils import logger
from ionbus_utils.cache_utils import InMemoryCache
from ionbus_utils.date_utils import yyyymmdd_to_date
```

### wallrus → ionbus_flapi

```python
# Before
from wallrus import (
    WallrusPage,
    FormWallject,
    FrameWallject,
    register_endpoint,
    get_request_context,
)

# After
from ionbus_flapi import (
    FlapiPage,
    FormComponent,
    FrameComponent,
    register_endpoint,
    get_request_context,
)
```

---

## 6. Configuration Changes

### YAML Config Updates

```yaml
# Before (fastapi_windows.yaml)
app_type: fastapi
port: 5080
proxy_prefix: Example_Wallrus

# After (config/windows.yaml)
app_type: fastapi
port: 5080
proxy_prefix: Example_Flapi
```

---

## 7. Files to Delete/Not Migrate

The following files from example-wallrus will not be migrated:

- `wallrus/setup.py` - Use pyproject.toml instead
- `wallrus/components/build_page_args.py` - Merge into page.py
- `wallrus/components/pages.py` - Merge into response.py
- `wallrus/components/js_wallject.py` - Merge into form.py
- `naked_app.py` - Optional, create if needed
- `run_example_wallrus_fastapi.sh` - Create new if needed

---

## 8. Success Criteria

- [x] All existing endpoint functionality works
- [x] Cleaner import structure: `from ionbus_flapi import *`
- [x] No dependency on `core_utils` (use `ionbus_utils`)
- [x] All names consistently use `Flapi` prefix (FlapiPage, FlapiApp, etc.)
- [x] Tests pass (102 passing)
- [x] pyproject.toml created with dependencies
- [x] Reduced file count in ionbus_flapi/ (~40% fewer files than wallrus/)
- [ ] Linting passes (ruff, black) - *Not yet verified*

---

## 9. File Count Summary

| Category | Original (wallrus) | New (ionbus_flapi) |
|----------|-------------------|-------------|
| Core framework | 24 files | 14 files |
| Endpoints | 7 directories | 5 directories (kept) |
| Config | 2 files | 2 files |
| Tests | 0 files | 8 files |
| Total Python | ~40 files | ~30 files |

*Note: Original plan proposed consolidating endpoints into single `endpoints/`
directory. Decided to keep existing directory structure for familiarity.*

---

## 10. Order of Implementation

1. ✅ **`ionbus_flapi/config.py`** - Foundation for everything
2. ✅ **`ionbus_flapi/request.py`** - Needed by routing and responses
3. ✅ **`ionbus_flapi/response.py`** - Error handling and wrappers
4. ✅ **`ionbus_flapi/routing.py`** - Endpoint registration
5. ✅ **`ionbus_flapi/app.py`** - Main app class
6. ✅ **`ionbus_flapi/page.py`** - Page container
7. ✅ **`ionbus_flapi/components/`** - UI components
8. ✅ **APIs/, Forms/, Grids/, etc.** - Updated to use ionbus_flapi imports
9. ✅ **`app.py` and configs** - Wired everything together

This order ensures each piece can be tested as it's built, with dependencies
available when needed.

---

## 11. Implementation Status

| File | Status | Tests | Notes |
|------|--------|-------|-------|
| `ionbus_flapi/__init__.py` | ✅ Done | - | Public exports |
| `ionbus_flapi/config.py` | ✅ Done | 7 pass | Config + FlapiEnum |
| `ionbus_flapi/errors.py` | ✅ Done | - | Error classes |
| `ionbus_flapi/request.py` | ✅ Done | 11 pass | HTTPRequest + context |
| `ionbus_flapi/response.py` | ✅ Done | 17 pass | Endpoints + responses |
| `ionbus_flapi/routing.py` | ✅ Done | 13 pass | URL prep + routing |
| `ionbus_flapi/app.py` | ✅ Done | 7 pass | FlapiApp + initialize |
| `ionbus_flapi/page.py` | ✅ Done | 17 pass | FlapiPage container |
| `ionbus_flapi/components/__init__.py` | ✅ Done | - | Component exports |
| `ionbus_flapi/components/base.py` | ✅ Done | 11 pass | BaseComponent, Html, Plotly, Image, Dash |
| `ionbus_flapi/components/layout.py` | ✅ Done | 7 pass | Container, ColumnsContainer |
| `ionbus_flapi/components/text.py` | ✅ Done | - | MarkdownComponent |
| `ionbus_flapi/components/dataframe.py` | ✅ Done | - | FrameComponent (JQX Grid) |
| `ionbus_flapi/components/form.py` | ✅ Done | 8 pass | FormElement, FormComponent |
| `ionbus_flapi/setup_project.py` | ✅ Done | - | Project scaffolding utility |
| `config/*.yaml` | ✅ Done | - | Configuration files |
| `app.py` | ✅ Done | - | Main entry point |
| APIs/, Forms/, Grids/, etc. | ✅ Updated | - | Using ionbus_flapi imports (old structure kept) |

**Total Tests: 102 passing**

### Implementation Status Notes

**Core Framework Complete:**
- Configuration management (`config.py`)
- HTTP request handling (`request.py`)
- Response wrappers and endpoint handling (`response.py`)
- URL routing and endpoint registration (`routing.py`)
- Flask/FastAPI app initialization (`app.py`)
- HTML page generation (`page.py`)
- UI components (`components/`) - base, layout, text, dataframe, form
- Project scaffolding utility (`setup_project.py`)

**Endpoints - Kept Old Structure:**
The original plan proposed consolidating all endpoints into a single `endpoints/`
directory. Instead, the existing directory structure (APIs/, Forms/, Grids/,
Layout/, Plots/) was kept and updated to use ionbus_flapi imports. This approach:
- Preserves familiarity for existing users
- Avoids unnecessary file moves
- Still achieves the goal of using the new ionbus_flapi framework

---

## 12. Testing Endpoints

### Starting the Server

```bash
# FastAPI backend (port 5080)
/c/ProgramData/anaconda3/Scripts/conda.exe run --no-capture-output -n flapi_39_pd15 python app.py config\windows_fastapi.yaml

# Flask backend (port 5081)
/c/ProgramData/anaconda3/Scripts/conda.exe run --no-capture-output -n flapi_39_pd15 python app.py config\windows_flask.yaml
```

Server runs at:
- FastAPI: http://localhost:5080/Example_Flapi
- Flask: http://localhost:5081/Example_Flapi

### Testing with curl

```bash
# Test main page
curl -s http://localhost:5080/Example_Flapi

# Test HTML Form (mirrors wallrus html_form)
curl -s http://localhost:5080/Example_Flapi/Forms/html_form

# Test form with submitted data
curl -s "http://localhost:5080/Example_Flapi/Forms/html_form?strat=two&freeText=hello&checkbox=on"

# Test Simple Form
curl -s http://localhost:5080/Example_Flapi/Forms/simple_form
curl -s "http://localhost:5080/Example_Flapi/Forms/simple_form?name=Test&message=Hello"

# Test Calculated Form
curl -s http://localhost:5080/Example_Flapi/Forms/calculated_form
curl -s "http://localhost:5080/Example_Flapi/Forms/calculated_form?number1=10&number2=5"

# Test Grids
curl -s http://localhost:5080/Example_Flapi/Grids/simple_grid
curl -s http://localhost:5080/Example_Flapi/Grids/styled_grid
curl -s http://localhost:5080/Example_Flapi/Grids/multi_grid

# Test API
curl -s http://localhost:5080/Example_Flapi/API/api_demo
```

### Available Endpoints

| Endpoint | URL | Description |
|----------|-----|-------------|
| Table of Contents | `/Example_Flapi` | Main index page |
| HTML Form | `/Example_Flapi/Forms/html_form` | All form element types |
| Simple Form | `/Example_Flapi/Forms/simple_form` | Basic name/message form |
| Calculated Form | `/Example_Flapi/Forms/calculated_form` | Calculator demo |
| Simple Grid | `/Example_Flapi/Grids/simple_grid` | Basic data grid |
| Styled Grid | `/Example_Flapi/Grids/styled_grid` | Grid with styling |
| Multi Grid | `/Example_Flapi/Grids/multi_grid` | Multiple grids |
| API Demo | `/Example_Flapi/APIs/api_demo` | API endpoint demo |
| Sample Dash App | `/Example_Flapi/Dash/sample_dash1` | Interactive Dash with multiple controls |
| Flask Dash Mixing | `/Example_Flapi/Dash/flaskDash` | Dash embedded in FlapiPage with form |
| Plotly Charts | `/Example_Flapi/Plots/*` | Various Plotly chart examples |

### Form Element Types (html_form)

The `html_form` endpoint demonstrates all FormElement types:

| Element Type | FormElement Config | Example |
|--------------|-------------------|---------|
| Dropdown | `values=["a", "b", "c"]` | Options Dropdown |
| Text Box | `box=True` | Text Box |
| Search Box | `box=True, values=[...]` | Autocomplete search |
| Checkbox | `checkbox=True` | Single checkbox |
| Multi-checkbox | `checkbox=True, values=[{name, label}]` | Multiple checkboxes |
| Text Area | `text_area_dim=(rows, cols)` | Large text box |

### Notes on Form Handling

- `FormComponent` uses GET by default (`use_post=False`)
- Form data is available in `request.args` (query params)
- For POST forms, set `use_post=True` and check `request.json`
- `request.args` combines `path_params` and `query_params`

---

## 13. Packaging

### Pip Modules

| Package | Status | Notes |
|---------|--------|-------|
| `ionbus_utils` | ✅ Published | Available via pip |
| `ionbus_flapi` | ⏳ Pending | Will be published once stable |

### ionbus_flapi Package Structure

The `ionbus_flapi/` directory has its own `pyproject.toml` for standalone
installation:

```bash
pip install ionbus_flapi
```

Dependencies:
- `ionbus_utils` - Core utilities (pip installable)
- `fastapi` - FastAPI backend
- `flask` - Flask backend
- `uvicorn` - ASGI server for FastAPI
- `waitress` - WSGI server for Flask
- `pandas` - DataFrame support
- `plotly` - Chart support
- `pyyaml` - Configuration files
- `markdown` - Markdown rendering

### Example Server vs Framework

- `example_flapi_server/` - Example application using ionbus_flapi
- `ionbus_flapi/` - The framework package (pip installable)

The example server demonstrates how to use ionbus_flapi and serves as a
development environment. Once ionbus_flapi is published to pip, example
projects would install it as a dependency rather than including it directly.
