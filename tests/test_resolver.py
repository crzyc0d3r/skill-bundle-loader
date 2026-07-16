import pytest

from skill_bundles.registry import SkillRegistry
from skill_bundles.bundle import Bundle
from skill_bundles.resolver import BundleResolver
from skill_bundles.adapters import cli_adapter, dashboard_adapter, chat_adapter


def _resolver_with(bundle_skills, registered):
    registry = SkillRegistry()
    for name, content in registered.items():
        registry.register(name, content)
    bundle = Bundle(name="my-bundle", skills=tuple(bundle_skills), instruction="shared instruction")
    return BundleResolver(registry, {bundle.name: bundle})


def test_missing_skill_is_skipped_not_fatal():
    resolver = _resolver_with(
        bundle_skills=["a", "missing", "b"],
        registered={"a": "A content", "b": "B content"},
    )
    result = resolver.resolve("my-bundle")
    assert result.loaded_skills == ["a", "b"]
    assert result.skipped_skills == ["missing"]
    assert "A content" in result.message
    assert "B content" in result.message


def test_bundle_wins_on_name_collision_with_skill():
    resolver = _resolver_with(bundle_skills=["a"], registered={"a": "A content"})
    resolver.registry.register("my-bundle", "a plain skill, same name as the bundle")
    result = resolver.resolve("my-bundle")
    assert result.is_bundle is True


def test_missing_skill_and_bundle_raises_keyerror():
    resolver = _resolver_with(bundle_skills=["a"], registered={"a": "A content"})
    with pytest.raises(KeyError):
        resolver.resolve("does-not-exist")


def test_resolve_is_never_cached():
    resolver = _resolver_with(bundle_skills=["a"], registered={"a": "first version"})
    first = resolver.resolve("my-bundle").message
    resolver.registry.register("a", "second version")
    second = resolver.resolve("my-bundle").message
    assert first != second
    assert "second version" in second


def test_all_skills_missing_yields_empty_message_not_an_error():
    resolver = _resolver_with(bundle_skills=["x", "y"], registered={})
    result = resolver.resolve("my-bundle")
    assert result.loaded_skills == []
    assert result.skipped_skills == ["x", "y"]
    # only the shared instruction remains
    assert result.message == "shared instruction"


def test_adapters_produce_identical_message_across_platforms():
    resolver = _resolver_with(bundle_skills=["a"], registered={"a": "A content"})
    platforms = [cli_adapter(resolver), dashboard_adapter(resolver), chat_adapter(resolver, "slack")]
    messages = {p.invoke("/my-bundle").message for p in platforms}
    assert len(messages) == 1
