"""Bundle definitions: a single YAML file that groups several skills under
one invocation name, optionally with a shared instruction appended every
time the bundle is invoked.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class Bundle:
    name: str
    skills: tuple[str, ...]
    instruction: str = ""


def load_bundle(path: str | Path) -> Bundle:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}

    if "name" not in data or "skills" not in data:
        raise ValueError(f"{path}: a bundle needs at least 'name' and 'skills'")

    skills = data["skills"]
    if not isinstance(skills, list) or not skills:
        raise ValueError(f"{path}: 'skills' must be a non-empty list")

    return Bundle(
        name=str(data["name"]),
        skills=tuple(str(s) for s in skills),
        instruction=str(data.get("instruction", "")).strip(),
    )


def load_bundles_dir(directory: str | Path) -> dict[str, Bundle]:
    directory = Path(directory)
    paths = sorted(directory.glob("*.yaml")) + sorted(directory.glob("*.yml"))
    bundles: dict[str, Bundle] = {}
    for path in paths:
        bundle = load_bundle(path)
        bundles[bundle.name] = bundle
    return bundles
