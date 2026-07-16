"""Thin per-platform wrappers, to demonstrate that bundle resolution does
not change based on what invoked it. A real system would have CLI, TUI,
dashboard, Telegram, Discord, and Slack adapters; a few are enough to prove
the point here.
"""

from __future__ import annotations

from dataclasses import dataclass

from .resolver import BundleResolver, Resolution


@dataclass
class PlatformAdapter:
    platform: str
    resolver: BundleResolver

    def invoke(self, slash_command: str) -> Resolution:
        name = slash_command.lstrip("/")
        return self.resolver.resolve(name)

    def invoke_and_format(self, slash_command: str) -> str:
        """Every adapter renders the *same* resolved message; only the
        surrounding chrome would differ in a real integration."""
        result = self.invoke(slash_command)
        header = f"[{self.platform}] /{result.invoked_name}"
        if result.skipped_skills:
            header += f"  (skipped missing: {', '.join(result.skipped_skills)})"
        return f"{header}\n{result.message}"


def cli_adapter(resolver: BundleResolver) -> PlatformAdapter:
    return PlatformAdapter("cli", resolver)


def dashboard_adapter(resolver: BundleResolver) -> PlatformAdapter:
    return PlatformAdapter("dashboard", resolver)


def chat_adapter(resolver: BundleResolver, platform_name: str = "chat") -> PlatformAdapter:
    return PlatformAdapter(platform_name, resolver)
