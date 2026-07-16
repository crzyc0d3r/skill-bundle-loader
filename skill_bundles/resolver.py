"""Resolves an invocation name (typed as a slash command, e.g. "/ship-it")
against a skill registry and a set of bundles, implementing four rules:

  1. A missing skill inside a bundle is skipped, not fatal -- the rest of
     the bundle still loads.
  2. If a bundle and a plain skill share a name, the bundle wins, since the
     caller explicitly opted into the bundle.
  3. Resolution doesn't know or care what platform invoked it (see
     adapters.py) -- the same YAML definition works everywhere.
  4. Every call recomputes the composed message from scratch. There is no
     cache to invalidate because nothing is ever cached.
"""

from __future__ import annotations

from dataclasses import dataclass
import itertools

from .bundle import Bundle
from .registry import SkillRegistry

_call_counter = itertools.count(1)


@dataclass
class Resolution:
    invoked_name: str
    is_bundle: bool
    loaded_skills: list[str]
    skipped_skills: list[str]
    message: str
    call_id: int  # proves each resolve() is freshly generated, not cached


class BundleResolver:
    def __init__(self, registry: SkillRegistry, bundles: dict[str, Bundle] | None = None):
        self.registry = registry
        self.bundles: dict[str, Bundle] = dict(bundles or {})

    def add_bundle(self, bundle: Bundle) -> None:
        self.bundles[bundle.name] = bundle

    def resolve(self, invoked_name: str) -> Resolution:
        call_id = next(_call_counter)

        # Rule 2: a bundle always wins over a same-named individual skill.
        if invoked_name in self.bundles:
            return self._resolve_bundle(self.bundles[invoked_name], call_id)

        skill_content = self.registry.get(invoked_name)
        if skill_content is not None:
            return Resolution(
                invoked_name=invoked_name,
                is_bundle=False,
                loaded_skills=[invoked_name],
                skipped_skills=[],
                message=skill_content,
                call_id=call_id,
            )

        raise KeyError(f"no skill or bundle named {invoked_name!r} is registered")

    def _resolve_bundle(self, bundle: Bundle, call_id: int) -> Resolution:
        loaded: list[str] = []
        skipped: list[str] = []
        parts: list[str] = []

        for skill_name in bundle.skills:
            content = self.registry.get(skill_name)
            if content is None:
                # Rule 1: missing skills are skipped, never fatal.
                skipped.append(skill_name)
                continue
            loaded.append(skill_name)
            parts.append(content.strip())

        if bundle.instruction:
            parts.append(bundle.instruction)

        message = "\n\n".join(parts)

        return Resolution(
            invoked_name=bundle.name,
            is_bundle=True,
            loaded_skills=loaded,
            skipped_skills=skipped,
            message=message,
            call_id=call_id,
        )
