"""A registry of individually-loadable skills.

A "skill" here is just a name plus a block of instruction text -- the same
shape as a single slash-command definition in an agent CLI. The registry's
only job is name -> content lookup, and reporting whether a name exists at
all, which is what the resolver needs in order to skip missing skills
instead of failing on them.
"""

from __future__ import annotations

from pathlib import Path


class SkillRegistry:
    def __init__(self) -> None:
        self._skills: dict[str, str] = {}

    def register(self, name: str, content: str) -> None:
        self._skills[name] = content

    def register_dir(self, directory: str | Path, suffix: str = ".md") -> None:
        """Register every `<name>{suffix}` file in a directory as a skill named `<name>`."""
        for path in sorted(Path(directory).glob(f"*{suffix}")):
            self.register(path.stem, path.read_text(encoding="utf-8"))

    def get(self, name: str) -> str | None:
        return self._skills.get(name)

    def __contains__(self, name: str) -> bool:
        return name in self._skills

    def names(self) -> list[str]:
        return sorted(self._skills)
