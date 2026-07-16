#!/usr/bin/env python3
"""Demonstrates the four bundle-resolution properties end to end:
missing-skill skip, bundle-vs-skill collision, cross-platform identity, and
no cache invalidation (because nothing is cached).
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from skill_bundles.registry import SkillRegistry
from skill_bundles.bundle import load_bundle
from skill_bundles.resolver import BundleResolver
from skill_bundles.adapters import cli_adapter, dashboard_adapter

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    registry = SkillRegistry()
    registry.register_dir(ROOT / "skills")

    resolver = BundleResolver(registry)
    resolver.add_bundle(load_bundle(ROOT / "bundles" / "code-review-workflow.yaml"))

    cli = cli_adapter(resolver)
    dashboard = dashboard_adapter(resolver)

    print("--- 1) missing skills are skipped, not fatal ---")
    result = resolver.resolve("ship-it")
    print(f"loaded:  {result.loaded_skills}")
    print(f"skipped: {result.skipped_skills}")
    assert result.skipped_skills == ["deploy-checklist"]
    assert result.loaded_skills == ["code-review", "testing", "pr-workflow"]

    print("\n--- 2) bundles beat skills on name collisions ---")
    registry.register("ship-it", "This is a plain skill also named ship-it.")
    collision_result = resolver.resolve("ship-it")
    assert collision_result.is_bundle is True
    print("registered a plain skill named 'ship-it' too -- resolve('ship-it') "
          f"is_bundle={collision_result.is_bundle} (bundle still wins)")

    print("\n--- 3) works everywhere: same YAML, different platforms ---")
    cli_out = cli.invoke_and_format("/ship-it")
    dash_out = dashboard.invoke_and_format("/ship-it")
    cli_body = cli_out.split("\n", 1)[1]
    dash_body = dash_out.split("\n", 1)[1]
    assert cli_body == dash_body
    print(cli_out)
    print()
    print(dash_out)

    print("\n--- 4) no cache invalidation, because nothing is cached ---")
    first = resolver.resolve("code-review").message
    registry.register("code-review", "UPDATED review instructions.")
    second = resolver.resolve("code-review").message
    assert first != second
    print(f"before update: {first!r}")
    print(f"after update:  {second!r}")


if __name__ == "__main__":
    main()
