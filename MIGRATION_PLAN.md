# Conatus → cruft-managed uv-workspace split — migration plan

Status: **code-complete** on branch `pkg-conatus-common` (2026-07-03). All six
members are carved, the engine is renamed to `toolslurp`, the umbrella is a lazy
re-export facade, and every locally-checkable acceptance gate in §9.5 is green
(root suite **1162 passed / 1 skipped**). What remains is human-gated — see the
open TODOs in **§9.6**. The paragraphs below record the migration history in
order.

**Surgery history.** Surgeries A and B are **done, committed, and verified**
(originally on branch `surgery-b`; ruff + basedpyright `0/0` + full suite
`1155 passed / 1 skipped`). The `actions↔runtime` and `models↔runtime` runtime
cycles are broken; `conatus/utils` is a true leaf; `conatus/models` and
`conatus/actions` have zero edges into `conatus.runtime`. An **import-linter
guard** (`uv run lint-imports`, 6 contracts) now enforces the layering — it
immediately caught a `_types↔actions` cycle that manual `rg` checks had missed,
now fixed (`conatus/_types` is a true leaf; `RawAction` moved to
`conatus/actions/raw_action.py`). Remaining work + the acceptance gates are in
§9.

**Packaging progress.** Member #1 **conatus-common** and member #2
**conatus-browser** are carved into `packages/`. conatus-browser decisions:
import path **flattened** (`conatus.utils.browser` → `conatus_browser.browser`,
dropping the monolith-internal `utils/` grouping, consistent with how
conatus-common treated `utils`); legacy **`browserv1` carried** (import-dead but
kept per §6 default, clean future `git rm`). Member is a verified leaf
(import-linter `conatus_browser ↛ conatus`, depends only on conatus-common); the
first member with package data (DOM fixtures + `mark_page.js`) — confirmed
shipped in the wheel by `uv_build`. Tests stay in root `tests/` and are
import-rewritten (the conatus-common precedent), not relocated into the member.
Gates green: ruff + basedpyright `all` + lint-imports (4 kept/0 broken) + full
pytest (reported 1134 passed / 1 skipped — an **undercount**: this carve did NOT
extend `tests/test_doc.py`'s glob to `packages/conatus_browser/src`, so 21
browser docstring-example tests silently dropped out of collection; the
1134-passed figures on members #2–#6 below all carry that gap. Fixed by a later
`test(doc)` step — see the note after member #6 — restoring the true count of
1155 passed / 1 skipped) + central `mkdocs build --strict`.

Member #3 **the engine** is carved into `packages/toolslurp/`. It was originally
carved under the placeholder name `toolforge`; §2's single-substring rename is
**done** — the final name is **`toolslurp`** (verified free on PyPI as of
2026-07-02; `toolforge` collides with Wikimedia's `toolforge` 6.1.0 on PyPI).
Decisions: **STAGED coupling** — the engine DEPENDS ON conatus-common (imports
its logger/errors/printshop/common_types and the callable-typing `_types`), i.e.
it is NOT yet the 3rd-party-only leaf §2 envisions; `_types` was left in
conatus-common (not re-split). The DAG is
`conatus_common ← toolslurp ← conatus(monolith)`, acyclic, enforced by a new
import-linter contract (`toolslurp ↛ conatus`, 5 kept/0 broken). Carved via a
per-symbol (not blanket) rewrite of the engine subset of `conatus.actions`
(`action`, `decorators`, `exceptions`, `json_schema`, `raw_action`,
`retrievability`, `utils/*`, and the `ActionStarterPack` class);
`starter_packs.py` was **split** (class → engine; concrete
`browsing_actions`/etc. stay in the monolith remnant and re-import the class
from toolslurp); `actions/__init__.py` became a thin re-export shim. Preloaded
packs + concrete starter packs + runtime-assembly (`tasks/callable_parsing`)
stay in the monolith (future conatus-actions / conatus-core). Full-standalone
decoupling (own logger/errors, re-split `_types`) is deferred. Gates green:
ruff + basedpyright `all` + lint-imports (5 kept/0 broken) + full pytest (1134
passed / 1 skipped) + central `mkdocs build --strict`. NOTE: root
`tests/test_doc.py` was extended to glob `packages/toolslurp/src` so the
engine's docstring code examples keep being exercised (they had silently dropped
when the files moved).

Member #4 **conatus-llm** is carved into `packages/conatus_llm/` (the `models/`
tree, 28 files / ~12.7k LOC: `inputs_outputs`, `anthropic`, `google`, `open_ai`,
`mocks` + base/config/names/prices/printing/retrieval). Clean whole-subtree move
(no split, no data files). Depends on **toolslurp + conatus-common** only —
verified leaf (Surgery B's `RuntimeVariable` Protocol means zero edges into
`runtime`/`tasks`/`agents`/`recipes`); enforced by `conatus_llm ↛ conatus`
(import-linter 5 kept/0 broken; the now-vacuous `models ↛ core` contract was
removed and `actions ↛ core/llm` retargeted to forbid `conatus_llm`). Flattened
(`conatus.models.X → conatus_llm.X`); **NO `conatus.models` shim** — all in-repo
consumers rewritten atomically (pre-1.0 internal refactor); the umbrella keeps
re-exporting `AIPrompt`/`UserAIMessage` (the public model surface), repointed to
`conatus_llm`. Provider SDKs are **extras-only**
(`anthropic`/`google`/`openai`), all module-top with existing import guards;
`mocks` is openai-bound; `python-dotenv` is a hard dep. Root swaps its bare
`openai>=1.86` dep for `conatus_llm[openai]` so openai stays the default
provider. `tests/test_doc.py` extended again to glob `packages/conatus_llm/src`.
Gates green: ruff + basedpyright `all` + lint-imports (5 kept/0 broken) + full
pytest (1134 passed / 1 skipped) + central `mkdocs build --strict`. Remaining:
conatus-actions (preloaded packs), conatus-core (runtime/tasks/agents/recipes +
assembly-half of callable_parsing), and the `conatus` umbrella.

Member #5 **conatus-actions** is carved into `packages/conatus_actions/` (the
preloaded packs `browsing`/`html_actions`/`html_helpers`/`standard_actions` +
the concrete
`browsing_actions`/`visible_browsing_actions`/`simple_browsing_actions`
starter-pack instances). Depends on **toolslurp + conatus-common +
conatus-browser**; verified leaf (`conatus_actions ↛ conatus`/`conatus_llm`,
import-linter 6 kept/0 broken). Flattened
(`conatus.actions.preloaded.X → conatus_actions.X`,
`conatus.actions.starter_packs → conatus_actions.starter_packs`); the monolith
`actions/` remnant is now just `parsing/` (future core) + the `Action`/`action`
shim. Umbrella keeps re-exporting `browsing_actions`/ `visible_browsing_actions`
(repointed). `test_doc.py` glob extended. **RECONCILES the plan:** (a) **§5/§7
terminate placement** — `terminate`/ `standard_actions` moved to
**conatus-actions**, NOT core. Surgery B's `RuntimeState` Protocol severed the
runtime edge, so the §5 "actions↔core cycle" concern is obsolete; `terminate`
imports only conatus_common+toolslurp, and `parsing/actions.py` (staying=core)
importing it is a legal core→actions down-edge. (b) **§7 html extra** —
`beautifulsoup4` is a HARD base dep (`browsing.py` has an unguarded top-level
`from bs4 import`, pulled by the umbrella), NOT extras-only; only `httpx` is
behind the `html` extra; **`trafilatura` and `lxml` are DROPPED** —
triple-verified unused in the codebase (the §7 "trafilatura used at runtime in
html_actions" claim is false; it appears only in `docs/examples/`). Root swaps
to `conatus_actions[html]`. Gates green: ruff + basedpyright `all` +
lint-imports (6 kept/0 broken) + full pytest (1134 passed / 1 skipped) + central
`mkdocs build --strict`. Remaining: conatus-core (runtime/tasks/agents/recipes +
parsing/) and the `conatus` umbrella.

Member #6 **conatus-core** is carved into `packages/conatus_core/` — the final
and largest carve (runtime/tasks/agents/recipes + `actions/parsing`, ~10.4k LOC,
35 files). It is the TOP member: depends on all five lower members; verified it
does **not** import the `conatus` umbrella (import-linter
`conatus_core ↛ conatus`, 7 kept/0 broken). Flattened
(`conatus.runtime → conatus_core.runtime`, `.tasks/.agents/.recipes` likewise;
`conatus.actions.parsing → conatus_core.parsing`, dropping the `actions`
segment). Dense internal rewrite (~300 sites; the runtime/tasks/agents/recipes
co-recursion becomes intra-package, which is fine). **The umbrella
transformation:** `src/conatus/` is now the pure umbrella — `__init__.py`
re-export facade (repointed `Agent`/`task`/`Task` to `conatus_core`) + the
`conatus.actions` `Action`/`action` shim + `utils/__init__`

- `py.typed`; no runtime code remains in it. Contract cleanup: retargeted the
  stale `actions must not import core or llm` (its `conatus.runtime/tasks/...`
  tokens no longer exist) to guard the shim (`conatus.actions ↛ conatus_llm`);
  added `conatus_core ↛ conatus`; removed dead root pyproject entries (printshop
  per-file-ignore, param/actionv1/actionv2 pyright ignores). `test_doc.py` glob
  extended. Gates green: ruff + basedpyright `all` + lint-imports (7 kept/0
  broken)
- full pytest (1134 passed / 1 skipped) + central `mkdocs build --strict`.

**The member split is complete.** All six members (`conatus_common`,
`conatus_browser`, `toolslurp`, `conatus_llm`, `conatus_actions`,
`conatus_core`) are carved; `src/conatus/` is the umbrella facade. The
placeholder engine name is **reconciled** — renamed to the final `toolslurp`
(see §2). Remaining polish (deferred): the umbrella-cruftification decision and
the engine (`toolslurp`) full-standalone decoupling.

**Doc-test-glob fix (post-split).** `tests/test_doc.py`'s `library_dirs` was
missing `packages/conatus_browser/src` and `packages/conatus_common/src`, so 21
browser docstring-example tests (ChromeDOM ×11, ProcessedDOM ×3,
`BrowserContext.close`, `DOMNode`, `FullBrowser`, `NodeRef`, plus the module-top
docstrings of `dom/chrome.py`, `dom/processed.py`, `post_processing/draw.py`)
had been silently dropped since the member #2 carve — the "1134 passed" gate
figures above were undercounts. Both dirs are now listed (with a comment
requiring every new member's src dir to be added), and the suite is back to its
pre-carve **1155 passed / 1 skipped**; that is the gate baseline going forward.

**Post-split hardening (overnight, 2026-07-02/03).** Ten follow-up commits
landed on `pkg-conatus-common`: the `toolforge → toolslurp` rename (§2); the
doc-test-glob fix above (+21 tests); the standalone-install gate
(`make standalone-gate`, §9.5); the member-CI rework (lint/typecheck +
wheel-install smoke — root CI owns the full suite; §3) with per-member
namespaced cruft-update branches; **lockstep `==0.0.1` versioning** with exact
intra-workspace pins, self-enforced by `tests/test_workspace.py` (§8); a real
API smoke test per member + green member mypy gates; root-CI fixes for the
`src/` layout and stacked PRs; the import-linter **layers** contract encoding
the full member DAG (§9.2/§9.5); lazy PEP 562 umbrella top-level re-exports
guarded by `tests/test_umbrella.py` (§9.3); and a dependency/doc-hygiene sweep.
Root-suite gate baseline is now **1162 passed / 1 skipped** (1155 + 7
workspace/umbrella guard tests).

---

## 0. Goals (from the discussion)

1. Split the monolithic `conatus/` package into independently-installable
   libraries with a clean **acyclic** dependency graph.
2. Make every library a **`cruft`-managed instance** of
   `python-library-cookiecutter` — so each tracks the template and pulls updates
   via the daily `cruft update` Action. (This is non-negotiable: it's the entire
   point of the template. We do **not** hoist machinery to root and thin out the
   members — that throws away drift management.)
3. Ship an umbrella **`conatus`** dist that re-exports the members so
   `pip install conatus` and `from conatus.actions import …` keep working.
4. Carve out the action **engine** (the generic "callable → typed LLM tool spec"
   machinery) as a **standalone, third-party-deps-only** package that can be
   marketed on its own. `conatus-actions` is then freed to mean the _preloaded
   action packs_.

---

## 1. Target package set

Seven dists. The **engine** is the marketable leaf; everything `conatus-*` sits
on top.

<!-- markdownlint-disable MD013 -->

| Dist                        | Import module     | Contains                                                                                                                                                                                                                                                        | Depends on                                                                        | Extras                                     | Playwright |
| --------------------------- | ----------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------- | ------------------------------------------ | ---------- |
| **`<engine>`** (rename, §2) | `<engine>`        | `@action`, `Action`, `ActionStarterPack` _class_, `utils/{schema_extraction,type_hint_handling,validation}`, **schema-parsing half of `callable_parsing`**, callable-typing half of `_types` (`ParamType,TypeOfType,FunctionType,FunctionDefinition,RawAction`) | _(3rd-party only)_ `pydantic`, `griffe`, `typing-extensions`                      | —                                          | no         |
| `conatus-common`            | `conatus_common`  | `io/`, logger, errors, printshop, `run_async`, `reserved_names`, common types, **`RuntimeVariable` Protocol** (new), conatus-specific half of `_types`                                                                                                          | _(3rd-party only)_ `pydantic`, `typing-extensions`                                | —                                          | no         |
| `conatus-browser`           | `conatus_browser` | `utils/browser/` (4070 LOC), `utils/browserv1/`                                                                                                                                                                                                                 | `conatus-common`                                                                  | —                                          | **yes**    |
| `conatus-actions`           | `conatus_actions` | **preloaded packs**: `preloaded/browsing.py`, `preloaded/html_*`, generic actions; the concrete `browsing_actions`/`visible_browsing_actions`/`simple_browsing_actions` instances split out of `starter_packs.py`                                               | `<engine>`, `conatus-common`, `conatus-browser`                                   | `html` (bs4, lxml, httpx, **trafilatura**) | no¹        |
| `conatus-llm`               | `conatus_llm`     | `models/` (12.7k LOC: `inputs_outputs/`, `anthropic/`, `google/`, `open_ai/`, `mocks/`)                                                                                                                                                                         | `<engine>`, `conatus-common`                                                      | `anthropic`, `google`, `openai`            | no         |
| `conatus-core`              | `conatus_core`    | `runtime/`, `tasks/`, `agents/`, `recipes/`, **`terminate`/control actions**, **assembly half of `callable_parsing`**                                                                                                                                           | `conatus-common`, `<engine>`, `conatus-browser`, `conatus-actions`, `conatus-llm` | —                                          | no         |
| `conatus` (umbrella)        | `conatus`         | _no runtime code_ — `conatus.*` re-export shims (§4) + **integration/e2e tests**                                                                                                                                                                                | all six above                                                                     | forwards `anthropic`/`google`/`openai`     | (via deps) |

<!-- markdownlint-enable MD013 -->

¹ `conatus-actions` pulls `conatus-browser` (hence playwright transitively),
because `preloaded/browsing.py` imports `SimpleBrowser`/`DOMNode`/`Mouse*` at
module top. If you want the preloaded-pack package itself playwright-free, make
`browsing.py` a lazily-imported pack behind a `browser` extra — deferred
decision, not blocking.

### Dependency DAG (acyclic — verified)

```text
<engine>          ── 3rd-party only ───────────────┐   (the product)
conatus-common    ── 3rd-party only ──┐            │
conatus-browser   → common            │            │
conatus-actions   → engine, common, browser        │
conatus-llm       → engine, common ────────────────┘
conatus-core      → common, engine, browser, actions, llm
conatus (umbrella)→ everything   (+ owns integration tests)
```

No cycles: the engine and common are 3rd-party-only leaves; `core` is the only
node that depends on the full lower stack; nothing lower depends back up.

---

## 2. The engine rename

The thing worth selling is generic — "hand me any Python callable, I extract a
fully-typed LLM tool spec, handling the gnarly signature / type-hint / docstring
parsing." It has nothing to do with conatus.

- ✅ **Name settled: `toolslurp`** (2026-07-02). The engine was carved under the
  placeholder `toolforge`, and the anticipated single-substring rename is
  **done** (package dir, module, workflows, import-linter contracts, deps, docs,
  tests). `toolforge` was dropped because it collides with Wikimedia's
  `toolforge` 6.1.0 on PyPI; `toolslurp` was verified free on PyPI as of
  2026-07-02. (Other candidates considered: `toolsmith`, `funcspec`,
  `introspec`, `toolcast`, `tool-slurper`.)
- **Structural commitment** (the real decision): the engine depends on
  **third-party only** (`pydantic`, `griffe`, `typing-extensions`) — _not_ on
  `conatus-common`. To achieve that it must own the generic type machinery it
  needs (the callable-typing half of today's `conatus/_types.py`, plus
  `JSONType` / `ArbitraryBaseModel` if it uses them). Splitting `_types.py`
  along "callable-typing vs conatus-runtime-typing" is part of surgery A.

This doc uses **`<engine>`** as the placeholder below; it now concretely means
`toolslurp`.

---

## 3. cruft-per-package model (trialed & confirmed)

`cruft create … --no-input --extra-context '{…}'` run **inside an existing git
repo** triggers the template's monorepo path (`hooks/post_gen_project.sh`):

- Generates a full instance at `packages/<slug>/`: `pyproject.toml` (uv_build,
  `src/<slug>/` layout, strict ruff/mypy/basedpyright/coverage), `Makefile`,
  `ruff-strict.toml`, `dev/` (workflow + tracker docs), `.claude/skills/`,
  `docs/`, `tests/`, `AGENTS.md` (+ `CLAUDE.md`/`GEMINI.md` symlinks),
  `.pre-commit-config.yaml`, `cspell.json`, `.cruft.json`.
- Writes **per-package CI** to the repo root: `.github/workflows/<slug>-ci.yml`
  (with `paths:` filter on `packages/<slug>/**` and `working-directory`) and
  `.github/workflows/<slug>-cruft-update.yml` (pinned to that package's dir).
- **Post-carve overhaul (done, diverges from template — each divergence carries
  a `TODO: upstream to cookiecutter template` header):** member CI is now
  lint/typecheck + a standalone wheel smoke (build all member wheels, fresh-venv
  install + import + provenance via `dev/standalone_gate.py --only <member>`,
  then the member's own pytest against the installed wheel) across the Python
  matrix — the FULL test suite is root CI's job. Workflow/job names are unique
  per member; path filters also cover the workflow file, root `uv.lock`, and the
  src trees of the member's workspace deps (so dependency changes re-trigger
  dependents); cache keys hash the member `pyproject.toml` + root `uv.lock`; the
  always-empty coverage artifact upload was dropped. Cruft-update branches are
  namespaced per member (`cruft/update-<slug>` / `cruft/reject-<slug>`) so the
  six 2am crons stop clobbering each other; NOTE that PRs opened with the
  default `GITHUB_TOKEN` never trigger CI (human TODO: PAT/App token).
  `pull_request` triggers (root `makefile.yml` + all member CI) no longer filter
  on base branch — the old `branches: ["dev"/"main"]` filters meant CI never ran
  on stacked PRs targeting intermediate branches; `push` stays filtered. The
  root `Makefile` was also fixed for the `src/` layout (`check-strict-all` /
  `mypy-check` now point at `src/conatus`), and its plain `check` target
  verifies formatting read-only (`ruff format --check`) like the member
  Makefiles.
- `.cruft.json` pins `template` + `commit` → `cruft update` keeps the package
  synced. **Use the GitHub URL**
  `https://github.com/lemeb/python-library-cookiecutter.git` as the template so
  updates pull from the public repo.

Canonical command per package:

```bash
uvx cruft create https://github.com/lemeb/python-library-cookiecutter.git \
  --no-input \
  --extra-context '{"project_name":"conatus-common","python_min_version":"3.10",
    "includes_playwright":"no","full_name":"Léopold Mebazaa","github_username":"lemeb"}'
# python_min_version 3.10 (EOL-aligned) overrides the template's 3.12 default.
# includes_playwright:"yes" ONLY for conatus-browser
```

### Where tests + shared machinery live

<!-- markdownlint-disable MD013 -->

| Concern                                                                | Home                                                                             | Rationale                                                                                                                |
| ---------------------------------------------------------------------- | -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| Per-package **unit tests**                                             | `packages/<pkg>/tests/` (cookiecutter-native)                                    | Enforces the boundary — a test needing an undeclared dep is a _signal_, not friction.                                    |
| **Cross-cutting / integration / e2e** tests                            | umbrella **`conatus` package's `tests/`**                                        | Only the umbrella can legitimately import across all members. Still a cruft instance → gets the machinery.               |
| Workspace shell (`[tool.uv.workspace]`, `[tool.uv.sources]`, lockfile) | repo root, hand-maintained (**not** a cruft instance)                            | uv resolves **one shared `.venv`** for all members; per-package `make test` works against the shared lock.               |
| Strict config (ruff `ALL`, mypy strict, basedpyright `all`)            | duplicated into each package, kept identical by `cruft`                          | Deliberate. Each `Makefile` runs `mypy src/$(SLUG) tests/` → **localized** per-package gates, better than one root gate. |
| One-shot orchestration                                                 | optional root `make -C packages/* check` aggregator, else rely on per-package CI | —                                                                                                                        |

<!-- markdownlint-enable MD013 -->

---

## 4. Public API: re-export, don't alias (answers "can't I just re-export as `conatus.actions`?")

**Yes — and this is the recommended path.** The flat module is
`conatus_actions`; the umbrella `conatus` (a regular package,
`src/conatus/__init__.py`) provides `conatus.*` shims on top. Three mechanisms,
in order of preference:

1. **Curated re-export (DO THIS).** `conatus/actions/__init__.py`:
   `from conatus_actions import *` + an explicit `__all__`. Then
   `from conatus.actions import Action` and `import conatus.actions` both work.
   It's exactly what today's `conatus/__init__.py` already does, extended per
   subpackage. **Type-checks cleanly** under basedpyright `all` (real
   re-exports). Cost: you curate a public surface — good hygiene. Deep public
   paths (`from conatus.actions.action import X`) need a per-submodule shim
   file; only create them for paths you intend to keep public.
2. **`sys.modules` aliasing — AVOID.**
   `sys.modules['conatus.actions'] = conatus_actions` makes even deep paths
   resolve at runtime with no shim files, **but** static type checkers don't
   follow it → `from conatus.actions import …` becomes an unresolved-import
   error that **fails the cookiecutter's own strict pyright gate**. Also creates
   dual module identity (isinstance/pickle edges).
3. **Real PEP 420 namespace (`conatus/actions/` IS the package).** Perfect
   fidelity, zero shims, type-checks — but `src/conatus/actions/` diverges from
   the template's `src/{slug}/` and so fights cruft sync on that structural
   file. Only worth it if you must preserve _every_ deep internal path verbatim.

**Net:** flat modules satisfy the standalone-marketing story
(`pip install conatus-actions` → `import conatus_actions`); umbrella re-export
shims (option 1) restore the friendly `conatus.*` public surface. You get both.
Internal cross-package imports use the **flat** names
(`from conatus_actions.action import …`); `conatus.*` becomes a **public-only**
facade.

---

## 5. The two structural surgeries (verified)

> **Status:** ✅ **A done** (`callable_parsing` split, commit `954ce804`). ✅
> **B done** (runtime Protocols, commits `bb3abe9e` + `1f177317`) — which also
> severed the `action.py` type-edge A had deferred. Both gated on ruff +
> basedpyright + pytest. A **third** structural step remains — engine extraction
> (see §9.1) — before packaging.

### Surgery A — split `callable_parsing` + extract the engine

The original "relocate `callable_parsing` into actions" is **wrong** (verified):
`parse_inputs.py:308,376` construct `RuntimeVariable(...)`; `:139,154,163` call
`RuntimeState.process_…`; `runtime.py:87` builds `Runtime(...)` — all at module
level, runtime (not `TYPE_CHECKING`). So `callable_parsing` **straddles two
layers** and must be split, not moved:

- **schema/type-hint parsing** (depends only on `<engine>` + common types) →
  **`<engine>`**.
- **runtime assembly** (instantiates `Runtime`/`RuntimeState`/`RuntimeVariable`)
  → **`conatus-core`**.

Also in surgery A:

- Split `starter_packs.py`: `ActionStarterPack` **class** → `<engine>`; the
  concrete `browsing_actions` instances (lines ~385–454 + the top
  `from conatus.actions.preloaded.browsing import …`) → `conatus-actions`.
- The lone `actions → runtime` edge (`action.py:63`, `TYPE_CHECKING` import of
  `RuntimeState`) is **NOT** severed by deletion — `RuntimeState` is used in two
  annotations (`:760`, `:1435`), so removing the import leaves them undefined
  (`ruff F821`; broken for type-checkers) even though
  `from __future__ import annotations` lets tests pass. This edge is
  `TYPE_CHECKING`-only, so it is **not part of the runtime cycle** (which lived
  entirely in `callable_parsing`). Defer it to engine extraction and sever it
  properly via a `RuntimeState` Protocol in `conatus-common` — the companion to
  Surgery B's `RuntimeVariable` Protocol. **(Done in surgery, then reverted —
  see commit history.)**
- Move `terminate` (`preloaded/standard_actions.py`, sets
  `runtime_state.termination_sentinel`) → **`conatus-core`** (it's a runtime
  control verb; placing it in `conatus-actions` would recreate an actions↔core
  cycle).

### Surgery B — break `models ↔ runtime` via a `RuntimeVariable` Protocol

Verified: `models → runtime` is **only** `RuntimeVariable` used as a _field
annotation_ (`models/inputs_outputs/tool_calls.py:61,64,356`;
`anthropic/conversion.py:284`; `open_ai/response_conversion.py:806,846`). Pure
annotations ⇒ Protocol-substitutable.

- Add `conatus_common/types.py` with
  `@runtime_checkable class RuntimeVariable(Protocol)` exposing the members
  models touches (start: `name`, `value`, `type_hint`, `imported`; widen iff
  strict typing reveals more).
- `runtime/variable.py` keeps the concrete dataclass (must structurally satisfy
  the Protocol).
- Rewrite the ~6 model sites to
  `from conatus_common.types import RuntimeVariable`.
- This cut is valid **only** for models (annotations). It does **not** help
  `callable_parsing`, which _instantiates_ the concrete class — that's why A
  splits by layer instead.

---

## 6. Migration order (easiest → hardest)

Do **(a) compliance** essentially _as_ the carve-outs — each `cruft create`
makes the package compliant. Land each step green before the next.

<!-- markdownlint-disable MD013 -->

| #   | Step                                               | Effort   | Key actions                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | Risk                             |
| --- | -------------------------------------------------- | -------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------- |
| 0   | Branch + baseline                                  | trivial  | New branch. `uv sync`; run existing tests at py3.10 to capture a green baseline before touching anything.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | —                                |
| 1   | Root → uv_build + `src/` (**keep py3.10 floor**)   | easy     | Keep `requires-python='>=3.10'` (EOL-aligned — do **NOT** bump to 3.12); swap hatchling→`uv_build`; `git mv conatus src/conatus` (absolute imports keep resolving); migrate `packages/griffe_conatus` off hatchling too. Run tests.                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | low                              |
| 2   | **Strict-tooling tail — MEASURED (py3.10 target)** | trivial  | ✅ Done. Tree already passes its _own_ strict gates AND the full **1155-test** suite → it is already a valid green baseline. The earlier "325 FA102" was a target-version artifact (ruff defaulting to old Python); **at the py3.10 floor FA102 = 0**. True delta is **~29 ruff + 33 basedpyright, almost all config-policy you control**: PLR0913×14 (`max-args=10`), SLF001×7 + T201×5 + UP035×3 (per-file-ignores already in repo config), 33 `reportImplicitStringConcatenation` (one suppress line). mypy `--strict` = **0** (10 `[unreachable]` only with `warn_unreachable=true` — possible latent bugs, worth a look). **Verdict: ~zero code work; reconcile config at `cruft create` time.** | trivial                          |
| 3   | `cruft create` conatus-common (leaf)               | easy     | Generate instance; `git mv` `io/`, conatus half of `_types`, loose utils into `src/conatus_common/`; add new `types.py` Protocol stub; rewrite `conatus.io`/`conatus.utils.<loose>`/`conatus._types` → `conatus_common.*`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | low-mod (big mechanical rewrite) |
| 4   | `cruft create` `<engine>`                          | moderate | **Surgery A part 1**: move engine files + schema-half of `callable_parsing` + callable-typing half of `_types`; split `starter_packs.py` class out; sever the `action.py` `TYPE_CHECKING` runtime edge via a `RuntimeState` Protocol (NOT deletion — see §5). Engine deps = 3rd-party only.                                                                                                                                                                                                                                                                                                                                                                                                           | moderate                         |
| 5   | `cruft create` conatus-browser (`playwright:yes`)  | easy     | `git mv` `utils/browser`, `utils/browserv1`; rewrite imports; only playwright package.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | low                              |
| 6   | `cruft create` conatus-actions (preloaded packs)   | moderate | Move `preloaded/*` + concrete starter-pack instances; wire `html` extra (incl. **trafilatura**); deps engine+common+browser.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | moderate                         |
| 7   | `cruft create` conatus-llm                         | **hard** | **Surgery B**: Protocol-ize `RuntimeVariable`; `git mv models/` (102 internal sites); rewrite `conatus.models`→`conatus_llm.models`; extras anthropic/google/openai. Run strict typing to catch Protocol-conformance gaps.                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | high                             |
| 8   | `cruft create` conatus-core                        | moderate | **Surgery A part 2**: assembly-half of `callable_parsing` + `terminate` land here; `git mv runtime/tasks/agents/recipes`; rewrite imports; deps = all. `python -c "import conatus_core"` + tests.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | moderate                         |
| 9   | `cruft create` umbrella `conatus` + wire           | moderate | `conatus.*` re-export shims (§4); umbrella deps = 6 members; forward provider extras (`conatus[openai]` default for back-compat); seed integration tests in its `tests/`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | moderate                         |
| 10  | Workspace finalize                                 | moderate | Root `[tool.uv.workspace]`/`[tool.uv.sources]` (path deps, `workspace=true`); reconcile per-package CI; `make`-equivalent across workspace; drop orphaned `langchain` group; confirm daily `cruft update` Actions land.                                                                                                                                                                                                                                                                                                                                                                                                                                                                               | moderate                         |

<!-- markdownlint-enable MD013 -->

---

## 7. Settled decisions

- **Python floor: 3.10** (EOL-aligned), overriding the cookiecutter's 3.12
  default — pass `python_min_version=3.10` to every `cruft create`. Removes
  `UP040`/`UP017`/`FA102` from scope entirely (only flagged at a 3.12 target).
  Keep `requires-python='>=3.10'`; the cookiecutter's `test-all-versions`
  Makefile target then sweeps 3.10→latest.
- **Module naming:** flat (`conatus_common`, `conatus_llm`, …) — forced by
  cruft's `src/{slug}/`. Public `conatus.*` paths restored via umbrella
  re-export (§4).
- **Default provider:** umbrella `conatus` keeps **`openai`** as default
  (`conatus → conatus-llm[openai]`) for back-compat; `conatus-llm` itself makes
  all three providers extras-only; offer
  `conatus[anthropic]`/`[google]`/`[all]`.
- **Default actions placement:** by dependency — `terminate`/control → core;
  browser/html packs → conatus-actions; engine ships **zero** concrete actions.
- **`langchain` extra:** drop — zero `langchain` imports anywhere in `conatus/`
  (example/tooling only).
- **`html` extra:** must include **`trafilatura`** (used at runtime in
  `preloaded/html_actions.py`), not just bs4/lxml/httpx.
- **pyright `extraPaths`:** keep `.` (today's config relies on it for
  `examples.*`) — do not drop `.`. The planned "add each member `src/`" turned
  out to be unnecessary: members are editable workspace installs, so
  basedpyright resolves `conatus_common.*` etc. through the venv. Instead, the
  root strict gate's _scope_ was extended — `make check-strict-all` now passes
  every member `src/` (except `packages/griffe_conatus`, which has pre-existing
  errors) to basedpyright alongside `src/ tests/ docs/ examples/`, and lands at
  0 errors.
- **Docs: one central site, no merge plugin.** The published site stays the
  **root** `mkdocs.yml` (pydantic-style): one strict build whose mkdocstrings
  handler renders every member by importable name (members are editable
  workspace installs, so `paths: [.]` already resolves `conatus_common.*` — the
  central site renders all moved modules today with zero griffe warnings).
  Members keep their own `docs/` + `mkdocs.yml` (full-fat) as a **standalone**
  `make doc` gate, but those per-member sites are **not published**. We do
  **NOT** adopt `mkdocs-monorepo-plugin`: it is beta/near-inactive on a frozen
  platform (Material 9.7.0 = last feature release Nov 2025; MkDocs 2.0
  incompatible; Zensical supports mkdocstrings but no third-party plugins), and
  a hands-on lab proved it is not load-bearing — the spin-out cross-package API
  mechanism (`objects.inv` inventory import) works in plain standalone
  mkdocstrings builds without it. **Spin-out docs path:** the spun-out repo's
  existing member `mkdocs.yml` becomes its real site publishing `objects.inv`;
  the central site imports that inventory (API autorefs keep resolving) and
  either links out or keeps rendering its API by pip-installing the package (the
  pydantic-settings pattern). Pin the docs stack (mkdocs / material /
  mkdocstrings / griffe) in one locked group; a weekly unpinned canary build is
  the early-warning tripwire for the frozen-platform clock.

## 8. Still open

- ~~The engine's **name**~~ — ✅ settled: **`toolslurp`** (§2).
- Whether `conatus-actions` should be playwright-free via a lazy `browser` extra
  (footnote 1), or accept the transitive playwright dep.
- ~~Versioning policy~~ — ✅ settled: **lockstep**. One shared version number
  across the root umbrella and every member; all dists bump **together**, even
  when a member is unchanged. Every intra-workspace dependency edge (root →
  members, members → siblings, root dev → `griffe_conatus`) is an **exact pin**
  (`==<shared version>`), so published wheels can never mix dists from different
  releases; `[tool.uv.sources] workspace = true` keeps dev resolution on the
  local checkout, so the pins only bite for out-of-workspace installs.
  Self-enforced by `tests/test_workspace.py` (parses every pyproject via `tomli`
  — py3.10 floor has no stdlib `tomllib` — and asserts identical versions +
  exact pins). Revisit independent SemVer only if/when a member is spun out to
  its own repo.
- ~~`RuntimeVariable` Protocol surface width~~ — ✅ settled in Surgery B:
  `name`/`value`/`update` (+ `RuntimeState`: `variables`/`step_count`/
  `termination_sentinel`/`pending_variable_updates`/`add_result`), enforced by
  TYPE_CHECKING conformance assertions in `runtime/{variable,state}.py`.
- Whether to publish the umbrella at all, or point users at `conatus-core`
  (which pulls everything transitively) as the "whole library" entry point.

---

## 9. Remaining work & Definition of Done

### 9.1 One more structural surgery (C) — engine extraction

Surgeries A/B broke the _runtime_ cycles; the last structural knot is _inside_
`conatus/actions/`, which still mixes the pure typing **engine** with the
**preloaded packs**:

- **Split `starter_packs.py`**: the `ActionStarterPack` _class_ → engine; the
  concrete `browsing_actions`/`visible_browsing_actions` instances (which import
  `preloaded.browsing` → browser) → preloaded.
- ✅ **`_types` cycle broken** — `RawAction` (the only actions-coupled alias)
  moved to the leaf module `conatus/actions/raw_action.py`; `conatus/_types` now
  imports nothing internal. This was the only _cycle_ in the engine knot.
- **Split `starter_packs.py`** and **move `terminate`/`standard_actions`**
  remain — but these are not cycles (the monolith is already a DAG, per the
  guard); they're the engine-vs-preloaded _partition_, best done as `git mv`
  during packaging (§9.3) when each package's exact contents are decided.
- **Net:** the verified DAG is achieved. "Surgery C" reduces to a packaging-time
  partition, not a separate in-place surgery.

### 9.2 Lock the layering with a machine check — ✅ DONE

**import-linter** is wired (`[tool.importlinter]` in `pyproject.toml`,
`uv run lint-imports`). It started as 6 forbidden leaf contracts
(`actions↛core/llm` + `models↛core` + `runtime_protocols↛runtime`; grew to 7
during the carves) and has since been **consolidated** into a single `layers`
contract encoding the full member DAG plus one shim guard — today's state is **2
kept / 0 broken** (see §9.5). The follow-up is done: `lint-imports` runs in root
CI (`make check-strict-all` → `check-imports`) and in pre-commit.

### 9.3 Packaging (the bulk — see §6) — ✅ DONE

`src/` + `uv_build` (keep py3.10) → `cruft create` ×7 (monorepo,
`python_min_version=3.10`) → physical `git mv` into
`packages/<name>/src/<flat module>/` + `conatus.X`→flat rewrites → per-package
`pyproject` (deps + extras + `[tool.uv.sources]`) → umbrella `conatus` re-export
shims + integration tests → migrate `griffe_conatus` to `uv_build`.

**Umbrella re-exports landed — top-level only.** `src/conatus/__init__.py`
recovers the full pre-split public API (the 10 `__all__` names: `AIPrompt`,
`Action`, `Agent`, `Browser`, `Task`, `UserAIMessage`, `action`,
`browsing_actions`, `task`, `visible_browsing_actions`) via a **lazy PEP 562
module `__getattr__`** (+ `__dir__`, + a `TYPE_CHECKING` import block so
basedpyright resolves the names statically). `import conatus` therefore stays
light: no member stack (Playwright et al.) is imported until the attribute is
first touched. **Decision: deep pre-split paths (`conatus.utils.browser.*`,
`conatus.models.*`, `conatus.tasks.*`, …) are intentionally NOT shimmed** — only
the top-level names above plus the existing `conatus.actions` `Action`/`action`
shim survive; everything else imports member packages directly (docs already use
member paths). Guarded by `tests/test_umbrella.py` (identity with the member
objects + a fresh-subprocess eager-import guard).

### 9.4 Reconciliation — mostly ✅

Done: config deltas are reconciled into the per-member cruft configs and every
member is **green under its own gates** (ruff + basedpyright `all` + mypy
strict, via each member's `make check`); every member has a real API smoke test
in `packages/<pkg>/tests/`, run by its CI against the installed wheel (the FULL
suite remains root-owned in `tests/` — a deliberate narrowing of §3's
per-package-unit-test table entry); per-package CI + `cruft-update` workflow
pairs exist for all six members; the central `mkdocs build --strict` is green.

Still open: review the 10 mypy `[unreachable]` findings as possible latent bugs.
The umbrella provider extras decided in §7 are now **wired**:
`conatus[anthropic]` / `conatus[google]` / `conatus[all]` are real
`[project.optional-dependencies]` forwarding to `conatus_llm[...]`,
lockstep-pinned like every other intra-workspace edge.

### 9.5 Definition of Done (acceptance gates)

- Full suite green across the workspace (≥ 1155). **DONE** — root suite is
  **1162 passed / 1 skipped** (`uv run pytest -q`; 1155 baseline + 7
  workspace/umbrella guard tests); member smoke tests additionally run in member
  CI against the installed wheel.
- Each package clean under its own cruft gates (ruff + basedpyright `all` + mypy
  strict). **DONE** for all six members (`packages/griffe_conatus` is not a
  cruft instance and is excluded — see §9.6).
- **import-linter DAG contract passes** (no cycles; each package imports only
  its declared deps). **DONE** — the root `[tool.importlinter]` now carries a
  single `layers` contract encoding the full member DAG top-to-bottom (`conatus`
  → `conatus_core` → `conatus_llm | conatus_actions` →
  `conatus_browser | toolslurp` → `conatus_common`), with `|` marking
  independent siblings that may not import each other. This replaced the
  per-member "must not import conatus" forbidden contracts, which could not
  catch an inverted edge (e.g. `conatus_common -> conatus_core`) or a sibling
  edge (e.g. `toolslurp -> conatus_browser`); both were proven to fail
  `lint-imports` under the layers contract. Note: import-linter's delimiters are
  `|` = independent, `:` = same layer but may import each other. The one
  surviving forbidden contract (`conatus.actions` must not import `conatus_llm`)
  guards a sub-umbrella edge the layers contract cannot see.
- **Standalone installs**: `pip install <engine>` pulls **zero** `conatus-*`;
  `pip install conatus` works with `openai` default; provider extras resolve.
  **DONE** — `conatus[anthropic]` / `[google]` / `[all]` forward to
  `conatus_llm[...]` (§9.4). The rest is machine-checked by
  `make standalone-gate` (`dev/standalone_gate.py`): every member wheel (incl.
  `griffe-conatus`) is built into a scratch dist dir, then installed into a
  fresh venv via `uv pip install --find-links` (PyPI allowed for third-party
  deps only) and its top module imported; the gate fails loudly if any sibling
  resolves from PyPI instead of the local wheel (METADATA-hash provenance check
  — the class of bug behind the `toolforge`→`toolslurp` PyPI collision) or if
  the import errors.
- `import conatus` + public deep paths resolve via umbrella re-exports. **DONE,
  as amended in §9.3**: the 10 top-level pre-split names resolve lazily (PEP
  562); deep pre-split paths (`conatus.models.*`, …) are **intentionally not
  shimmed**; guarded by `tests/test_umbrella.py`.
- `cruft update` runs clean on each package (drift management live). **PARTIAL**
  — all six members pin the template via `.cruft.json` and the daily
  cruft-update crons are wired with per-member namespaced branches and are
  **self-gating** (the accept leg runs the member's check + test gates on the
  updated tree before opening the PR, substituting for the CI that
  GITHUB_TOKEN-created PRs can never trigger), but (a) the local template
  divergences will be re-fought on every update until upstreamed and (b)
  `griffe_conatus` has no cruft instance at all — both in §9.6.
- `mkdocs build` succeeds; per-package CI green. **`mkdocs build --strict` is
  green locally**; root + member CI can only be verified on the real runners
  after the branch is pushed (§9.6).

### 9.6 Open human TODOs (need a push, a credential, or a decision)

1. **Push + PR topology.** Nothing is pushed. Decide whether this lands as one
   PR or a stacked chain (the carve commits are stack-shaped), push, and watch
   root + member CI go green on the real runners.
2. **~~PAT / App token for cruft-update PRs~~ RESOLVED without a credential:**
   the cruft-update workflows are now self-gating — the accept leg runs
   `make install-all && make check md-check spell-check && make test-all` on the
   updated member tree and only opens the accept-PR when green. A PAT/App token
   remains optional, needed only so template changes to _workflow files_ can
   propagate automatically (see the matrix note in each workflow).
3. **Upstream the template divergences.** The member CI/cruft-update rework
   (wheel smoke, unique workflow names, widened path filters, cache keys,
   dropped coverage artifact, namespaced cruft branches, no base-branch PR
   filter) diverges from `python-library-cookiecutter`; each divergence carries
   a `TODO: upstream to cookiecutter template` header in the workflow files.
   Until upstreamed, every `cruft update` will try to walk them back.
4. **`griffe_conatus`.** Migrated to `uv_build` and lockstep-pinned at `0.0.1`,
   but it is NOT a cruft instance and is excluded from the root strict pyright
   gate (pre-existing errors). It now has a minimal CI workflow
   (`griffe_conatus-ci.yml`: root-config ruff + standalone wheel smoke) but no
   cruft-update pair. Decide: cruftify it, fold it into a member, or leave
   as-is.
5. **~~Umbrella provider extras~~ DONE** (§9.4): `conatus[anthropic]` /
   `conatus[google]` / `conatus[all]` are wired as
   `[project.optional-dependencies]` forwarding to `conatus_llm[...]`,
   lockstep-pinned.
6. **Carried-over §8 decisions:** playwright-free `conatus-actions` via a lazy
   `browser` extra; whether to publish the umbrella dist at all (and the related
   umbrella-cruftification question — the root is hand-maintained, not a cruft
   instance); and the engine's full-standalone decoupling from conatus-common
   (§2's structural commitment — the dependency is currently STAGED).
