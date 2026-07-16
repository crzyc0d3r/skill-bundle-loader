# skill-bundle-loader

A small, dependency-light (`pyyaml` only) reference implementation of
**skill bundles**: a single YAML file that groups several independent
"skills" (named blocks of instruction text, the same shape as a slash
command in an agent CLI) under one invocation name, so a whole workflow
loads with a single command instead of being assembled by hand every time.

## Why this exists

Real workflows need clusters of instructions together, not one at a time —
reviewing code usually means a code-review pass, a testing pass, and a PR
write-up, and typing three slash commands in the right order every single
time (or hoping an agent picks the right three on its own) doesn't scale.
A bundle fixes that with one YAML file and one invocation.

This project implements that mechanism end to end, with four properties
that make it actually usable day to day:

1. **Missing skills are skipped, not fatal.** If one skill in a bundle
   isn't installed, the rest still load — you don't lose the whole
   workflow over one missing piece.
2. **Bundles beat skills on name collisions.** If a bundle and an
   individual skill share a name, the bundle wins, since the caller
   explicitly opted into it.
3. **It works everywhere.** Resolution has no idea what platform invoked
   it — CLI, dashboard, chat client, whatever — so one YAML definition
   behaves identically on all of them.
4. **No cache invalidation, because nothing is cached.** Every invocation
   recomputes the composed message from scratch, so edits to a skill are
   visible on the very next call.

## Code map

| File | Responsibility |
|---|---|
| `skill_bundles/registry.py` | `SkillRegistry` — name → instruction-text lookup for individual skills. Can bulk-load a directory of `.md` files. |
| `skill_bundles/bundle.py` | `Bundle` dataclass and `load_bundle()` / `load_bundles_dir()` — parses a bundle YAML file (`name`, `skills`, optional `instruction`) into a `Bundle`. |
| `skill_bundles/resolver.py` | `BundleResolver` — the core: `resolve(name)` implements skip-on-missing, bundle-beats-skill collision handling, and always recomputes fresh (properties 1, 2, 4). |
| `skill_bundles/adapters.py` | `PlatformAdapter` + `cli_adapter` / `dashboard_adapter` / `chat_adapter` — thin wrappers proving resolution is identical regardless of what invoked it (property 3). |
| `skills/*.md` | Three example individual skills (`code-review`, `testing`, `pr-workflow`). |
| `bundles/code-review-workflow.yaml` | An example bundle (`ship-it`) that groups all three, plus a fourth skill that is deliberately never registered, to exercise the skip-on-missing path. |
| `examples/demo.py` | Runs all four properties end to end against the example skills/bundle and prints what happened. |
| `tests/test_resolver.py` | Unit tests for each of the four properties in isolation. |

## How the pieces fit together

```mermaid
flowchart TD
    YAML["bundles/*.yaml"] -->|load_bundle| BUNDLE[Bundle: name, skills, instruction]
    MD["skills/*.md"] -->|register_dir| REGISTRY[SkillRegistry]

    BUNDLE --> RESOLVER[BundleResolver]
    REGISTRY --> RESOLVER

    RESOLVER -->|"resolve('ship-it')"| CHECK{invoked name is\na bundle?}
    CHECK -->|"yes (bundle wins on collision)"| LOOKUP[look up each bundle skill\nin the registry]
    CHECK -->|no| PLAIN[return the single skill's content]

    LOOKUP --> FOUND{skill found?}
    FOUND -->|yes| INCLUDE[include its content]
    FOUND -->|"no (skip, not fatal)"| SKIP[record as skipped]

    INCLUDE --> COMPOSE["compose fresh message\n(never cached)"]
    SKIP --> COMPOSE
    PLAIN --> COMPOSE

    COMPOSE --> CLI[CLI adapter]
    COMPOSE --> DASH[Dashboard adapter]
    COMPOSE --> CHAT[Chat adapter]
```

## Run it

```bash
pip install -r requirements.txt
python examples/demo.py
```

Actual output:

```
--- 1) missing skills are skipped, not fatal ---
loaded:  ['code-review', 'testing', 'pr-workflow']
skipped: ['deploy-checklist']

--- 2) bundles beat skills on name collisions ---
registered a plain skill named 'ship-it' too -- resolve('ship-it') is_bundle=True (bundle still wins)

--- 3) works everywhere: same YAML, different platforms ---
[cli] /ship-it  (skipped missing: deploy-checklist)
# Code Review
...
[dashboard] /ship-it  (skipped missing: deploy-checklist)
# Code Review
...
(cli and dashboard bodies are asserted identical)

--- 4) no cache invalidation, because nothing is cached ---
before update: '# Code Review\n\nReview the diff for correctness...'
after update:  'UPDATED review instructions.'
```

### Tests

```bash
pip install pytest
pytest tests/ -v
```

## Writing your own bundle

```yaml
name: my-bundle          # invoked as /my-bundle
skills:                  # names must match registered skill names
  - some-skill
  - another-skill
instruction: |            # optional, appended after every loaded skill
  Shared instructions that apply no matter which skills loaded.
```

Team sharing follows naturally from this being plain YAML: put `bundles/`
and `skills/` in a git repo, and everyone who wants the same workflow just
points a `SkillRegistry`/`BundleResolver` at a checkout of it. Updating the
repo updates the bundle for everyone, with no separate publish step,
because of property 4 above — nothing is ever cached.

## Simplifications, on purpose

- Skills are plain instruction strings, not full tool/function
  definitions — enough to demonstrate composition and collision handling
  without needing a specific agent framework's schema.
- There's no persistence layer; `SkillRegistry` and `BundleResolver` are
  in-memory and rebuilt each run, the same way the demo does it.
