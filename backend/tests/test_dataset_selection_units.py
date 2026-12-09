"""Unit tests (no database, no server) for combined-dataset resolution, catalogue relations and
provider gating. Pure functions over ``CatalogEntry`` objects.

(Written but not executed when authored: the task that created them forbade running tests.)
"""

from pathlib import Path
from typing import Any

from app.modules.lms.services import dataset_providers as providers
from app.modules.lms.services import dataset_selection as sel
from app.modules.lms.services.dataset_catalog import (
    CatalogEntry,
    _resolve_relations,
)
import pytest

pytestmark = pytest.mark.usefixtures("empty_trust")

SHA = "a" * 64


def plain(
    key: str, version: str | None = "1.0", deps: tuple[str, ...] = (), **kw: Any
) -> CatalogEntry:
    return CatalogEntry(
        key=key,
        domain="courses",
        title=key.upper(),
        course_code=None,
        version=version,
        path=Path(f"{key}.zip"),
        sha256=SHA,
        dependencies=deps,
        domains=("courses",),
        **kw,
    )


def combo(
    key: str, comps: list[tuple[str, str | None]], deps: tuple[str, ...] = ()
) -> CatalogEntry:
    return CatalogEntry(
        key=key,
        domain="courses",
        title=key.upper(),
        course_code=None,
        kind="combined",
        components=tuple({"key": k, "version": v} for k, v in comps),
        dependencies=deps,
        domains=("courses",),
    )


def resolved(entries: list[CatalogEntry]) -> dict[str, CatalogEntry]:
    return {e.key: e for e in _resolve_relations(entries)}


# ------------------------------------------------------------------------- selection
def test_plain_selection_is_deduplicated_and_ordered() -> None:
    entries = resolved([plain("a"), plain("b")])
    got = sel.resolve_selection(entries, ["b", "a", "b"])
    assert got.order == ("b", "a") and got.ok


def test_combined_expands_into_components_and_records_why() -> None:
    entries = resolved([plain("a"), plain("b"), combo("ab", [("a", None), ("b", None)])])
    got = sel.resolve_selection(entries, ["ab"])
    assert got.order == ("a", "b")
    assert got.combined == {"ab": ("a", "b")}
    assert got.via["a"] == ("component:ab",)


def test_a_component_shared_by_two_combined_datasets_and_selected_alone_is_included_once() -> None:
    entries = resolved(
        [
            plain("a"),
            plain("b"),
            plain("c"),
            combo("x", [("a", None), ("b", None)]),
            combo("y", [("b", None), ("c", None)]),
        ]
    )
    got = sel.resolve_selection(entries, ["x", "y", "b"])
    assert sorted(got.order) == ["a", "b", "c"] and len(got.order) == 3
    assert set(got.via["b"]) == {"component:x", "component:y", "selected"}


def test_dependencies_are_pulled_in_transitively_and_come_first() -> None:
    entries = resolved([plain("base"), plain("mid", deps=("base",)), plain("top", deps=("mid",))])
    got = sel.resolve_selection(entries, ["top"])
    assert got.order == ("base", "mid", "top")
    assert got.via["base"] == ("dependency:mid",)


def test_combined_dependency_is_expanded_before_the_dependent() -> None:
    entries = resolved(
        [
            plain("a"),
            plain("b"),
            combo("ab", [("a", None), ("b", None)]),
            plain("top", deps=("ab",)),
        ]
    )
    assert sel.resolve_selection(entries, ["top"]).order == ("a", "b", "top")


def test_unknown_key_is_reported_missing_and_selection_not_ok() -> None:
    got = sel.resolve_selection(resolved([plain("a")]), ["a", "nope"])
    assert got.missing == ("nope",) and not got.ok


def test_unavailable_dataset_blocks_the_selection_with_its_problem_codes() -> None:
    broken = CatalogEntry(
        key="bad", domain="courses", title="Bad", course_code=None, problems=("CHECKSUM_MISMATCH",)
    )
    got = sel.resolve_selection(resolved([plain("a"), broken]), ["a", "bad"])
    assert got.unavailable == {"bad": ("CHECKSUM_MISMATCH",)} and not got.ok


# ------------------------------------------------------------------------- relations
def test_a_dependency_cycle_makes_every_member_unavailable_and_never_loops() -> None:
    entries = resolved([plain("a", deps=("b",)), plain("b", deps=("a",)), plain("c")])
    assert "DEPENDENCY_CYCLE" in entries["a"].problems and not entries["a"].import_ready
    assert "DEPENDENCY_CYCLE" in entries["b"].problems
    assert entries["c"].import_ready
    assert not sel.resolve_selection(entries, ["a"]).ok  # terminates


def test_a_combined_cycle_through_a_dependency_is_detected() -> None:
    entries = resolved([plain("a", deps=("ab",)), combo("ab", [("a", None)])])
    assert not entries["ab"].import_ready and not entries["a"].import_ready


def test_missing_component_or_dependency_is_reported_not_raised() -> None:
    entries = resolved([combo("x", [("ghost", None)]), plain("p", deps=("ghost",))])
    assert "COMPONENT_MISSING" in entries["x"].problems
    assert "DEPENDENCY_MISSING" in entries["p"].problems


def test_declared_version_must_equal_the_components_current_version() -> None:
    entries = resolved(
        [plain("a", version="2.0"), combo("x", [("a", "1.0")]), combo("y", [("a", "2.0")])]
    )
    assert "COMPONENT_VERSION_MISMATCH" in entries["x"].problems and not entries["x"].import_ready
    assert entries["y"].import_ready


def test_duplicate_and_nested_components_are_refused() -> None:
    entries = resolved(
        [
            plain("a"),
            combo("inner", [("a", None)]),
            combo("dup", [("a", None), ("a", None)]),
            combo("outer", [("inner", None)]),
        ]
    )
    assert "COMPONENT_DUPLICATE" in entries["dup"].problems
    assert "COMPONENT_NOT_PLAIN" in entries["outer"].problems


def test_an_empty_combined_dataset_is_never_import_ready() -> None:
    empty = CatalogEntry(key="e", domain="courses", title="E", course_code=None, kind="combined")
    assert not empty.import_ready


def test_unavailable_component_makes_the_combination_unavailable() -> None:
    broken = CatalogEntry(
        key="bad", domain="courses", title="Bad", course_code=None, problems=("PACKAGE_INVALID",)
    )
    entries = resolved([broken, plain("a"), combo("x", [("a", None), ("bad", None)])])
    assert "COMPONENT_UNAVAILABLE" in entries["x"].problems and not entries["x"].import_ready
    assert entries["a"].import_ready  # the healthy part stays usable on its own


def test_a_dependency_on_an_unavailable_dataset_propagates() -> None:
    broken = CatalogEntry(
        key="bad", domain="courses", title="B", course_code=None, problems=("PACKAGE_MISSING",)
    )
    entries = resolved([broken, plain("a", deps=("bad",)), plain("b", deps=("a",))])
    assert not entries["a"].import_ready and not entries["b"].import_ready


# ------------------------------------------------------------------------- status
def test_combined_status_never_claims_imported_unless_every_part_is() -> None:
    f = sel.combined_status
    assert f([]) == "not_imported"
    assert f(["imported", "imported"]) == "imported"
    assert f(["imported", "not_imported"]) == "partial"
    assert f(["imported", "failed"]) == "partial"
    assert f(["failed", "not_imported"]) == "partial"
    assert f(["failed", "failed"]) == "failed"
    assert f(["not_imported", "not_imported"]) == "not_imported"
    assert f(["imported", "processing"]) == "processing"
    assert f(["failed", "queued"]) == "queued"


# ------------------------------------------------------------------------- providers
class _Foreign:
    name = "other_platform"
    label = "Other platform"
    domains = ("coding",)
    capabilities = frozenset({providers.CAP_IMPORT})
    native_pipeline = False

    async def list_entries(self, settings: Any) -> list[CatalogEntry]:
        return []


def test_only_native_pipeline_providers_can_import() -> None:
    assert providers.import_problem(providers.NATIVE, "courses") is None
    assert providers.import_problem(providers.NATIVE, "coding") == "PROVIDER_IMPORT_UNSUPPORTED"
    assert providers.import_problem("does_not_exist", "courses") == "PROVIDER_UNAVAILABLE"
    providers.register(_Foreign())
    try:
        # declares import but has no executor wired into the worker: still refused
        assert providers.import_problem("other_platform", "coding") == "PROVIDER_IMPORT_UNSUPPORTED"
        info = providers.info("other_platform")
        assert info is not None and info.capabilities == ("import",)
    finally:
        providers._REGISTRY.pop("other_platform", None)


def test_a_provider_cannot_claim_an_unknown_capability() -> None:
    class Bad(_Foreign):
        name = "bad_caps"
        capabilities = frozenset({"teleport"})

    try:
        providers.register(Bad())
    except ValueError:
        return
    providers._REGISTRY.pop("bad_caps", None)
    raise AssertionError("unknown capability was accepted")
